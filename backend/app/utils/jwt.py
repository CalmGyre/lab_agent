from datetime import datetime, timedelta, timezone
import jwt

from app.config import settings


def create_access_token(user_id: int, user_type: str) -> str:
    """创建包含实体ID与身份类型的 JWT token（使用 UTC 时区避免过期时间偏移）"""
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRE_HOURS)
    payload = {
        "sub": str(user_id),
        "user_id": user_id,
        "user_type": user_type,
        "exp": expire,
    }
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    """解析并校验 JWT token"""
    return jwt.decode(
        token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
    )
