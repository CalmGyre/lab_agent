from datetime import datetime

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import PageResponse
from app.models import Admin, Equipment, Lab, Reservation, Teacher
from app.schemas.lab import LabCreateRequest, LabResponse, LabUpdateRequest


def _serialize_lab(lab: Lab) -> LabResponse:
    res = LabResponse.model_validate(lab)
    res.teacher_name = lab.teacher.name if lab.teacher else None
    return res


def _validate_open_hours(open_time: str | None, close_time: str | None) -> None:
    if open_time:
        try:
            datetime.strptime(open_time, "%H:%M")
        except ValueError:
            raise BusinessException(message="开放开始时间格式错误，应为 HH:MM")
    if close_time:
        try:
            datetime.strptime(close_time, "%H:%M")
        except ValueError:
            raise BusinessException(message="开放结束时间格式错误，应为 HH:MM")
    if open_time and close_time and close_time <= open_time:
        raise BusinessException(message="开放结束时间必须晚于开始时间")


def get_lab_page_list(
    db: Session,
    page: int,
    page_size: int,
    keywords: str | None = None,
    status: int | None = None,
    teacher_id: int | None = None,
) -> PageResponse:
    """分页模糊查询实验室列表（支持按名称/位置、状态、负责教师筛选）"""
    query = db.query(Lab)
    if keywords:
        kw = f"%{keywords.strip()}%"
        query = query.filter(or_(Lab.name.ilike(kw), Lab.location.ilike(kw)))
    if status is not None:
        query = query.filter(Lab.status == status)
    if teacher_id is not None:
        query = query.filter(Lab.teacher_id == teacher_id)

    total = query.count()
    items = (
        query.order_by(Lab.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PageResponse(
        list=[_serialize_lab(item) for item in items],
        total=total,
    )


def get_lab(db: Session, lab_id: int) -> LabResponse:
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")
    return _serialize_lab(lab)


def create_lab(db: Session, data: LabCreateRequest) -> LabResponse:
    """管理员新增实验室"""
    _validate_open_hours(data.open_time, data.close_time)
    exists = db.query(Lab).filter(Lab.name == data.name).first()
    if exists:
        raise BusinessException(message="实验室名称已存在")

    if data.teacher_id is not None:
        teacher = db.query(Teacher).filter(Teacher.id == data.teacher_id).first()
        if not teacher:
            raise BusinessException(message="指定的负责教师不存在")

    lab = Lab(**data.model_dump())
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return _serialize_lab(lab)


def update_lab(
    db: Session,
    lab_id: int,
    data: LabUpdateRequest,
    current_manager: Admin | Teacher,
) -> LabResponse:
    """更新实验室：管理员可全局修改并分配负责教师；教师仅可维护自己负责的实验室"""
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")

    if isinstance(current_manager, Teacher) and lab.teacher_id != current_manager.id:
        raise BusinessException(message="无权修改非本人负责的实验室", code=403)

    payload = data.model_dump(exclude_none=True)
    clear_teacher = payload.pop("clear_teacher", False)

    # 校验新的开放时段合法性
    new_open = payload.get("open_time", lab.open_time)
    new_close = payload.get("close_time", lab.close_time)
    _validate_open_hours(new_open, new_close)

    if "name" in payload:
        exists = (
            db.query(Lab).filter(Lab.name == payload["name"], Lab.id != lab_id).first()
        )
        if exists:
            raise BusinessException(message="实验室名称已存在")

    # 仅管理员可调整负责教师
    if isinstance(current_manager, Teacher):
        payload.pop("teacher_id", None)
    else:
        if clear_teacher:
            payload.pop("teacher_id", None)
            lab.teacher_id = None
        elif "teacher_id" in payload:
            teacher = (
                db.query(Teacher).filter(Teacher.id == payload["teacher_id"]).first()
            )
            if not teacher:
                raise BusinessException(message="指定的负责教师不存在")

    for field, value in payload.items():
        setattr(lab, field, value)
    db.commit()
    db.refresh(lab)
    return _serialize_lab(lab)


def delete_lab(db: Session, lab_id: int) -> None:
    """管理员删除实验室（关联设备或预约存在时阻止误删）"""
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")

    if db.query(Equipment.id).filter(Equipment.lab_id == lab_id).first():
        raise BusinessException(message="该实验室下存在仪器设备，请先清理设备后再删除")
    if db.query(Reservation.id).filter(Reservation.lab_id == lab_id).first():
        raise BusinessException(message="该实验室存在历史预约记录，无法删除（可设为关闭状态）")

    db.delete(lab)
    db.commit()
