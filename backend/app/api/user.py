from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin, get_current_user
from app.models import Admin, CurrentAccount
from app.schemas.user import (
    AdminUserUpdateRequest,
    PasswordUpdateRequest,
    ProfileUpdateRequest,
    UserCreateRequest,
    UserType,
)
from app.services import user_service

router = APIRouter(prefix="/user", tags=["用户信息与三角色账号管理"])


@router.get("/me")
def get_user_info(current_user: CurrentAccount = Depends(get_current_user)):
    """获取当前登录账号信息（自动适配 Student / Teacher / Admin）"""
    return Response.success(data=user_service.get_user_info(current_user))


@router.put("/me")
def update_user_info(
    data: ProfileUpdateRequest,
    current_user: CurrentAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """更新当前账号个人资料（严禁修改 status 等敏感字段）"""
    res = user_service.update_user_info(db, current_user, data)
    return Response.success(data=res)


@router.put("/password")
def update_password(
    data: PasswordUpdateRequest,
    current_user: CurrentAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """修改当前登录账号密码"""
    user_service.update_password(db, current_user, data)
    return Response.success(message="密码修改成功")


@router.get("/teachers")
def list_teachers(
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """获取全部正常状态的教师选项（仅管理员，用于为实验室分配负责教师）"""
    res = user_service.list_teachers_options(db)
    return Response.success(data=res)


@router.get("/list")
def get_user_list(
    role: UserType = Query(default="student", description="实体类型：student / teacher / admin"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    keywords: str | None = None,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """管理员按实体表分页查询学生 / 教师 / 管理员列表"""
    res = user_service.get_user_page_list(db, role, page, page_size, keywords)
    return Response.success(data=res)


@router.post("")
def create_user(
    data: UserCreateRequest,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """管理员新增账号（按 role 写入对应实体表）"""
    res = user_service.create_user(db, data)
    return Response.success(data=res)


@router.put("/{role}/{user_id}")
def update_user(
    role: UserType,
    user_id: int,
    data: AdminUserUpdateRequest,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """管理员更新指定实体表中的账号信息"""
    res = user_service.update_user(db, role, user_id, data)
    return Response.success(data=res)


@router.delete("/{role}/{user_id}")
def delete_user(
    role: UserType,
    user_id: int,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """管理员删除指定实体表中的账号"""
    user_service.delete_user(db, role, user_id, current_admin)
    return Response.success(message="删除成功")
