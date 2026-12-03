import asyncio
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import PageResponse
from app.database import SessionLocal
from app.models import Admin, CurrentAccount, Equipment, Lab, Reservation, Student, Teacher
from app.schemas.reservation import ReservationCreateRequest, ReservationResponse

logger = logging.getLogger(__name__)


def _serialize_reservation(item: Reservation) -> ReservationResponse:
    res = ReservationResponse.model_validate(item)
    student_name = item.student.name if item.student else None
    res.student_name = student_name
    res.user_name = student_name
    res.lab_name = item.lab.name if item.lab else None
    res.equipment_name = item.equipment.name if item.equipment else None
    res.type = "设备" if item.equipment_id else "实验室"
    return res


def get_reservation_page_list(
    db: Session,
    current_user: CurrentAccount,
    page: int,
    page_size: int,
    status: int | None = None,
) -> PageResponse:
    """按三角色数据边界查询预约列表：
    - Admin：总览全局所有预约
    - Teacher：仅查看自己负责实验室的预约
    - Student：仅查看本人提交的预约
    """
    query = db.query(Reservation)
    if isinstance(current_user, Student):
        query = query.filter(Reservation.student_id == current_user.id)
    elif isinstance(current_user, Teacher):
        query = query.join(Lab, Reservation.lab_id == Lab.id).filter(
            Lab.teacher_id == current_user.id
        )
    # Admin 不加过滤条件，总览全局

    if status is not None:
        query = query.filter(Reservation.status == status)

    total = query.count()
    items = (
        query.order_by(Reservation.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PageResponse(
        list=[_serialize_reservation(item) for item in items],
        total=total,
    )


def cancel_reservation(
    db: Session, current_student: Student, reservation_id: int
) -> None:
    """学生取消本人的待审核预约"""
    item = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not item:
        raise BusinessException(message="预约记录不存在")
    if item.student_id != current_student.id:
        raise BusinessException(message="无权操作他人的预约记录", code=403)
    if item.status != 0:
        raise BusinessException(message="当前状态无法取消")
    item.status = 3
    db.commit()


def audit_reservation(
    db: Session,
    current_manager: Admin | Teacher,
    reservation_id: int,
    status: int,
) -> None:
    """审核预约：管理员可审核全部；教师仅可审核自己负责实验室的预约"""
    if status not in (1, 2):
        raise BusinessException(message="审核状态错误")

    item = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not item:
        raise BusinessException(message="预约记录不存在")

    if isinstance(current_manager, Teacher):
        if not item.lab or item.lab.teacher_id != current_manager.id:
            raise BusinessException(message="无权审核非本人负责实验室的预约", code=403)

    if item.status != 0:
        raise BusinessException(message="当前状态不支持审核")

    item.status = status
    db.commit()


def create_reservation(
    db: Session, current_student: Student, data: ReservationCreateRequest
) -> ReservationResponse:
    """创建预约单：日期格式校验 → 开放时段校验 → 设备归属校验 → 行锁排重 → 落库"""
    # 1. 严格解析日期与时间格式
    try:
        parsed_date = datetime.strptime(data.date, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise BusinessException(message="预约日期格式错误，应为 YYYY-MM-DD")

    try:
        parsed_start = datetime.strptime(data.start_time, "%H:%M").strftime("%H:%M")
        parsed_end = datetime.strptime(data.end_time, "%H:%M").strftime("%H:%M")
    except ValueError:
        raise BusinessException(message="预约时间格式错误，应为 HH:MM")

    now = datetime.now()
    current_date = now.strftime("%Y-%m-%d")
    current_time = now.strftime("%H:%M")

    if parsed_date < current_date:
        raise BusinessException(message="预约日期不能早于当前日期")
    if parsed_end <= parsed_start:
        raise BusinessException(message="预约结束时间必须晚于开始时间")
    if parsed_date == current_date and parsed_start < current_time:
        raise BusinessException(message="预约开始时间不能早于当前时间")

    # 2. 对目标实验室加悲观行锁（SELECT ... FOR UPDATE），消除高并发排重竞态窗口
    lab = db.query(Lab).filter(Lab.id == data.lab_id).with_for_update().first()
    if not lab:
        raise BusinessException(message="实验室不存在")
    if lab.status != 1:
        raise BusinessException(message="实验室已关闭")
    if lab.open_time and parsed_start < lab.open_time:
        raise BusinessException(message="预约时间不能早于实验室的开放时间")
    if lab.close_time and parsed_end > lab.close_time:
        raise BusinessException(message="预约时间不能晚于实验室的关闭时间")

    # 3. 若预约设备，严格校验设备存在、属于当前实验室且状态正常
    if data.equipment_id is not None:
        equipment = (
            db.query(Equipment).filter(Equipment.id == data.equipment_id).first()
        )
        if not equipment:
            raise BusinessException(message="实验室设备不存在")
        if equipment.lab_id != data.lab_id:
            raise BusinessException(message="该设备不属于所选实验室")
        if equipment.status != 1:
            raise BusinessException(message="实验室设备正在维修")

    # 4. 半开区间冲突检测：start1 < end2 且 end1 > start2（允许首尾相接）
    conflict_query = db.query(Reservation).filter(
        Reservation.lab_id == data.lab_id,
        Reservation.date == parsed_date,
        Reservation.status.in_([0, 1]),
        Reservation.start_time < parsed_end,
        Reservation.end_time > parsed_start,
    )
    if data.equipment_id is not None:
        conflict_query = conflict_query.filter(
            Reservation.equipment_id == data.equipment_id
        )
    else:
        conflict_query = conflict_query.filter(Reservation.equipment_id.is_(None))

    if conflict_query.first():
        raise BusinessException(message="该时段已预约")

    # 5. 落库待审核记录
    reservation = Reservation(
        student_id=current_student.id,
        lab_id=data.lab_id,
        equipment_id=data.equipment_id,
        date=parsed_date,
        start_time=parsed_start,
        end_time=parsed_end,
        remark=data.remark,
        status=0,
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return _serialize_reservation(reservation)


def expire_pending_reservations() -> int:
    """将已超过结束时间的待审核预约自动置为已取消/过期（status=3）"""
    db = SessionLocal()
    try:
        now = datetime.now()
        today = now.strftime("%Y-%m-%d")
        now_time = now.strftime("%H:%M")
        items = db.query(Reservation).filter(Reservation.status == 0).all()
        expired_count = 0
        for item in items:
            if item.date < today or (item.date == today and item.end_time <= now_time):
                item.status = 3
                expired_count += 1
        if expired_count:
            db.commit()
        return expired_count
    finally:
        db.close()


async def run_expire_scan() -> None:
    """后台协程定时巡检：放到工作线程执行同步DB操作，并捕获瞬时异常防止任务静默退出"""
    while True:
        try:
            await asyncio.to_thread(expire_pending_reservations)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("预约过期巡检执行失败，将在下一周期重试")
        await asyncio.sleep(60)
