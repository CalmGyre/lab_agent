import json

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin, get_current_user
from app.models.user import User
from app.schemas.ai import ChatMessage, ChatRequest, KbFileItem
from app.services import agent_service, kb_service

router = APIRouter(prefix="/ai", tags=["AI相关的API"])


@router.post("/chat")
def chat(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # 留作对照
    content = agent_service.run_agent(db, current_user, data)
    return Response.success(data=ChatMessage(role="assistant", content=content))


def _sse_line(payload: dict) -> str:
    """拼一条 SSE 帧：必须以 data: 开头，且以空行（\n\n）结束。"""
    # ensure_ascii=False：中文不要被转成 \uXXXX
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/chat/stream")
def chat_stream(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    async def event_gen():
        # 内层生成器：取出业务事件，包装成 SSE 文本再往外 yield
        async for event in agent_service.stream_agent(db, current_user, data):
            yield _sse_line(event)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",  # 告诉浏览器这是 SSE 流
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 有 Nginx 时避免缓冲整段再吐
        },
    )


@router.get("/kb/files")
def list_kb_files(
    _: User = Depends(get_current_admin),
):
    """获取当前知识库文件列表（仅管理员）"""
    items = [KbFileItem(**item) for item in kb_service.list_files()]
    return Response.success(data=items)


@router.post("/kb/files")
def upload_kb_file(
    file: UploadFile = File(...),
    _: User = Depends(get_current_admin),
):
    """上传知识库文件并同步向量库（仅管理员）"""
    raw = file.file.read()
    item = kb_service.save_file(file.filename, raw)
    return Response.success(message="知识库文件上传成功", data=KbFileItem(**item))


@router.delete("/kb/files/{filename}")
def delete_kb_file(
    filename: str,
    _: User = Depends(get_current_admin),
):
    """删除知识库文件并同步移除向量库记录（仅管理员）"""
    kb_service.delete_file(filename)
    return Response.success(message="知识库文件已删除")
