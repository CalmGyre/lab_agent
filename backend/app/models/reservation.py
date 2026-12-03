from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.student import Student


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        Index("ix_reservations_lab_date_status", "lab_id", "date", "status"),
        {"comment": "预约信息表"},
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id"), comment="预约学生ID", nullable=False, index=True
    )
    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), comment="实验室ID", nullable=False
    )
    equipment_id: Mapped[int | None] = mapped_column(
        ForeignKey("equipments.id"), comment="设备ID，空表示预约整间实验室", nullable=True
    )
    date: Mapped[str] = mapped_column(String(20), comment="预约日期", nullable=False)
    start_time: Mapped[str] = mapped_column(
        String(20), comment="开始时间", nullable=False
    )
    end_time: Mapped[str] = mapped_column(
        String(20), comment="结束时间", nullable=False
    )
    remark: Mapped[str | None] = mapped_column(String(255), comment="备注", nullable=True)
    status: Mapped[int] = mapped_column(
        comment="预约状态：0-待审核，1-已通过，2-已拒绝，3-已取消/过期", default=0
    )

    student: Mapped[Student] = relationship()
    lab: Mapped[Lab] = relationship()
    equipment: Mapped[Equipment | None] = relationship()
