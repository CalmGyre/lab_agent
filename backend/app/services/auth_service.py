from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models import ROLE_MODEL_MAP, Student
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest
from app.services.user_service import serialize_account
from app.utils.jwt import create_access_token
from app.utils.password import hash_password, verify_password


def login(db: Session, data: LoginRequest) -> LoginResponse:
    """按登录身份（student / teacher / admin）路由至对应实体表认证"""
    model_cls = ROLE_MODEL_MAP.get(data.role)
    if model_cls is None:
        raise BusinessException(message="不支持的登录身份")

    account = db.query(model_cls).filter(model_cls.username == data.username).first()
    if not account or not verify_password(data.password, account.password):
        raise BusinessException(message="账号或密码错误")

    if account.status != 1:
        raise BusinessException(message="账号已被禁用")

    token = create_access_token(account.id, data.role)
    return LoginResponse(
        token=token,
        user=serialize_account(account),
    )


def register(db: Session, data: RegisterRequest) -> None:
    """开放注册入口：仅在 students 实体表创建学生账号"""
    exists = db.query(Student).filter(Student.username == data.username).first()
    if exists:
        raise BusinessException(message="该学生账号已存在")

    student = Student(
        username=data.username,
        password=hash_password(data.password),
        name=(data.name or "").strip() or data.username,
        student_no=data.student_no,
        major=data.major,
        status=1,
    )
    db.add(student)
    db.commit()
    db.refresh(student)
