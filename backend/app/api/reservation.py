from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import (
    get_current_manager,
    get_current_student,
    get_current_user,
)
from app.models import Admin, CurrentAccount, Student, Teacher
from app.schemas.reservation import AuditReservationRequest, ReservationCreateRequest
from app.services import reservation_service

router = APIRouter(prefix="/reservation", tags=["预约相关接口"])


@router.post("")
def create_reservation(
    data: ReservationCreateRequest,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """学生提交预约申请"""
    res = reservation_service.create_reservation(db, current_student, data)
    return Response.success(data=res)


@router.get("/list")
def get_reservation_page_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    status: int | None = None,
    current_user: CurrentAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """按角色边界查询预约列表（管理员全局、教师本管辖实验室、学生本人）"""
    res = reservation_service.get_reservation_page_list(
        db, current_user, page, page_size, status
    )
    return Response.success(data=res)


@router.put("/{reservation_id}/cancel")
def cancel_reservation(
    reservation_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """学生取消本人待审核预约"""
    reservation_service.cancel_reservation(db, current_student, reservation_id)
    return Response.success(message="预约已取消")


@router.put("/{reservation_id}/audit")
def audit_reservation(
    reservation_id: int,
    data: AuditReservationRequest,
    current_manager: Admin | Teacher = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    """审核预约（管理员可审核全部；教师仅可审核自己负责实验室的预约）"""
    reservation_service.audit_reservation(db, current_manager, reservation_id, data.status)
    return Response.success(message="审核成功")
