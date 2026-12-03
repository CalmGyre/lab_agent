from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import (
    get_current_admin,
    get_current_manager,
    get_current_user,
)
from app.models import Admin, CurrentAccount, Teacher
from app.schemas.lab import LabCreateRequest, LabUpdateRequest
from app.services import lab_service

router = APIRouter(prefix="/lab", tags=["实验室管理"])


@router.get("/list")
def get_lab_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    keywords: str | None = None,
    status: int | None = None,
    mine: bool = False,
    current_user: CurrentAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """分页查询实验室列表；当教师传 mine=true 时仅返回自己负责的实验室"""
    teacher_id = (
        current_user.id if (mine and isinstance(current_user, Teacher)) else None
    )
    res = lab_service.get_lab_page_list(
        db,
        page=page,
        page_size=page_size,
        keywords=keywords,
        status=status,
        teacher_id=teacher_id,
    )
    return Response.success(data=res)


@router.post("")
def create_lab(
    data: LabCreateRequest,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """新增实验室（仅全局管理员）"""
    res = lab_service.create_lab(db, data)
    return Response.success(data=res)


@router.get("/{lab_id}")
def get_lab(
    lab_id: int,
    current_user: CurrentAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = lab_service.get_lab(db, lab_id)
    return Response.success(data=res)


@router.put("/{lab_id}")
def update_lab(
    lab_id: int,
    data: LabUpdateRequest,
    current_manager: Admin | Teacher = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    """更新实验室（管理员全局可改；教师仅可维护自己负责的实验室）"""
    res = lab_service.update_lab(db, lab_id, data, current_manager)
    return Response.success(data=res)


@router.delete("/{lab_id}")
def delete_lab(
    lab_id: int,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """删除实验室（仅全局管理员）"""
    lab_service.delete_lab(db, lab_id)
    return Response.success(message="删除成功")
