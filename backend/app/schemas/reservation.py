from pydantic import BaseModel, ConfigDict, Field


class ReservationCreateRequest(BaseModel):
    lab_id: int = Field(..., gt=0)
    equipment_id: int | None = Field(default=None, gt=0)
    date: str
    start_time: str
    end_time: str
    remark: str | None = Field(default=None, max_length=255)


class ReservationResponse(BaseModel):
    id: int
    student_id: int
    student_name: str | None = None
    user_name: str | None = None  # 兼容别名，同 student_name
    lab_id: int
    lab_name: str | None = None
    equipment_id: int | None = None
    equipment_name: str | None = None
    type: str | None = None
    date: str
    start_time: str
    end_time: str
    remark: str | None = None
    status: int

    model_config = ConfigDict(from_attributes=True)


class AuditReservationRequest(BaseModel):
    status: int = Field(..., ge=1, le=2)  # 1-通过 | 2-拒绝
