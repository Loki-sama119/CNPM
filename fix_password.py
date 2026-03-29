#!/usr/bin/env python3
# fix_password.py - Đã sửa lỗi để khớp với database.py

import sqlite3
import hashlib
import os

def fix_admin_password():
    """Sửa mật khẩu admin về @11 và đảm bảo có security answer"""
    
    db_path = "parking.db"
    if not os.path.exists(db_path):
        print("❌ Không tìm thấy database!")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # 1. Kiểm tra admin có tồn tại không
        cursor.execute("SELECT * FROM users WHERE username='admin'")
        admin = cursor.fetchone()
        
        if not admin:
            print("❌ Admin không tồn tại, đang tạo mới...")
            # Tạo admin mới với mật khẩu @11
            hash_at11 = hashlib.md5("@11".encode('utf-8')).hexdigest()
            cursor.execute("""
                INSERT INTO users (username, password, role, security_question, security_answer, permissions)
                VALUES (?, ?, ?, ?, ?, ?)
            """, ('admin', hash_at11, 'admin', 'Thủ đô của Việt Nam?', 'hanoi', '{}'))
        else:
            print("🔄 Đang cập nhật admin...")
            # Cập nhật mật khẩu về @11
            hash_at11 = hashlib.md5("@11".encode('utf-8')).hexdigest()
            
            # Cập nhật tất cả thông tin admin
            cursor.execute("""
                UPDATE users 
                SET password = ?,
                    security_question = 'Thủ đô của Việt Nam?',
                    security_answer = 'hanoi'
                WHERE username = 'admin'
            """, (hash_at11,))
        
        conn.commit()
        
        # Xác nhận lại dữ liệu sau khi lưu
        cursor.execute("SELECT username, password, security_answer FROM users WHERE username='admin'")
        updated = cursor.fetchone()
        
        print("\n" + "="*50)
        print("✅ ĐÃ FIX THÀNH CÔNG!")
        print("="*50)
        print(f"Username: {updated[0]}")
        print(f"Password hash: {updated[1]}")
        print(f"Security answer: {updated[2]}")
        print("\n👉 Mật khẩu hiện tại: @11")
        print("👉 Câu hỏi bảo mật: Thủ đô của Việt Nam?")
        print("👉 Câu trả lời: hanoi")
        print("="*50)
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    finally:
        conn.close()

def test_login():
    """Test login với các mật khẩu sau khi fix"""
    from database import ParkingDB
    
    db = ParkingDB()
    
    print("\n" + "="*50)
    print("BẮT ĐẦU KIỂM TRA (TESTING)")
    print("="*50)
    
    # 1. Test đăng nhập với @11
    print("\n1. Kiểm tra đăng nhập với mật khẩu @11:")
    # Hàm check_login trong database.py của bạn trả về (success, role, permissions)
    success, role, perms = db.check_login('admin', '@11')
    print(f"   Kết quả: {'THÀNH CÔNG' if success else 'THẤT BẠI'}")
    
    # 2. Test reset mật khẩu sang '123456'
    print("\n2. Kiểm tra hàm Reset mật khẩu (Reset -> '123456'):")
    # SỬA LỖI Ở ĐÂY: Gọi đúng tên hàm xac_thuc_admin_reset_password và bỏ tham số 'admin' thừa
    success, msg = db.xac_thuc_admin_reset_password('hanoi', '123456')
    print(f"   Kết quả: {success}, Thông báo: {msg}")
    
    # 3. Kiểm tra đăng nhập với mật khẩu mới
    if success:
        print("\n3. Kiểm tra đăng nhập với mật khẩu mới '123456':")
        success_new, _, _ = db.check_login('admin', '123456')
        print(f"   Kết quả: {'THÀNH CÔNG' if success_new else 'THẤT BẠI'}")
    
    print("\n" + "="*50)

if __name__ == "__main__":
    print("🛠️  FIX ADMIN PASSWORD TOOL")
    print("-" * 40)
    
    fix_admin_password()
    test_login()