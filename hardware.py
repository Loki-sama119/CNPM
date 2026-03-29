import serial
import time
import cv2

class ParkingHardware:
    def __init__(self, camera_source=0, com_port='COM3'):
        self.source = camera_source
        self.cap = None
        
        # --- KẾT NỐI ARDUINO ---
        try:
            self.arduino = serial.Serial(port=com_port, baudrate=9600, timeout=1)
            print(f">>> [HARDWARE] Da ket noi Arduino tai {com_port}")
        except:
            self.arduino = None
            print(">>> [HARDWARE] Canh bao: Khong tim thay Arduino (Chay che do gia lap)")

    def ket_noi_camera(self):
        print(f">>> [HARDWARE] Dang khoi tao Camera {self.source}...")
        try:
            # Kết nối camera bằng OpenCV
            self.cap = cv2.VideoCapture(self.source)
            
            if self.cap.isOpened():
                print(">>> [HARDWARE] Ket noi Camera THANH CONG!")
                # Đặt độ phân giải (tùy chọn, giúp ảnh nét hơn)
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                return self.cap
            else:
                print(">>> [HARDWARE] LOI: Khong mo duoc Camera (Kiem tra day cam)!")
                return None
        except Exception as e:
            print(f">>> [HARDWARE] LOI CAMERA: {e}")
            return None
            
    def lay_khung_hinh(self):
        """Lấy khung hình từ camera"""
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                return frame
            else:
                print(">>> [HARDWARE] Lỗi đọc frame từ camera!")
                return None
        else:
            print(">>> [HARDWARE] Camera chưa được kết nối!")
            return None

    def giai_phong(self):
        """Hàm ngắt kết nối khi tắt app"""
        if self.cap and self.cap.isOpened():
            self.cap.release()
        if self.arduino:
            self.arduino.close()

    def mo_barie(self):
        if self.arduino:
            # Gửi tín hiệu số 1 xuống Arduino để mở
            self.arduino.write(b'1')
            print(">>> [HARDWARE] Da gui lenh mo toi Arduino")
        else:
            print(">>> [GIA LAP] Mo Barie (Chua co phan cung)")
        return True