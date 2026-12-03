import json

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_manager, get_current_user
from app.models import Admin, CurrentAccount, Teacher
from app.schemas.ai import ChatMessage, ChatRequest, KbFileItem
from app.services import agent_service, kb_service

router = APIRouter(prefix="/ai", tags=["AI相关的API"])


@router.post("/chat")
async def chat(
    data: ChatRequest,
    current_user: CurrentAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await agent_service.run_agent(db, current_user, data)
    return Response.success(data=ChatMessage(role="assistant", content=content))


def _sse_line(payload: dict) -> str:
    """拼装标准 SSE 数据帧"""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/chat/stream")
async def chat_stream(
    data: ChatRequest,
    current_user: CurrentAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    async def event_gen():
        async for event in agent_service.stream_agent(db, current_user, data):
            yield _sse_line(event)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/kb/files")
def list_kb_files(
    _: Admin | Teacher = Depends(get_current_manager),
):
    """获取当前知识库文件列表（管理员与教师）"""
    items = [KbFileItem(**item) for item in kb_service.list_files()]
    return Response.success(data=items)


@router.post("/kb/files")
def upload_kb_file(
    file: UploadFile = File(...),
    _: Admin | Teacher = Depends(get_current_manager),
):
    """上传知识库文件并同步向量库（管理员与教师，限制读取字节数防止内存溢出）"""
    raw = file.file.read(kb_service.MAX_KB_FILE_SIZE + 1)
    item = kb_service.save_file(file.filename, raw)
    return Response.success(message="知识库文件上传成功", data=KbFileItem(**item))


@router.delete("/kb/files/{filename}")
def delete_kb_file(
    filename: str,
    _: Admin | Teacher = Depends(get_current_manager),
):
    """删除知识库文件并同步移除向量库记录（管理员与教师）"""
    kb_service.delete_file(filename)
    return Response.success(message="知识库文件已删除")
