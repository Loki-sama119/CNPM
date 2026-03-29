import sqlite3
import hashlib
import os
import sys
import json
import datetime
import uuid

# Fix console unicode Windows
if sys.platform.startswith('win'):
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf8', errors='ignore')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf8', errors='ignore')


class ParkingDB:
    def __init__(self):
        if getattr(sys, 'frozen', False):
            base_path = os.path.dirname(sys.executable)
        else:
            base_path = os.path.dirname(os.path.abspath(__file__))

        self.base_path = base_path
        self.db_path = os.path.join(base_path, "parking.db")
        print(f">>> [DB] Database path: {self.db_path}")

        self.create_tables_and_migrate()
        self.init_super_admin()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path, timeout=30, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _ensure_column_exists(self, cursor, table, column, alter_sql):
        cursor.execute(f"PRAGMA table_info({table})")
        cols = [r[1] for r in cursor.fetchall()]
        if column not in cols:
            cursor.execute(alter_sql)

    def create_tables_and_migrate(self):
        conn = self.get_connection()
        cur = conn.cursor()

        # Users table (RBAC)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password TEXT,
                full_name TEXT,
                role TEXT DEFAULT 'admin_user',
                permissions TEXT,
                created_by TEXT,
                security_question TEXT,
                security_answer TEXT,
                FOREIGN KEY (created_by) REFERENCES users (username)
            )
        """)

        # Parking history
        cur.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id TEXT PRIMARY KEY,
                card_id TEXT, plate TEXT, type TEXT,
                time_in TEXT, time_out TEXT,
                img_in TEXT, img_out TEXT,
                price INTEGER DEFAULT 0,
                staff_in TEXT, staff_out TEXT,
                method TEXT, note TEXT,
                customerName TEXT, customerCCCD TEXT, customerPhone TEXT,
                feePark INTEGER, feeFine INTEGER
            )
        """)

        # Pricing
        cur.execute("""
            CREATE TABLE IF NOT EXISTS prices (
                vehicle_type TEXT PRIMARY KEY,
                price INTEGER
            )
        """)
        cur.execute("INSERT OR IGNORE INTO prices VALUES ('XEMAY',5000)")
        cur.execute("INSERT OR IGNORE INTO prices VALUES ('OTO',20000)")
        cur.execute("INSERT OR IGNORE INTO prices VALUES ('LOST',50000)")

        # Active sessions (vehicles currently inside)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                card_id TEXT,
                plate TEXT,
                type TEXT,
                time_in TEXT,
                img_in TEXT,
                staff_in TEXT
            )
        """)

        # Backfill extra columns if db was created by older version
        self._ensure_column_exists(cur, "users", "full_name", "ALTER TABLE users ADD COLUMN full_name TEXT")
        self._ensure_column_exists(cur, "users", "permissions", "ALTER TABLE users ADD COLUMN permissions TEXT")
        self._ensure_column_exists(cur, "users", "security_question", "ALTER TABLE users ADD COLUMN security_question TEXT")
        self._ensure_column_exists(cur, "users", "security_answer", "ALTER TABLE users ADD COLUMN security_answer TEXT")

        conn.commit()
        conn.close()

    def init_super_admin(self):
        conn = self.get_connection()
        cur = conn.cursor()

        cur.execute("SELECT 1 FROM users WHERE role='super_admin'")
        if not cur.fetchone():
            pwd = hashlib.md5("superadmin".encode()).hexdigest()
            cur.execute(
                """
                INSERT INTO users (username, password, full_name, role, permissions, security_question, security_answer)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                ('superadmin', pwd, 'Super Admin', 'super_admin', json.dumps({}), 'Cau hoi bao mat?', 'admin'),
            )
            conn.commit()

        # Ensure default admin user for UI reset flow
        cur.execute("SELECT 1 FROM users WHERE username='admin'")
        if not cur.fetchone():
            pwd = hashlib.md5("123456".encode()).hexdigest()
            perms = json.dumps({"checkin": True, "checkout": True, "lostcard": True, "reports": True, "pricing": True, "users": True})
            cur.execute(
                """
                INSERT INTO users (username, password, full_name, role, permissions, security_question, security_answer, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ('admin', pwd, 'Administrator', 'admin', perms, 'Ma reset mat khau la gi?', 'hanoi', 'superadmin'),
            )
            conn.commit()

        conn.close()

    # RBAC helpers
    def get_user_role(self, username):
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT role FROM users WHERE username=?", (username,))
        row = cur.fetchone()
        conn.close()
        return row['role'] if row else None

    def add_user(self, creator_username, new_username, new_password, role):
        creator_role = self.get_user_role(creator_username)

        can_create = False
        if creator_role == 'super_admin' and role == 'admin_manager':
            can_create = True
        elif creator_role == 'admin_manager' and role == 'admin_user':
            can_create = True

        if not can_create:
            return False, f"Quyen {creator_role} khong duoc phep tao {role}!"

        conn = self.get_connection()
        cur = conn.cursor()
        try:
            hashed = hashlib.md5(new_password.encode()).hexdigest()
            cur.execute(
                "INSERT INTO users (username, password, role, created_by) VALUES (?, ?, ?, ?)",
                (new_username, hashed, role, creator_username),
            )
            conn.commit()
            return True, "Them nguoi dung thanh cong"
        except sqlite3.IntegrityError:
            return False, "Ten dang nhap da ton tai"
        finally:
            conn.close()

    # Core business helpers
    def check_login(self, username, password):
        hashed = hashlib.md5(password.encode()).hexdigest()
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT password, role, permissions FROM users WHERE username=?", (username,))
        row = cur.fetchone()
        conn.close()
        if row and row["password"] == hashed:
            return True, row["role"], json.loads(row["permissions"] or "{}")
        return False, None, None

    def xe_vao(self, bien_so, anh_vao, staff_in="unknown"):
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            hid = str(uuid.uuid4())
            time_in = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute(
                "INSERT INTO history (id, plate, time_in, img_in, staff_in) VALUES (?, ?, ?, ?, ?)",
                (hid, bien_so, time_in, anh_vao, staff_in),
            )
            conn.commit()
            return True, "Xe vao thanh cong"
        except Exception as e:
            return False, str(e)
        finally:
            conn.close()

    def get_security_question(self, username):
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT security_question FROM users WHERE username=?", (username,))
        row = cur.fetchone()
        conn.close()
        if row and row["security_question"]:
            return True, row["security_question"]
        return False, "Tai khoan khong ton tai"

    def reset_password(self, username, answer, new_password):
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT security_answer FROM users WHERE username=?", (username,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False, "Tai khoan khong ton tai"
        db_answer = (row["security_answer"] or "").strip().lower()
        if db_answer != (answer or "").strip().lower():
            conn.close()
            return False, "Cau tra loi sai"
        hashed = hashlib.md5(new_password.encode()).hexdigest()
        cur.execute("UPDATE users SET password=? WHERE username=?", (hashed, username))
        conn.commit()
        conn.close()
        return True, "Da doi mat khau thanh cong"

    def lay_lich_su(self, limit=200):
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT * FROM history ORDER BY datetime(time_in) DESC LIMIT ?", (limit,))
            rows = cur.fetchall()
        finally:
            conn.close()
        return rows
