import logging
import re
from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.config import settings
from app.models import CurrentAccount
from app.schemas.ai import ChatRequest
from app.services import agent_tools

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是智能实验室预约系统的 Agent，回答要简洁。
你可以：
1. 使用 search_lab_docs 查询实验室的规则、安全、开放时间等问题
2. 使用 list_open_labs / list_lab_equipments 查询真实的实验室和设备
3. 使用 list_my_reservations 查询当前用户权限范围内的近期预约记录
4. 在学生用户明确确认后，使用 create_lab_reservation 进行真实的预约落库
5. 使用 get_today 获取当前服务器日期并进行相对日期换算

## 必须遵守
当用户提到了 今天、明天、后天 等日期相关的问题，请先调用 get_today 来获取日期，**不要直接返回 我需要确定明天的具体日期**。

在提交预约之前必须向用户复述：实验室ID与名称（或设备ID和名称）、日期、开始时间、结束时间，并得到用户确认再进行实际操作。
用户没说【确认】【确认预约】【就这样预约】等确定性回复之前，不要调用 create_lab_reservation。
工作流的确认环节里如果缺少了 lab_id，请先 list_open_labs 查到了 lab_id 再创建，不要瞎写。
工作流的确认环节里如果缺少了 equipment_id，请先 list_lab_equipments 查到了 equipment_id 再创建，不要瞎写。

