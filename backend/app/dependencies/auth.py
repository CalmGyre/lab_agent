from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.database import get_db
from app.models import Admin, CurrentAccount, ROLE_MODEL_MAP, Student, Teacher
from app.utils.jwt import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> CurrentAccount:
    """JWT 鉴权：根据 token 中的 user_type 路由到对应的实体表（students / teachers / admins）"""
    try:
        payload = decode_access_token(token)
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="登录已失效，请重新登录"
        )

    user_id = payload.get("user_id")
    user_type = payload.get("user_type")
    model_cls = ROLE_MODEL_MAP.get(user_type)
    if not user_id or model_cls is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的登录凭证"
        )

    account = db.query(model_cls).filter(model_cls.id == user_id).first()
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的登录凭证"
        )
    if account.status != 1:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="账号已被禁用"
        )
    return account


def get_current_student(
    current_user: CurrentAccount = Depends(get_current_user),
) -> Student:
    """仅学生可访问"""
    if not isinstance(current_user, Student):
        raise BusinessException(message="仅学生账号可执行此操作", code=403)
    return current_user


def get_current_teacher(
    current_user: CurrentAccount = Depends(get_current_user),
) -> Teacher:
    """仅教师可访问"""
    if not isinstance(current_user, Teacher):
        raise BusinessException(message="仅教师账号可访问", code=403)
    return current_user


def get_current_admin(
    current_user: CurrentAccount = Depends(get_current_user),
) -> Admin:
    """仅全局管理员可访问"""
    if not isinstance(current_user, Admin):
        raise BusinessException(message="无权限访问，需要管理员权限", code=403)
    return current_user


def get_current_manager(
    current_user: CurrentAccount = Depends(get_current_user),
) -> Admin | Teacher:
    """管理员（全局）或教师（仅自己负责的实验室）可访问"""
    if not isinstance(current_user, (Admin, Teacher)):
        raise BusinessException(message="无权限访问", code=403)
    return current_user
