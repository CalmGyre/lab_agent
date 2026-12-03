from typing import Literal
from pydantic import BaseModel, Field

from app.schemas.user import UserResponse

UserType = Literal["student", "teacher", "admin"]


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=100)
    role: UserType = "student"  # 登录时选择的身份：student / teacher / admin


class LoginResponse(BaseModel):
    token: str
    user: UserResponse


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=3, max_length=100)
    name: str | None = None
    student_no: str | None = None
    major: str | None = None
