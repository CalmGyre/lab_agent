from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.teacher import Teacher


class Lab(Base):
    __tablename__ = "labs"
    __table_args__ = {"comment": "实验室信息表"}

    name: Mapped[str] = mapped_column(String(50), comment="实验室名称", nullable=False)
    location: Mapped[str | None] = mapped_column(String(100), comment="位置")
    capacity: Mapped[int] = mapped_column(Integer, comment="容纳人数", default=0)
    open_time: Mapped[str | None] = mapped_column(String(20), comment="开放开始时间")
    close_time: Mapped[str | None] = mapped_column(String(20), comment="开放结束时间")
    description: Mapped[str | None] = mapped_column(String(500), comment="简介")
    img: Mapped[str | None] = mapped_column(String(255), comment="封面图")
    status: Mapped[int] = mapped_column(default=1, comment="状态：0-关闭，1-开放")
    teacher_id: Mapped[int | None] = mapped_column(
        ForeignKey("teachers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="负责教师ID",
    )

    teacher: Mapped["Teacher | None"] = relationship(back_populates="labs")
