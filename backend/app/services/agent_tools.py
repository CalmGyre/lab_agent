from datetime import datetime
import json

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models import CurrentAccount, Student
from app.schemas.reservation import ReservationCreateRequest
from app.services import (
    equipment_service,
    kb_service,
    lab_service,
    reservation_service,
)

_STATUS_TEXT = {0: "待审核", 1: "已通过", 2: "已拒绝", 3: "已取消/过期"}


def build_tools(db: Session, current_user: CurrentAccount):

    @tool
    def search_lab_docs(query: str) -> str:
        """根据用户的提问检索实验室规则、安全规范、开放时间等知识库文档"""
        try:
            return kb_service.search(query) or "没有检索到相关的资料"
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    @tool
    def list_open_labs(keywords: str = "", page: int = 1) -> str:
        """按名称或位置查询开放实验室，结果每页10条；page从1开始。"""
        try:
            if page < 1:
                return json.dumps(
                    {"ok": False, "error": "页码必须大于0"}, ensure_ascii=False
                )
            keywords = keywords.strip() or None
            result = lab_service.get_lab_page_list(
                db, page=page, page_size=10, keywords=keywords, status=1
            )
            rows = [
                {
                    "id": item.id,
                    "name": item.name,
                    "location": item.location,
                    "capacity": item.capacity,
                    "open_time": item.open_time,
                    "close_time": item.close_time,
                    "teacher_name": item.teacher_name,
                }
                for item in result.list
            ]
            return json.dumps(
                {"total": result.total, "page": page, "labs": rows},
                ensure_ascii=False,
            )
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    @tool
    def list_lab_equipments(lab_id: int, keywords: str = "", page: int = 1) -> str:
        """按实验室ID查询设备，结果每页10条；page从1开始。"""
        try:
            if lab_id < 1 or page < 1:
                return json.dumps(
                    {"ok": False, "error": "实验室ID和页码必须大于0"},
                    ensure_ascii=False,
                )
            keywords = keywords.strip() or None
            result = equipment_service.get_equipment_page_list(
                db, page=page, page_size=10, lab_id=int(lab_id), keywords=keywords
            )
            rows = [
                {
                    "id": item.id,
                    "name": item.name,
                    "lab_id": item.lab_id,
                    "lab_name": item.lab_name,
                    "spec": item.spec,
                    "quantity": item.quantity,
                    "status": item.status,
                }
                for item in result.list
            ]
            return json.dumps(
                {"total": result.total, "page": page, "equipments": rows},
                ensure_ascii=False,
            )
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    @tool
    def list_my_reservations(page: int = 1) -> str:
        """查询当前用户权限范围内最近的预约记录（学生查本人，教师查负责实验室，管理员查全局）"""
        try:
            if page < 1:
                return json.dumps(
                    {"ok": False, "error": "页码必须大于0"}, ensure_ascii=False
                )
            result = reservation_service.get_reservation_page_list(
                db, current_user=current_user, page=page, page_size=10
            )
            rows = [
                {
                    "id": item.id,
                    "lab_name": item.lab_name,
                    "equipment_name": item.equipment_name,
                    "type": item.type,
                    "student_name": item.student_name,
                    "date": item.date,
                    "start_time": item.start_time,
                    "end_time": item.end_time,
                    "status": _STATUS_TEXT.get(item.status, str(item.status)),
                    "remark": item.remark,
                }
                for item in result.list
            ]
            return json.dumps(
                {"total": result.total, "page": page, "reservations": rows},
                ensure_ascii=False,
            )
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    @tool
    def create_lab_reservation(
        lab_id: int,
        date: str,
        start_time: str,
        end_time: str,
        equipment_id: int | None = None,
        remark: str | None = None,
    ) -> str:
        """创建预约单预约实验室或设备（仅学生账号可执行）"""
        try:
            if not isinstance(current_user, Student):
                return json.dumps(
                    {
                        "ok": False,
                        "error": "仅学生账号支持发起预约，当前身份为管理/教师角色",
                    },
                    ensure_ascii=False,
                )
            data = ReservationCreateRequest(
                lab_id=lab_id,
                equipment_id=equipment_id,
                date=date,
                start_time=start_time,
                end_time=end_time,
                remark=remark,
            )
            created = reservation_service.create_reservation(db, current_user, data)
            return json.dumps(
                {
                    "ok": True,
                    "message": "预约已提交，请等待实验室负责教师或管理员审核",
                    "reservation_id": created.id,
                    "lab_id": created.lab_id,
                    "equipment_id": created.equipment_id,
                    "date": created.date,
                    "start_time": created.start_time,
                    "end_time": created.end_time,
                },
                ensure_ascii=False,
            )
        except BusinessException as exc:
            return json.dumps({"ok": False, "error": exc.message}, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    @tool
    def get_today() -> str:
        """获取服务器当前的日期，格式 YYYY-MM-DD"""
        return datetime.now().strftime("%Y-%m-%d")

    return [
        search_lab_docs,
        list_open_labs,
        list_lab_equipments,
        list_my_reservations,
        create_lab_reservation,
        get_today,
    ]
