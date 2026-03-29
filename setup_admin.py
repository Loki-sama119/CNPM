import sqlite3
import os
import hashlib

DB_NAME = 'parking.db'

def force_reset():
    print(f"Đang kết nối vào {DB_NAME}...")
    
    if not os.path.exists(DB_NAME):
        print("❌ LỖI: Không tìm thấy file database!")
        print("📌 Tạo database mới...")
        create_new_db()
        return

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # Tạo bảng nếu chưa có
        cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                            username TEXT PRIMARY KEY,
                            password TEXT,
                            role TEXT DEFAULT 'staff',
                            security_question TEXT,
                            security_answer TEXT,
                            permissions TEXT
                          )''')
        
        # Hash mật khẩu "123456"
        hashed_pass = hashlib.md5("123456".encode('utf-8')).hexdigest()
        
        # Kiểm tra xem user admin 
        cursor.execute("SELECT * FROM users WHERE username = 'admin'")
        if not cursor.fetchone():
            print("⚠️ Tài khoản admin chưa tồn tại, đang tạo mới...")
            cursor.execute("""
                INSERT INTO users (username, password, role, security_question, security_answer, permissions)
                VALUES (?, ?, ?, ?, ?, ?)
            """, 
            ('admin', hashed_pass, 'admin', 'Thủ đô của Việt Nam?', 'hanoi', '{}'))
        else:
            print("🔄 Đang reset mật khẩu admin...")
            cursor.execute("""
                UPDATE users 
                SET password = ?, 
                    security_question = 'Thủ đô của Việt Nam?',
                    security_answer = 'hanoi'
                WHERE username = 'admin'
            """, (hashed_pass,))
            
        conn.commit()
        print("-" * 40)
        print("✅ THÀNH CÔNG! ĐÃ RESET XONG.")
        print("👉 Tài khoản: admin")
        print("👉 Mật khẩu: 123456")
        print("👉 Câu hỏi bảo mật: Thủ đô của Việt Nam?")
        print("👉 Câu trả lời: hanoi")
        print("-" * 40)

    except Exception as e:
        print(f"❌ LỖI: {e}")
    finally:
        conn.close()

def create_new_db():
    """Tạo database mới nếu không tồn tại"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        # Tạo bảng users
        cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                            username TEXT PRIMARY KEY,
                            password TEXT,
                            role TEXT DEFAULT 'staff',
                            security_question TEXT,
                            security_answer TEXT,
                            permissions TEXT
                          )''')
        
        # Tạo admin
        hashed_pass = hashlib.md5("123456".encode('utf-8')).hexdigest()
        cursor.execute("""
            INSERT INTO users (username, password, role, security_question, security_answer, permissions)
            VALUES (?, ?, ?, ?, ?, ?)
        """, 
        ('admin', hashed_pass, 'admin', 'Thủ đô của Việt Nam?', 'hanoi', '{}'))
        
        # Tạo bảng history
        cursor.execute('''CREATE TABLE IF NOT EXISTS history (
                            id TEXT PRIMARY KEY,
                            card_id TEXT,
                            plate TEXT,
                            type TEXT,
                            time_in TEXT,
                            time_out TEXT,
                            img_in TEXT,
                            img_out TEXT,
                            price INTEGER DEFAULT 0,
                            staff_in TEXT,
                            staff_out TEXT,
                            method TEXT
                          )''')
        
        # Tạo bảng prices
        cursor.execute('''CREATE TABLE IF NOT EXISTS prices (
                            vehicle_type TEXT PRIMARY KEY,
                            price INTEGER
                          )''')
        
        cursor.execute("INSERT OR IGNORE INTO prices VALUES ('XEMAY', 5000), ('OTO', 20000), ('LOST', 50000)")
        
        conn.commit()
        print("✅ Đã tạo database mới thành công!")
        
    except Exception as e:
        print(f"❌ Lỗi tạo database: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    force_reset()