from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

UserType = Literal["student", "teacher", "admin"]


class UserResponse(BaseModel):
    id: int
    username: str
    name: str
    role: UserType  # 来自模型计算属性，非数据库列
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    status: int
    # 角色特有扩展字段（按实体表自动填充）
    student_no: str | None = None
    major: str | None = None
    teacher_no: str | None = None
    title: str | None = None
    department: str | None = None
    managed_lab_count: int | None = None

    model_config = ConfigDict(from_attributes=True)


class ProfileUpdateRequest(BaseModel):
    """当前登录用户更新个人资料专用 DTO，严格禁止修改 status 等敏感字段"""

    name: str | None = Field(default=None, min_length=1, max_length=50)
    email: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=50)
    avatar: str | None = Field(default=None, max_length=255)
    student_no: str | None = Field(default=None, max_length=50)
    major: str | None = Field(default=None, max_length=100)
    teacher_no: str | None = Field(default=None, max_length=50)
    title: str | None = Field(default=None, max_length=50)
    department: str | None = Field(default=None, max_length=100)


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(default="123456", min_length=3, max_length=100)
    name: str | None = Field(default=None, max_length=50)
    role: UserType = "student"  # 路由到哪张实体表创建记录
    email: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=50)
    avatar: str | None = Field(default=None, max_length=255)
    status: int = Field(default=1, ge=0, le=1)
    student_no: str | None = Field(default=None, max_length=50)
    major: str | None = Field(default=None, max_length=100)
    teacher_no: str | None = Field(default=None, max_length=50)
    title: str | None = Field(default=None, max_length=50)
    department: str | None = Field(default=None, max_length=100)


class AdminUserUpdateRequest(BaseModel):
    """管理员更新账号信息专用 DTO（所属实体表由路径参数 role 指定，不可跨表篡改）"""

    name: str | None = Field(default=None, min_length=1, max_length=50)
    email: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=50)
    avatar: str | None = Field(default=None, max_length=255)
    status: int | None = Field(default=None, ge=0, le=1)
    student_no: str | None = Field(default=None, max_length=50)
    major: str | None = Field(default=None, max_length=100)
    teacher_no: str | None = Field(default=None, max_length=50)
    title: str | None = Field(default=None, max_length=50)
    department: str | None = Field(default=None, max_length=100)


class PasswordUpdateRequest(BaseModel):
    old_password: str = Field(..., min_length=1, max_length=100)
    new_password: str = Field(..., min_length=3, max_length=100)
