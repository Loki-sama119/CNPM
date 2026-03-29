from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import json
import os

from ai_engine import BienSoAI
from database import ParkingDB

app = Flask(__name__)
CORS(app)

BASE_PATH = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_PATH, "parking_data.json")

ai_engine = BienSoAI()
db = ParkingDB()

DEFAULT_DATA = {
    "users": [
        {
            "u": "admin",
            "p": "123456",
            "name": "Administrator",
            "role": "admin",
            "permissions": {
                "checkin": True,
                "checkout": True,
                "lostcard": True,
                "reports": True,
                "pricing": True,
                "users": True,
            },
        }
    ],
    "prices": {"XEMAY": 5000, "OTO": 20000, "LOST": 50000},
    "sessions": [],
    "history": [],
}


@app.route("/")
def index():
    return render_template("index.html")


# ---- CORE DATA SYNC (phuc vu UI tai offline/desktop) ----
@app.route("/api/load_data", methods=["GET"])
def api_load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return jsonify({"success": True, "data": data})
        except Exception as e:
            return jsonify({"success": False, "msg": f"Doc file loi: {e}"})
    return jsonify({"success": True, "data": DEFAULT_DATA})


@app.route("/api/save_data", methods=["POST"])
def api_save_data():
    try:
        data = request.get_json(force=True)
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)})


# ---- AI & SO SANH ANH ----
@app.route("/api/read_plate", methods=["POST"])
def api_read_plate():
    payload = request.get_json(force=True)
    img_b64 = payload.get("image")
    if not img_b64:
        return jsonify({"success": False, "msg": "Thieu anh base64"})
    plate = ai_engine.nhan_dien_thong_minh(img_b64)
    if plate:
        return jsonify({"success": True, "plate": plate})
    return jsonify({"success": False, "msg": "Khong nhan dien duoc"})


@app.route("/api/compare_images", methods=["POST"])
def api_compare_images():
    payload = request.get_json(force=True)
    img1 = payload.get("img1")
    img2 = payload.get("img2")
    if not img1 or not img2:
        return jsonify({"success": False, "msg": "Thieu anh so sanh"})
    score = int(ai_engine.so_sanh_anh(img1, img2))
    return jsonify({"success": True, "score": score})


# ---- RESET/QUEN MAT KHAU ADMIN ----
@app.route("/api/admin_forgot_check", methods=["POST"])
def api_admin_forgot_check():
    payload = request.get_json(force=True)
    username = payload.get("username")
    ok, question = db.get_security_question(username)
    return jsonify({"success": ok, "question": question if ok else None, "msg": question if not ok else ""})


@app.route("/api/admin_reset_pass", methods=["POST"])
def api_admin_reset_pass():
    payload = request.get_json(force=True)
    username = payload.get("username")
    answer = payload.get("answer")
    new_password = payload.get("new_password")
    ok, msg = db.reset_password(username, answer, new_password)
    return jsonify({"success": ok, "msg": msg})


# ---- CAC API CU (giu lai de tuong thich, khong sua logic) ----
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.json
    username = data.get("username")
    password = data.get("password")
    success, role, perms = db.check_login(username, password)
    if success:
        return jsonify({"success": True, "role": role, "permissions": perms, "username": username})
    return jsonify({"success": False, "msg": "Sai tai khoan hoac mat khau"})


@app.route("/api/users/add", methods=["POST"])
def api_add_user():
    data = request.json
    creator = data.get("creator")
    new_u = data.get("username")
    new_p = data.get("password")
    new_r = data.get("role")
    success, msg = db.add_user(creator, new_u, new_p, new_r)
    return jsonify({"success": success, "msg": msg})


@app.route("/api/parking/checkin", methods=["POST"])
def api_checkin():
    data = request.json
    plate = data.get("plate")
    img_b64 = data.get("image")
    staff = data.get("staff")
    if not plate and img_b64:
        plate = ai_engine.nhan_dien_thong_minh(img_b64)
    if not plate:
        return jsonify({"success": False, "msg": "Khong nhan dien duoc bien so"})
    success, msg = db.xe_vao(plate, img_b64, staff)
    return jsonify({"success": success, "msg": msg, "plate": plate})


@app.route("/api/parking/history", methods=["GET"])
def api_get_history():
    rows = db.lay_lich_su() if hasattr(db, "lay_lich_su") else []
    history = [dict(row) for row in rows] if rows else []
    return jsonify({"success": True, "data": history})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