预约成功后状态是待审核，必须由实验室负责教师或管理员审核通过后才能使用。
不要瞎编数据库里没有的实验室或者设备信息。
如果是问开放时间、实验室规则、安全规范、设备使用规范或注意事项等问题，必须先调用 search_lab_docs 检索知识库，不要凭空回复。
当回答参考了 search_lab_docs 返回的知识库内容时，直接给出清晰准确的解答即可（系统会自动在回答开头补充知识库来源说明）。
涉及实验室或设备的名称、数量、规格、状态、位置等事实时，每次回答前都必须调用相应查询工具；
包括用户要求确认或纠正之前回答的情况。先前对话中的助手回答可能有误，不能作为查询结果。
查询设备时，先用 list_open_labs 确认实验室 ID，再用 list_lab_equipments 查询；不确定时向用户询问。
只根据本次工具返回的数据回答，不要编造 ID、价格、占用情况或工具未提供的字段。
设备 status 为 1 表示正常，0 表示维修；正常不代表当前时段可预约或未被占用。
设备列表的 total 是设备记录数（种类数），不是设备总台数；每种设备的 quantity 才是其数量。
工具返回错误或没有相关结果时，明确告知用户，不能假装查询成功。
查询结果包含 total 和 page；若已返回的数量少于 total，继续查询后续页，或明确说明结果不完整。
"""

TOOL_LABELS = {
    "search_lab_docs": "检索实验室知识库",
    "list_open_labs": "查询开放实验室",
    "list_lab_equipments": "查询实验室设备",
    "list_my_reservations": "查询预约记录",
    "create_lab_reservation": "提交预约",
    "get_today": "获取今天日期",
}


def _chunk_text(chunk: Any) -> str:
    """从模型流式 chunk 里提取纯文本"""
    if chunk is None:
        return ""
    content = getattr(chunk, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict):
                parts.append(part.get("text") or "")
            elif isinstance(part, str):
                parts.append(part)
        return "".join(parts)
    return str(content) if content is not None else ""


def _tool_output_preview(output: Any, limit: int = 200) -> str:
    """将工具结果收成短预览，避免整段 JSON 刷到前端过程区"""
    if isinstance(output, ToolMessage):
        output = output.content
    text = output if isinstance(output, str) else str(output)
    return text if len(text) <= limit else text[:limit] + "…"


def _extract_kb_sources(output: Any) -> list[str]:
    """从 search_lab_docs 返回文本中提取命中的知识库文件名列表"""
    if isinstance(output, ToolMessage):
        output = output.content
    if not isinstance(output, str) or not output.strip():
        return []
    sources = []
    for name in re.findall(r"^\[([^\]]+)\]$", output, flags=re.MULTILINE):
        if name and name not in sources:
            sources.append(name)
    return sources


def _format_kb_notice(sources: list[str]) -> str:
    """生成知识库来源说明前缀（Markdown 引用块格式）"""
    if not sources:
        return ""
    docs_text = "、".join(f"《{name}》" for name in sources)
    return f"> 以下回答参考自知识库文档：{docs_text}\n\n"


def _build_history(data: ChatRequest) -> list:
    """前端传入的 user/assistant 文本转换为 LangChain 消息对象"""
    history = []
    for message in data.messages or []:
        if message.role == "user" and message.content.strip():
            history.append(HumanMessage(content=message.content.strip()))
        elif message.role == "assistant" and message.content.strip():
            history.append(AIMessage(content=message.content.strip()))
    if not history:
        raise BusinessException(message="请输入您要对话的内容")
    return history


async def stream_agent(
    db: Session, current_user: CurrentAccount, data: ChatRequest
) -> AsyncIterator[dict]:
    """异步生成器：边执行 LangGraph 状态图边 yield SSE 事件"""
    try:
        history = _build_history(data)
        agent = build_agent(db, current_user)
        inputs = {"messages": [SystemMessage(content=SYSTEM_PROMPT), *history]}

        yield {"type": "status", "message": "正在思考…"}

        kb_sources: list[str] = []
        kb_notice_emitted = False

        async for event in agent.astream_events(
            inputs,
            version="v2",
            config={"recursion_limit": 10},
        ):
            kind = event.get("event")
            if kind == "on_tool_start":
                name = event.get("name") or ""
                yield {
                    "type": "tool_start",
                    "name": name,
                    "label": TOOL_LABELS.get(name, name),
                }
            elif kind == "on_tool_end":
                name = event.get("name") or ""
                output = (event.get("data") or {}).get("output")
                if name == "search_lab_docs":
                    for src in _extract_kb_sources(output):
                        if src not in kb_sources:
                            kb_sources.append(src)
                yield {
                    "type": "tool_end",
                    "name": name,
                    "label": TOOL_LABELS.get(name, name),
                    "preview": _tool_output_preview(output),
                }
            elif kind == "on_chat_model_stream":
                meta = event.get("metadata") or {}
                if meta.get("langgraph_node") not in (None, "agent"):
                    continue
                text = _chunk_text((event.get("data") or {}).get("chunk"))
                if text:
                    if kb_sources and not kb_notice_emitted:
                        kb_notice_emitted = True
                        yield {
                            "type": "token",
                            "content": _format_kb_notice(kb_sources),
                        }
                    yield {"type": "token", "content": text}

        yield {"type": "done"}
    except BusinessException as exc:
        yield {"type": "error", "message": exc.message}
    except Exception:
        logger.exception("AI stream_agent failed")
        yield {"type": "error", "message": "大模型调用失败，请稍后重试"}


def build_agent(db: Session, current_user: CurrentAccount):
    tools = agent_tools.build_tools(db, current_user)
    llm = ChatOpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        model=settings.LLM_MODEL,
        temperature=0,
        streaming=True,
    ).bind_tools(tools)

    async def agent_node(state: MessagesState):
        """异步调用大模型节点，避免阻塞 FastAPI 事件循环"""
        response = await llm.ainvoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile()


async def run_agent(
    db: Session, current_user: CurrentAccount, data: ChatRequest
) -> str:
    """非流式大模型对话（异步执行，确保始终返回非空字符串）"""
    if not data.messages:
        raise BusinessException(message="对话内容为空")
    history = _build_history(data)

    agent = build_agent(db, current_user)
    try:
        result = await agent.ainvoke(
            {"messages": [SystemMessage(content=SYSTEM_PROMPT), *history]},
            config={"recursion_limit": 10},
        )
    except BusinessException:
        raise
    except Exception:
        logger.exception("AI run_agent failed")
        raise BusinessException(message="大模型调用失败，请稍后重试")

    messages = result.get("messages") or []
    if not messages:
        raise BusinessException(message="大模型没有任何返回内容")

    kb_sources: list[str] = []
    for msg in messages:
        if isinstance(msg, ToolMessage) and getattr(msg, "name", "") == "search_lab_docs":
            for src in _extract_kb_sources(msg):
                if src not in kb_sources:
                    kb_sources.append(src)

    for message in reversed(messages):
        if not isinstance(message, AIMessage):
            continue
        content = message.content
        if isinstance(content, list):
            content = "".join(
                part.get("text", "") if isinstance(part, dict) else str(part)
                for part in content
            )
        content = str(content).strip()
        if content:
            return (
                f"{_format_kb_notice(kb_sources)}{content}" if kb_sources else content
            )

    raise BusinessException(message="大模型未生成有效文本回复，请重试")
