"""端到端核心功能与安全回归测试脚本（覆盖三实体表拆分、权限隔离与 Bug 修复验证）"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.database import SessionLocal, engine
from app.main import app
from app.models import Admin, Equipment, Lab, Reservation, Student, Teacher
from app.utils.password import hash_password


def run_all_tests() -> None:
    # 1. 验证数据库表结构：无 users 表，三表均无 role 字段
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    assert "users" not in tables, f"旧 users 表未删除: {tables}"
    assert {"admins", "teachers", "students", "labs", "equipments", "reservations"}.issubset(tables)
    for table_name in ("admins", "teachers", "students"):
        cols = {c["name"] for c in insp.get_columns(table_name)}
        assert "role" not in cols, f"{table_name} 表仍存在 role 字段"
    print("[PASS] 1. 三实体表拆分校验通过（无 users 表，无 role 字段）")

    client = TestClient(app)

    db = SessionLocal()
    # 清理可能残留的 __smoke_* 临时测试记录
    db.query(Equipment).filter(Equipment.name.like("__smoke_%")).delete(synchronize_session=False)
    db.query(Lab).filter(Lab.name.like("__smoke_%")).delete(synchronize_session=False)
    db.query(Teacher).filter(Teacher.username.like("__smoke_%")).delete(synchronize_session=False)
    db.query(Student).filter(Student.username.like("__smoke_%")).delete(synchronize_session=False)
    db.query(Admin).filter(Admin.username.like("__smoke_%")).delete(synchronize_session=False)
    db.commit()

    test_admin = Admin(
        username="__smoke_admin",
        password=hash_password("123456"),
        name="冒烟管理员",
        status=1,
    )
    test_student = Student(
        username="__smoke_student",
        password=hash_password("123456"),
        name="冒烟学生",
        status=1,
    )
    t1 = Teacher(
        username="__smoke_teacher1",
        password=hash_password("123456"),
        name="冒烟教师1",
        status=1,
    )
    t2 = Teacher(
        username="__smoke_teacher2",
        password=hash_password("123456"),
        name="冒烟教师2",
        status=1,
    )
    db.add_all([test_admin, test_student, t1, t2])
    db.flush()
    lab_t1 = Lab(
        name="__smoke_lab_1",
        location="测试楼101",
        capacity=30,
        open_time="08:00",
        close_time="22:00",
        status=1,
        teacher_id=t1.id,
    )
    lab_t2 = Lab(
        name="__smoke_lab_2",
        location="测试楼102",
        capacity=30,
        open_time="08:00",
        close_time="22:00",
        status=1,
        teacher_id=t2.id,
    )
    db.add_all([lab_t1, lab_t2])
    db.flush()
    eq_t2 = Equipment(
        lab_id=lab_t2.id,
        name="__smoke_eq_2",
        spec="TEST-01",
        quantity=1,
        status=1,
    )
    db.add(eq_t2)
    db.commit()
    student_id, admin_id = test_student.id, test_admin.id
    t1_id, t2_id = t1.id, t2.id
    lab_t1_id, lab_t2_id, eq_t2_id = lab_t1.id, lab_t2.id, eq_t2.id
    db.close()

    created_res_id = None
    try:
        # 2. 三角色登录验证 + 跨身份登录拒绝
        r_s = client.post(
            "/api/auth/login",
            json={"username": "__smoke_student", "password": "123456", "role": "student"},
        ).json()
        assert r_s["code"] == 200 and r_s["data"]["user"]["role"] == "student"
        tok_s = {"Authorization": f"Bearer {r_s['data']['token']}"}

        r_wrong = client.post(
            "/api/auth/login",
            json={"username": "__smoke_student", "password": "123456", "role": "admin"},
        ).json()
        assert r_wrong["code"] != 200, "学生账号不应能以管理员身份登录"

        r_t1 = client.post(
            "/api/auth/login",
            json={"username": "__smoke_teacher1", "password": "123456", "role": "teacher"},
        ).json()
        assert r_t1["code"] == 200 and r_t1["data"]["user"]["role"] == "teacher"
        tok_t1 = {"Authorization": f"Bearer {r_t1['data']['token']}"}

        r_t2 = client.post(
            "/api/auth/login",
            json={"username": "__smoke_teacher2", "password": "123456", "role": "teacher"},
        ).json()
        assert r_t2["code"] == 200
        tok_t2 = {"Authorization": f"Bearer {r_t2['data']['token']}"}

        r_a = client.post(
            "/api/auth/login",
            json={"username": "__smoke_admin", "password": "123456", "role": "admin"},
        ).json()
        assert r_a["code"] == 200 and r_a["data"]["user"]["role"] == "admin"
        tok_a = {"Authorization": f"Bearer {r_a['data']['token']}"}
        print("[PASS] 2. 三角色登录路由与身份隔离通过")

        # 3. 修复验证：PUT /api/user/me 越权改 role/status 被拦截
        r_me = client.put(
            "/api/user/me",
            headers=tok_s,
            json={"name": "新昵称", "role": "admin", "status": 0},
        ).json()
        assert r_me["code"] == 200
        assert r_me["data"]["name"] == "新昵称"
        assert r_me["data"]["role"] == "student"
        assert r_me["data"]["status"] == 1
        print("[PASS] 3. 个人资料越权提权漏洞修复校验通过")

        # 4. 修复验证：未鉴权文件上传返回 401
        r_up = client.post("/api/files/upload", files={"file": ("demo.txt", b"hello")})
        assert r_up.status_code == 401
        print("[PASS] 4. 未鉴权文件上传拦截通过")

        # 5. 修复验证：实验室 status=0 过滤生效 + 教师 mine=true 只看自己负责的实验室
        r_l0 = client.get("/api/lab/list?status=0", headers=tok_a).json()
        assert r_l0["code"] == 200 and all(item["status"] == 0 for item in r_l0["data"]["list"])

        r_tm = client.get("/api/lab/list?mine=true", headers=tok_t1).json()
        assert r_tm["code"] == 200 and r_tm["data"]["total"] > 0
        assert all(item["teacher_id"] == t1_id for item in r_tm["data"]["list"])
        print("[PASS] 5. 实验室 status 筛选修复与教师分管列表过滤通过")

        # 6. 权限边界：教师不能改他人实验室；管理员可查全部三表，教师不可访问账号管理
        r_forbid_lab = client.put(
            f"/api/lab/{lab_t2_id}",
            headers=tok_t1,
            json={"description": "越权修改测试"},
        ).json()
        assert r_forbid_lab["code"] == 403

        for role_name in ("student", "teacher", "admin"):
            r_u = client.get(f"/api/user/list?role={role_name}", headers=tok_a).json()
            assert r_u["code"] == 200 and r_u["data"]["total"] > 0

        r_t_u = client.get("/api/user/list?role=student", headers=tok_t1).json()
        assert r_t_u["code"] == 403

        # 教师可管理知识库，学生不可管理知识库
        r_t_kb = client.get("/api/ai/kb/files", headers=tok_t1).json()
        assert r_t_kb["code"] == 200
        r_s_kb = client.get("/api/ai/kb/files", headers=tok_s).json()
        assert r_s_kb["code"] == 403
        print("[PASS] 6. 管理员全局权限、教师知识库权限与越权拦截通过")

        # 7. 修复验证：0分钟预约、跨实验室设备预约、时段冲突、教师分权审批
        r_zero = client.post(
            "/api/reservation",
            headers=tok_s,
            json={
                "lab_id": lab_t1_id,
                "date": "2026-12-20",
                "start_time": "10:00",
                "end_time": "10:00",
            },
        ).json()
        assert r_zero["code"] != 200

        r_cross = client.post(
            "/api/reservation",
            headers=tok_s,
            json={
                "lab_id": lab_t1_id,
                "equipment_id": eq_t2_id,
                "date": "2026-12-20",
                "start_time": "10:00",
                "end_time": "12:00",
            },
        ).json()
        assert r_cross["code"] != 200 and "不属于" in r_cross["message"]

        r_ok = client.post(
            "/api/reservation",
            headers=tok_s,
            json={
                "lab_id": lab_t1_id,
                "date": "2026-12-20",
                "start_time": "10:00",
                "end_time": "12:00",
                "remark": "自动化验证",
            },
        ).json()
        assert r_ok["code"] == 200
        created_res_id = r_ok["data"]["id"]

        # 时段重合冲突
        r_dup = client.post(
            "/api/reservation",
            headers=tok_s,
            json={
                "lab_id": lab_t1_id,
                "date": "2026-12-20",
                "start_time": "11:00",
                "end_time": "13:00",
            },
        ).json()
        assert r_dup["code"] != 200 and "已预约" in r_dup["message"]

        # 首尾相接允许通过（12:00-14:00）
        r_adj = client.post(
            "/api/reservation",
            headers=tok_s,
            json={
                "lab_id": lab_t1_id,
                "date": "2026-12-20",
                "start_time": "12:00",
                "end_time": "14:00",
            },
        ).json()
        assert r_adj["code"] == 200
        adj_res_id = r_adj["data"]["id"]

        # 非负责教师 t2 审核 lab_t1 预约 -> 403
        r_aud_t2 = client.put(
            f"/api/reservation/{created_res_id}/audit",
            headers=tok_t2,
            json={"status": 1},
        ).json()
        assert r_aud_t2["code"] == 403

        # 负责教师 t1 审核 lab_t1 预约 -> 200
        r_aud_t1 = client.put(
            f"/api/reservation/{created_res_id}/audit",
            headers=tok_t1,
            json={"status": 1},
        ).json()
        assert r_aud_t1["code"] == 200

        # 重复审核 -> 拒绝
        r_aud_again = client.put(
            f"/api/reservation/{created_res_id}/audit",
            headers=tok_a,
            json={"status": 2},
        ).json()
        assert r_aud_again["code"] != 200

        # 清理第二条首尾相接测试记录
        db_clean = SessionLocal()
        db_clean.query(Reservation).filter(Reservation.id == adj_res_id).delete()
        db_clean.commit()
        db_clean.close()
        print("[PASS] 7. 预约校验、跨室设备防护、区间排重、首尾相接与教师分权审批全部通过")
    finally:
        db = SessionLocal()
        if created_res_id:
            db.query(Reservation).filter(Reservation.id == created_res_id).delete()
        db.query(Equipment).filter(Equipment.id == eq_t2_id).delete()
        db.query(Lab).filter(Lab.id.in_([lab_t1_id, lab_t2_id])).delete(synchronize_session=False)
        db.query(Teacher).filter(Teacher.id.in_([t1_id, t2_id])).delete(synchronize_session=False)
        db.query(Student).filter(Student.id == student_id).delete()
        db.query(Admin).filter(Admin.id == admin_id).delete()
        db.commit()
        db.close()

    print("\nALL 7 VERIFICATION SUITES PASSED!")


if __name__ == "__main__":
    run_all_tests()
