from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_manager, get_current_user
from app.models import Admin, CurrentAccount, Teacher
from app.schemas.equipment import EquipmentCreateRequest, EquipmentUpdateRequest
from app.services import equipment_service

router = APIRouter(prefix="/equipment", tags=["实验室设备信息接口"])


@router.get("/list")
def get_equipment_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    keywords: str | None = None,
    lab_id: int | None = None,
    mine: bool = False,
    current_user: CurrentAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """分页查询仪器设备列表；当教师传 mine=true 时仅返回自己负责实验室下的设备"""
    teacher_id = (
        current_user.id if (mine and isinstance(current_user, Teacher)) else None
    )
    res = equipment_service.get_equipment_page_list(
        db,
        page=page,
        page_size=page_size,
        keywords=keywords,
        lab_id=lab_id,
        teacher_id=teacher_id,
    )
    return Response.success(data=res)


@router.post("")
def create_equipment(
    data: EquipmentCreateRequest,
    current_manager: Admin | Teacher = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    """新增仪器设备（管理员全局可用；教师仅限自己负责的实验室）"""
    res = equipment_service.create_equipment(db, data, current_manager)
    return Response.success(data=res)


@router.put("/{equipment_id}")
def update_equipment(
    equipment_id: int,
    data: EquipmentUpdateRequest,
    current_manager: Admin | Teacher = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    """更新仪器设备（管理员全局可用；教师仅限自己负责的实验室）"""
    res = equipment_service.update_equipment(db, equipment_id, data, current_manager)
    return Response.success(data=res)


@router.delete("/{equipment_id}")
def delete_equipment(
    equipment_id: int,
    current_manager: Admin | Teacher = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    """删除仪器设备（管理员全局可用；教师仅限自己负责的实验室）"""
    equipment_service.delete_equipment(db, equipment_id, current_manager)
    return Response.success(message="删除成功")
