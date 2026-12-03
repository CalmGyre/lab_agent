from pydantic import BaseModel, ConfigDict, Field


class LabResponse(BaseModel):
    id: int
    name: str
    location: str | None = None
    capacity: int
    open_time: str | None = None
    close_time: str | None = None
    description: str | None = None
    img: str | None = None
    status: int
    teacher_id: int | None = None
    teacher_name: str | None = None

    model_config = ConfigDict(from_attributes=True)


class LabCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    location: str | None = Field(default=None, max_length=100)
    capacity: int = Field(default=0, ge=0, le=1000)
    open_time: str | None = None
    close_time: str | None = None
    description: str | None = Field(default=None, max_length=500)
    img: str | None = Field(default=None, max_length=255)
    status: int = Field(default=1, ge=0, le=1)
    teacher_id: int | None = None


class LabUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    location: str | None = Field(default=None, max_length=100)
    capacity: int | None = Field(default=None, ge=0, le=1000)
    open_time: str | None = None
    close_time: str | None = None
    description: str | None = Field(default=None, max_length=500)
    img: str | None = Field(default=None, max_length=255)
    status: int | None = Field(default=None, ge=0, le=1)
    teacher_id: int | None = None
    clear_teacher: bool = False  # 管理员显式解除负责教师绑定
