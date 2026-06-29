import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify

def setup_logger() -> logging.Logger:
    """Cấu hình logger cho mock server."""
    logger = logging.getLogger("AIVisionMockServer")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

logger = setup_logger()
app = Flask(__name__)

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
    return response

# --- CÁC ROUTE ĐỊNH NGHĨA ---

def process_vision_logic(payload):
    """Hàm xử lý logic chung cho cả 2 endpoint."""
    request_id = payload.get("request_id", "unknown")
    camera_id = payload.get("camera_id", "unknown")
    
    mock_response = {
        "request_id": request_id,
        "camera_id": camera_id,
        "timestamp": datetime.now().astimezone().isoformat(),
        "detections": [
            {"label": "person", "confidence": 0.92, "bbox": {"x": 120, "y": 80, "width": 210, "height": 430}},
        ],
        "unknown_person": True,
        "risk_level": "warning",
    }
    return mock_response

# Route 1: Dành cho Camera Stream hiện tại đang gọi tới
@app.route("/api/v1/detect", methods=["POST", "OPTIONS"])
def detect_v1():
    if request.method == "OPTIONS": return jsonify({"status": "preflight_ok"}), 200
    payload = request.get_json()
    if not payload: return jsonify({"error": "Empty payload"}), 400
    return jsonify(process_vision_logic(payload)), 200

# Route 2: Dành cho cấu hình chuẩn hệ thống cũ
@app.route("/access/check", methods=["POST", "OPTIONS"])
def access_check():
    if request.method == "OPTIONS": return jsonify({"status": "preflight_ok"}), 200
    payload = request.get_json()
    if not payload: return jsonify({"error": "Empty payload"}), 400
    return jsonify(process_vision_logic(payload)), 200

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "ai-vision-mock"}), 200

if __name__ == "__main__":
    logger.info("Starting AI Vision Mock Server...")
    # Lưu ý: Nếu bạn muốn chạy Dashboard trên 5000, 
    # hãy đổi port của server này thành 5001 tại đây.
    app.run(host="0.0.0.0", port=5001, debug=False)