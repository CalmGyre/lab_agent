from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.lab import Lab


class Teacher(Base):
    __tablename__ = "teachers"
    __table_args__ = {"comment": "教师实体表"}

    username: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, comment="登录账号", nullable=False
    )
    password: Mapped[str] = mapped_column(String(255), comment="密码哈希", nullable=False)
    name: Mapped[str] = mapped_column(String(50), comment="教师姓名", nullable=False)
    teacher_no: Mapped[str | None] = mapped_column(String(50), comment="工号")
    title: Mapped[str | None] = mapped_column(String(50), comment="职称")
    department: Mapped[str | None] = mapped_column(String(100), comment="所属学院")
    email: Mapped[str | None] = mapped_column(String(100), comment="邮箱")
    phone: Mapped[str | None] = mapped_column(String(50), comment="手机号")
    avatar: Mapped[str | None] = mapped_column(String(255), comment="头像URL")
    status: Mapped[int] = mapped_column(default=1, comment="状态：0-禁用，1-正常")

    labs: Mapped[list["Lab"]] = relationship(back_populates="teacher")

    @property
    def role(self) -> str:
        """非数据库列，仅作为运行时身份标识"""
        return "teacher"
