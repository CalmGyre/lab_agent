from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import PageResponse
from app.models import Admin, CurrentAccount, Lab, Reservation, ROLE_MODEL_MAP, Student, Teacher
from app.schemas.user import (
    AdminUserUpdateRequest,
    PasswordUpdateRequest,
    ProfileUpdateRequest,
    UserCreateRequest,
    UserResponse,
)
from app.utils.password import hash_password, verify_password

# 各实体允许修改的非敏感个人资料字段白名单
_PROFILE_FIELDS: dict[type, set[str]] = {
    Student: {"name", "email", "phone", "avatar", "student_no", "major"},
    Teacher: {"name", "email", "phone", "avatar", "teacher_no", "title", "department"},
    Admin: {"name", "email", "phone", "avatar", "department"},
}

# 管理员可修改的各实体字段白名单
_ADMIN_EDIT_FIELDS: dict[type, set[str]] = {
    Student: {"name", "email", "phone", "avatar", "status", "student_no", "major"},
    Teacher: {"name", "email", "phone", "avatar", "status", "teacher_no", "title", "department"},
    Admin: {"name", "email", "phone", "avatar", "status", "department"},
}


def serialize_account(account: CurrentAccount) -> UserResponse:
    """将 Student / Teacher / Admin 实体安全序列化为统一的 UserResponse"""
    res = UserResponse.model_validate(account)
    if isinstance(account, Teacher):
        res.managed_lab_count = len(account.labs)
    return res


def _get_model_by_role(role: str):
    model_cls = ROLE_MODEL_MAP.get(role)
    if model_cls is None:
        raise BusinessException(message=f"无效的角色类型：{role}")
    return model_cls


def get_user_info(account: CurrentAccount) -> UserResponse:
    return serialize_account(account)


def update_user_info(
    db: Session, account: CurrentAccount, data: ProfileUpdateRequest
) -> UserResponse:
    """更新当前登录用户个人资料（严格使用字段白名单，彻底杜绝越权修改敏感字段）"""
    allowed = _PROFILE_FIELDS[type(account)]
    payload = data.model_dump(exclude_none=True)
    for field, value in payload.items():
        if field in allowed:
            setattr(account, field, value)
    db.commit()
    db.refresh(account)
    return serialize_account(account)


def update_password(
    db: Session, account: CurrentAccount, data: PasswordUpdateRequest
) -> None:
    """修改当前登录用户密码"""
    if not verify_password(data.old_password, account.password):
        raise BusinessException(message="原密码错误")
    if data.old_password == data.new_password:
        raise BusinessException(message="新密码不能与原密码相同")
    account.password = hash_password(data.new_password)
    db.commit()


def get_user_page_list(
    db: Session,
    role: str,
    page: int,
    page_size: int,
    keywords: str | None = None,
) -> PageResponse:
    """管理员按身份表分页模糊查询账号列表（students / teachers / admins）"""
    model_cls = _get_model_by_role(role)
    query = db.query(model_cls)
    if keywords:
        kw = f"%{keywords.strip()}%"
        query = query.filter(
            or_(model_cls.username.ilike(kw), model_cls.name.ilike(kw))
        )
    total = query.count()
    items = (
        query.order_by(model_cls.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PageResponse(
        list=[serialize_account(item) for item in items],
        total=total,
    )


def list_teachers_options(db: Session) -> list[UserResponse]:
    """返回所有正常状态的教师列表，用于实验室分配负责教师下拉框"""
    teachers = (
        db.query(Teacher)
        .filter(Teacher.status == 1)
        .order_by(Teacher.id.asc())
        .all()
    )
    return [serialize_account(t) for t in teachers]


def create_user(db: Session, data: UserCreateRequest) -> UserResponse:
    """管理员新增账号：根据 role 写入对应实体表"""
    model_cls = _get_model_by_role(data.role)
    exist = db.query(model_cls).filter(model_cls.username == data.username).first()
    if exist:
        raise BusinessException(message="该身份下账号已存在")

    common_kwargs = {
        "username": data.username,
        "password": hash_password(data.password),
        "name": (data.name or "").strip() or data.username,
        "email": data.email,
        "phone": data.phone,
        "avatar": data.avatar,
        "status": data.status,
    }
    if model_cls is Student:
        account = Student(**common_kwargs, student_no=data.student_no, major=data.major)
    elif model_cls is Teacher:
        account = Teacher(
            **common_kwargs,
            teacher_no=data.teacher_no,
            title=data.title,
            department=data.department,
        )
    else:
        account = Admin(**common_kwargs, department=data.department)

    db.add(account)
    db.commit()
    db.refresh(account)
    return serialize_account(account)


def update_user(
    db: Session, role: str, user_id: int, data: AdminUserUpdateRequest
) -> UserResponse:
    """管理员更新指定实体表中的账号信息"""
    model_cls = _get_model_by_role(role)
    account = db.query(model_cls).filter(model_cls.id == user_id).first()
    if not account:
        raise BusinessException(message="账号不存在")

    allowed = _ADMIN_EDIT_FIELDS[model_cls]
    payload = data.model_dump(exclude_none=True)
    for field, value in payload.items():
        if field in allowed:
            setattr(account, field, value)
    db.commit()
    db.refresh(account)
    return serialize_account(account)


def delete_user(
    db: Session, role: str, user_id: int, current_admin: Admin
) -> None:
    """管理员删除指定实体表中的账号"""
    model_cls = _get_model_by_role(role)
    if role == "admin" and user_id == current_admin.id:
        raise BusinessException(message="不能删除当前登录的管理员账号")

    account = db.query(model_cls).filter(model_cls.id == user_id).first()
    if not account:
        raise BusinessException(message="账号不存在")

    if model_cls is Student:
        has_reservations = (
            db.query(Reservation.id)
            .filter(Reservation.student_id == user_id)
            .first()
        )
        if has_reservations:
            raise BusinessException(
                message="该学生存在关联预约记录，无法删除（可改为禁用状态）"
            )
    elif model_cls is Teacher:
        # 解除该教师负责的实验室绑定，避免外键约束报错
        db.query(Lab).filter(Lab.teacher_id == user_id).update(
            {Lab.teacher_id: None}, synchronize_session=False
        )

    db.delete(account)
    db.commit()
