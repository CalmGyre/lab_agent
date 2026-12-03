from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Student(Base):
    __tablename__ = "students"
    __table_args__ = {"comment": "学生实体表"}

    username: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, comment="登录账号", nullable=False
    )
    password: Mapped[str] = mapped_column(String(255), comment="密码哈希", nullable=False)
    name: Mapped[str] = mapped_column(String(50), comment="学生姓名", nullable=False)
    student_no: Mapped[str | None] = mapped_column(String(50), comment="学号")
    major: Mapped[str | None] = mapped_column(String(100), comment="专业班级")
    email: Mapped[str | None] = mapped_column(String(100), comment="邮箱")
    phone: Mapped[str | None] = mapped_column(String(50), comment="手机号")
    avatar: Mapped[str | None] = mapped_column(String(255), comment="头像URL")
    status: Mapped[int] = mapped_column(default=1, comment="状态：0-禁用，1-正常")

    @property
    def role(self) -> str:
        """非数据库列，仅作为运行时身份标识"""
        return "student"
