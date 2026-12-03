import os
from pathlib import Path
import time
import uuid

from fastapi import APIRouter, Depends, File, UploadFile

from app.common.exceptions import BusinessException
from app.common.response import Response
from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR
from app.dependencies.auth import get_current_user
from app.models import CurrentAccount
from app.schemas.file import FileResponse

router = APIRouter(prefix="/files", tags=["文件管理"])


@router.post("/upload")
def upload(
    file: UploadFile = File(...),
    current_user: CurrentAccount = Depends(get_current_user),
):
    """文件上传接口（强制登录后访问，流式写入并限制大小与扩展名）"""
    if not file.filename:
        raise BusinessException(message="文件名不能为空")

    original_name = os.path.basename(file.filename)
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise BusinessException(message=f"不支持的文件后缀：{ext}")

    if file.size is not None and file.size > MAX_FILE_SIZE:
        raise BusinessException(
            message=f"文件不能超过 {MAX_FILE_SIZE // 1024 // 1024}MB"
        )

    disk_name = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}{ext}"
    save_path = UPLOAD_DIR / disk_name

    size = 0
    try:
        with open(save_path, "wb") as f:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    raise BusinessException(
                        message=f"文件不能超过 {MAX_FILE_SIZE // 1024 // 1024}MB"
                    )
                f.write(chunk)
    except Exception:
        save_path.unlink(missing_ok=True)
        raise

    if size == 0:
        save_path.unlink(missing_ok=True)
        raise BusinessException(message="不能上传空文件")

    return Response.success(
        data=FileResponse(
            original_name=original_name,
            disk_name=disk_name,
            size=size,
            url=f"/uploads/{disk_name}",
        )
    )
