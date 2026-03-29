import webview
import threading
import sys
import time
import socket
import signal
from ai_engine import BienSoAI
from server import app

SERVER_HOST = '127.0.0.1'
SERVER_PORT = 5000


def start_server():
    """Chạy Flask server ở luồng riêng (safe cho exe)"""
    try:
        app.run(
            host=SERVER_HOST,
            port=SERVER_PORT,
            debug=False,
            use_reloader=False,
            threaded=True
        )
    except Exception as e:
        print(">>> SERVER ERROR:", e)


def wait_for_server(port, timeout=10):
    """Đợi server sẵn sàng, tránh mở webview khi server chưa chạy"""
    print(f">>> Dang doi server tai port {port}...")
    start_time = time.time()

    while time.time() - start_time < timeout:
        try:
            with socket.create_connection((SERVER_HOST, port), timeout=1):
                print(">>> Server san sang!")
                return True
        except:
            time.sleep(0.2)

    print(">>> Loi: Server khong khoi dong duoc!")
    return False


def handle_exit(signum=None, frame=None):
    """Xử lý khi người dùng đóng app hoặc gửi tín hiệu dừng"""
    print(">>> Dang thoat PMWS...")
    sys.exit(0)


if __name__ == '__main__':
    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    # 1️⃣ Chạy Flask server
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # 2️⃣ Đợi server OK
    if not wait_for_server(SERVER_PORT):
        sys.exit(1)

    # 3️⃣ Mở cửa sổ app
    webview.create_window(
        title='PMWS - HỆ THỐNG BÃI XE',
        url=f'http://{SERVER_HOST}:{SERVER_PORT}',
        width=1280,
        height=720,
        resizable=True
    )

    # 4️⃣ Start UI loop
    webview.start()

    # 5️⃣ Thoát
    handle_exit()
