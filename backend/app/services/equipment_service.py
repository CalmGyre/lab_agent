from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import PageResponse
from app.models import Admin, Equipment, Lab, Reservation, Teacher
from app.schemas.equipment import (
    EquipmentCreateRequest,
    EquipmentResponse,
    EquipmentUpdateRequest,
)


def _serialize_equipment(item: Equipment) -> EquipmentResponse:
    res = EquipmentResponse.model_validate(item)
    res.lab_name = item.lab.name if item.lab else None
    return res


def get_equipment_page_list(
    db: Session,
    page: int,
    page_size: int,
    keywords: str | None = None,
    lab_id: int | None = None,
    teacher_id: int | None = None,
) -> PageResponse:
    """分页模糊查询仪器设备列表（支持按实验室或负责教师过滤）"""
    query = db.query(Equipment)
    if teacher_id is not None:
        query = query.join(Lab, Equipment.lab_id == Lab.id).filter(
            Lab.teacher_id == teacher_id
        )
    if lab_id is not None:
        query = query.filter(Equipment.lab_id == lab_id)
    if keywords:
        query = query.filter(Equipment.name.ilike(f"%{keywords.strip()}%"))

    total = query.count()
    items = (
        query.order_by(Equipment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PageResponse(
        list=[_serialize_equipment(item) for item in items],
        total=total,
    )


def create_equipment(
    db: Session, data: EquipmentCreateRequest, current_manager: Admin | Teacher
) -> EquipmentResponse:
    """新增设备：校验实验室归属与同实验室重名"""
    lab = db.query(Lab).filter(Lab.id == data.lab_id).first()
    if not lab:
        raise BusinessException(message="所属实验室不存在")

    if isinstance(current_manager, Teacher) and lab.teacher_id != current_manager.id:
        raise BusinessException(message="无权在非本人负责的实验室新增设备", code=403)

    exist = (
        db.query(Equipment)
        .filter(Equipment.lab_id == data.lab_id, Equipment.name == data.name)
        .first()
    )
    if exist:
        raise BusinessException(message="该实验室已存在同名设备")

    equipment = Equipment(**data.model_dump())
    db.add(equipment)
    db.commit()
    db.refresh(equipment)
    return _serialize_equipment(equipment)


def update_equipment(
    db: Session,
    equipment_id: int,
    data: EquipmentUpdateRequest,
    current_manager: Admin | Teacher,
) -> EquipmentResponse:
    """更新设备：教师仅可操作自己负责实验室下的设备"""
    equipment = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not equipment:
        raise BusinessException(message="实验室设备不存在")

    if isinstance(current_manager, Teacher):
        if not equipment.lab or equipment.lab.teacher_id != current_manager.id:
            raise BusinessException(message="无权修改非本人负责实验室的设备", code=403)

    payload = data.model_dump(exclude_none=True)
    target_lab_id = payload.get("lab_id", equipment.lab_id)
    target_name = payload.get("name", equipment.name)

    target_lab = db.query(Lab).filter(Lab.id == target_lab_id).first()
    if not target_lab:
        raise BusinessException(message="目标实验室不存在")

    if isinstance(current_manager, Teacher) and target_lab.teacher_id != current_manager.id:
        raise BusinessException(message="无权将设备转移到非本人负责的实验室", code=403)

    exist = (
        db.query(Equipment)
        .filter(
            Equipment.lab_id == target_lab_id,
            Equipment.name == target_name,
            Equipment.id != equipment.id,
        )
        .first()
    )
    if exist:
        raise BusinessException(message="同一个实验室不能存在同名的设备")

    for field, value in payload.items():
        setattr(equipment, field, value)

    db.commit()
    db.refresh(equipment)
    return _serialize_equipment(equipment)


def delete_equipment(
    db: Session, equipment_id: int, current_manager: Admin | Teacher
) -> None:
    """删除设备：校验管辖权及历史预约引用"""
    equipment = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not equipment:
        raise BusinessException(message="实验室设备不存在")

    if isinstance(current_manager, Teacher):
        if not equipment.lab or equipment.lab.teacher_id != current_manager.id:
            raise BusinessException(message="无权删除非本人负责实验室的设备", code=403)

    if db.query(Reservation.id).filter(Reservation.equipment_id == equipment_id).first():
        raise BusinessException(message="该设备存在关联预约记录，无法删除（可设为维修状态）")

    db.delete(equipment)
    db.commit()
