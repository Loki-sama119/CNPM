import cv2
import easyocr
import numpy as np
import base64
import re
from skimage.metrics import structural_similarity as ssim

class BienSoAI:
    _reader = None

    def __init__(self):
        if BienSoAI._reader is None:
            print(">>> [AI] Khoi dong EasyOCR...")
            BienSoAI._reader = easyocr.Reader(['en'], gpu=False)
        self.reader = BienSoAI._reader

    def base64_to_image(self, base64_string):
        try:
            if ',' in base64_string:
                base64_string = base64_string.split(',')[1]
            img_data = base64.b64decode(base64_string)
            np_arr = np.frombuffer(img_data, np.uint8)
            return cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        except:
            return None


    def detect_plate(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Làm nét
        blur = cv2.bilateralFilter(gray, 11, 17, 17)
        edged = cv2.Canny(blur, 30, 200)

        contours, _ = cv2.findContours(edged, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]

        for cnt in contours:
            approx = cv2.approxPolyDP(cnt, 0.018 * cv2.arcLength(cnt, True), True)

      
            if len(approx) == 4:
                x, y, w, h = cv2.boundingRect(cnt)
                plate = image[y:y+h, x:x+w]
                return plate

        return image  # fallback nếu không detect được

    def read_plate(self, plate_img):
        gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)

        # tăng độ nét
        gray = cv2.resize(gray, None, fx=2, fy=2)
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)

        results = self.reader.readtext(thresh)

        texts = []
        for (_, text, prob) in results:
            if prob > 0.25:
                clean = "".join(c for c in text if c.isalnum()).upper()
                texts.append(clean)

        if len(texts) >= 2:
            return "".join(texts)  

        elif len(texts) == 1:
            return texts[0]

        return None

   
    def validate_plate(self, text):
        if text is None:
            return None

        patterns = [
            r'^\d{2}[A-Z]\d{5}$',     # 29A12345
            r'^\d{2}[A-Z]\d{4}$',     # 29A1234
        ]

        for p in patterns:
            if re.match(p, text):
                return text

        return None

    def nhan_dien_thong_minh(self, image_input):
        image = self.base64_to_image(image_input) if isinstance(image_input, str) else image_input

        if image is None:
            return None

        try:
            plate_img = self.detect_plate(image)
            text = self.read_plate(plate_img)
            return self.validate_plate(text)
        except Exception as e:
            print(">>> Loi AI:", e)
            return None


    def so_sanh_anh(self, img1_b64, img2_b64):
        img1 = self.base64_to_image(img1_b64)
        img2 = self.base64_to_image(img2_b64)

        if img1 is None or img2 is None:
            return 0

        img1 = cv2.resize(img1, (200, 200))
        img2 = cv2.resize(img2, (200, 200))

        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

        score, _ = ssim(gray1, gray2, full=True)
        return score * 100