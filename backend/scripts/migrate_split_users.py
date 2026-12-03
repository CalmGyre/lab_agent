"""将单表 users（含 role 字段）拆分为 students / teachers / admins 三张实体表，
为 labs 增加 teacher_id 外键，将 reservations.user_id 迁移为 student_id 并删除 users 表。

可重复执行（幂等）。
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import inspect, text

from app.database import Base, SessionLocal, engine
from app.models import Admin, Equipment, Lab, Reservation, Student, Teacher  # noqa: F401
from app.utils.password import hash_password


def run_migration() -> None:
    insp = inspect(engine)
    existing_tables = set(insp.get_table_names())
    print("迁移前数据表:", sorted(existing_tables))

    # 1. 创建新实体表（admins, teachers, students）
    Base.metadata.create_all(
        bind=engine,
        tables=[Admin.__table__, Teacher.__table__, Student.__table__],
    )

    with engine.begin() as conn:
        insp = inspect(conn)

        # 2. 如果旧 users 表存在，迁移其数据到 admins / students
        if "users" in existing_tables:
            rows = conn.execute(
                text(
                    "SELECT id, username, password, name, role, email, phone, avatar, status, create_time, update_time "
                    "FROM users ORDER BY id ASC"
                )
            ).mappings().all()

            for row in rows:
                role = (row["role"] or "student").lower()
                if role == "admin":
                    exists = conn.execute(
                        text("SELECT id FROM admins WHERE username = :u"),
                        {"u": row["username"]},
                    ).first()
                    if not exists:
                        conn.execute(
                            text(
                                "INSERT INTO admins (id, username, password, name, department, email, phone, avatar, status, create_time, update_time) "
                                "VALUES (:id, :username, :password, :name, :department, :email, :phone, :avatar, :status, :create_time, :update_time)"
                            ),
                            {
                                "id": row["id"],
                                "username": row["username"],
                                "password": row["password"],
                                "name": row["name"],
                                "department": "实验室管理中心",
                                "email": row["email"],
                                "phone": row["phone"],
                                "avatar": row["avatar"],
                                "status": row["status"],
                                "create_time": row["create_time"],
                                "update_time": row["update_time"],
                            },
                        )
                elif role == "teacher":
                    exists = conn.execute(
                        text("SELECT id FROM teachers WHERE username = :u"),
                        {"u": row["username"]},
                    ).first()
                    if not exists:
                        conn.execute(
                            text(
                                "INSERT INTO teachers (id, username, password, name, email, phone, avatar, status, create_time, update_time) "
                                "VALUES (:id, :username, :password, :name, :email, :phone, :avatar, :status, :create_time, :update_time)"
                            ),
                            {
                                "id": row["id"],
                                "username": row["username"],
                                "password": row["password"],
                                "name": row["name"],
                                "email": row["email"],
                                "phone": row["phone"],
                                "avatar": row["avatar"],
                                "status": row["status"],
                                "create_time": row["create_time"],
                                "update_time": row["update_time"],
                            },
                        )
                else:
                    exists = conn.execute(
                        text("SELECT id FROM students WHERE username = :u"),
                        {"u": row["username"]},
                    ).first()
                    if not exists:
                        conn.execute(
                            text(
                                "INSERT INTO students (id, username, password, name, email, phone, avatar, status, create_time, update_time) "
                                "VALUES (:id, :username, :password, :name, :email, :phone, :avatar, :status, :create_time, :update_time)"
                            ),
                            {
                                "id": row["id"],
                                "username": row["username"],
                                "password": row["password"],
                                "name": row["name"],
                                "email": row["email"],
                                "phone": row["phone"],
                                "avatar": row["avatar"],
                                "status": row["status"],
                                "create_time": row["create_time"],
                                "update_time": row["update_time"],
                            },
                        )
            print(f"已从 users 迁移 {len(rows)} 条账号数据")

        # 3. 为 labs 表补充 teacher_id 列和外键
        lab_cols = {c["name"] for c in insp.get_columns("labs")}
        if "teacher_id" not in lab_cols:
            conn.execute(
                text(
                    "ALTER TABLE labs ADD COLUMN teacher_id INT NULL COMMENT '负责教师ID', "
                    "ADD INDEX ix_labs_teacher_id (teacher_id), "
                    "ADD CONSTRAINT fk_labs_teacher_id FOREIGN KEY (teacher_id) REFERENCES teachers(id) ON DELETE SET NULL"
                )
            )
            print("已为 labs 添加 teacher_id 字段及外键")

        # 同步扩容 labs.img 与 equipments.img 到 VARCHAR(255)
        conn.execute(text("ALTER TABLE labs MODIFY COLUMN img VARCHAR(255) NULL COMMENT '封面图'"))
        conn.execute(text("ALTER TABLE equipments MODIFY COLUMN img VARCHAR(255) NULL COMMENT '图片'"))

        # 4. 迁移 reservations.user_id -> reservations.student_id 并重建外键指向 students.id
        res_cols = {c["name"] for c in insp.get_columns("reservations")}
        if "user_id" in res_cols and "student_id" not in res_cols:
            for fk in insp.get_foreign_keys("reservations"):
                if "user_id" in (fk.get("constrained_columns") or []):
                    conn.execute(
                        text(f"ALTER TABLE reservations DROP FOREIGN KEY `{fk['name']}`")
                    )
            conn.execute(
                text(
                    "ALTER TABLE reservations CHANGE COLUMN user_id student_id INT NOT NULL COMMENT '预约学生ID'"
                )
            )
            conn.execute(
                text(
                    "ALTER TABLE reservations ADD CONSTRAINT fk_reservations_student_id "
                    "FOREIGN KEY (student_id) REFERENCES students(id)"
                )
            )
            print("已将 reservations.user_id 迁移为 student_id -> students.id")

        # 添加 (lab_id, date, status) 复合索引加速排重查询
        res_indexes = {idx["name"] for idx in insp.get_indexes("reservations")}
        if "ix_reservations_lab_date_status" not in res_indexes:
            conn.execute(
                text(
                    "ALTER TABLE reservations ADD INDEX ix_reservations_lab_date_status (lab_id, date, status)"
                )
            )
            print("已创建复合索引 ix_reservations_lab_date_status")

        # 修复历史遗留脏数据：若预约指定了 equipment_id，确保 lab_id 与 equipment.lab_id 一致
        fixed_rows = conn.execute(
            text(
                "UPDATE reservations r "
                "JOIN equipments e ON r.equipment_id = e.id "
                "SET r.lab_id = e.lab_id "
                "WHERE r.lab_id <> e.lab_id"
            )
        ).rowcount
        if fixed_rows:
            print(f"已修复 {fixed_rows} 条跨实验室预约设备的脏数据")

        # 5. 删除旧 users 表（彻底移除带 role 字段的单表）
        if "users" in existing_tables:
            conn.execute(text("DROP TABLE users"))
            print("已删除旧 users 表")

    # 6. 初始化默认教师与管理员演示数据并绑定实验室管辖权
    db = SessionLocal()
    try:
        if db.query(Admin).count() == 0:
            db.add(
                Admin(
                    username="admin",
                    password=hash_password("123456"),
                    name="系统管理员",
                    department="实验室管理中心",
                    status=1,
                )
            )
        if db.query(Teacher).count() == 0:
            t1 = Teacher(
                username="teacher1",
                password=hash_password("123456"),
                name="赵明远",
                teacher_no="T2024001",
                title="副教授",
                department="计算机与软件学院",
                email="zhao@lab.edu.cn",
                phone="13800010001",
                status=1,
            )
            t2 = Teacher(
                username="teacher2",
                password=hash_password("123456"),
                name="李文博",
                teacher_no="T2024002",
                title="高级实验师",
                department="理工实验教学中心",
                email="li@lab.edu.cn",
                phone="13800010002",
                status=1,
            )
            db.add_all([t1, t2])
            db.flush()

            # 为现有实验室分配负责教师
            cs_keywords = ("人工智能", "计算机", "机器人", "软件")
            for lab in db.query(Lab).all():
                if lab.teacher_id is None:
                    lab.teacher_id = (
                        t1.id if any(k in lab.name for k in cs_keywords) else t2.id
                    )
            print("已初始化 2 名默认教师账号（teacher1 / teacher2，密码 123456）并分配实验室管辖权")

        db.commit()
    finally:
        db.close()

    final_tables = sorted(inspect(engine).get_table_names())
    print("迁移后数据表:", final_tables)


if __name__ == "__main__":
    run_migration()
