import cv2 
import time 
import uuid 
import requests 
import logging 
import os 
import sqlite3 
import json 
import paho.mqtt.client as mqtt 
from datetime import datetime, timezone, timedelta 
from camera_engine import CameraManager 
from notification_client import send_alert_to_b6 
from flask import Flask, render_template, Response, jsonify, request, send_from_directory 
import threading 

# Cấu hình log theo múi giờ Việt Nam 
logging.basicConfig(level=logging.INFO) 
logger = logging.getLogger("CameraStreamService") 

app = Flask(__name__) 
current_frame = None 
is_ai_enabled = True 
DB_PATH = "surveillance.db" 

# Helper lấy thời gian chuẩn VN 
def get_vn_time(): 
    return datetime.now(timezone(timedelta(hours=7))) 

def init_db(): 
    conn = sqlite3.connect(DB_PATH) 
    cursor = conn.cursor() 
    cursor.execute(''' 
        CREATE TABLE IF NOT EXISTS logs ( 
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            message TEXT NOT NULL, 
            timestamp TEXT NOT NULL 
        ) 
    ''') 
    conn.commit() 
    conn.close() 

def get_db_connection(): 
    conn = sqlite3.connect(DB_PATH) 
    conn.row_factory = sqlite3.Row 
    return conn 

init_db() 

# --- HÀM MQTT ĐÃ HOÀN THIỆN --- 
def publish_to_mqtt(event_data): 
    topic = "smart-campus/events/camera" 
    try: 
        # Đảm bảo client đã kết nối trước khi publish
        if client.is_connected():
            result = client.publish(topic, json.dumps(event_data)) 
            if result.rc == mqtt.MQTT_ERR_SUCCESS: 
                logger.info(f"Đã đẩy event lên MQTT topic: {topic}") 
            else: 
                logger.error("Lỗi khi đẩy MQTT") 
        else:
            logger.warning("MQTT Client chưa kết nối, bỏ qua publish")
    except Exception as e: 
        logger.error(f"Lỗi kết nối MQTT: {e}") 

@app.route('/') 
def index(): 
    return render_template('index.html') 

@app.route('/health', methods=['GET']) 
def health_check(): 
    return jsonify({ 
        "status": "ok", 
        "service": "camera-stream-service", 
        "timestamp": get_vn_time().isoformat() 
    }) 

@app.route('/video_feed') 
def video_feed(): 
    def generate(): 
        global current_frame 
        while True: 
            if current_frame is not None: 
                _, buffer = cv2.imencode('.jpg', current_frame.copy()) 
                yield (b'--frame\r\n' 
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n') 
            time.sleep(0.05) 
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame') 

@app.route('/snapshots/<path:filename>') 
def serve_snapshots(filename): 
    return send_from_directory('snapshots', filename) 

@app.route('/api/get-logs', methods=['GET']) 
def get_logs(): 
    conn = get_db_connection() 
    logs = conn.execute('SELECT message, timestamp FROM logs ORDER BY timestamp DESC LIMIT 20').fetchall() 
    conn.close() 
    return jsonify([dict(row) for row in logs]) 

@app.route('/api/chart-data', methods=['GET']) 
def get_chart_data(): 
    return jsonify({"labels": ["Morning", "Afternoon", "Evening"], "values": [10, 50, 30]}) 

@app.route('/api/alarm', methods=['POST']) 
def alarm(): 
    logger.info("Manual Alarm Triggered") 
    return jsonify({"status": "success"}) 

@app.route('/api/toggle-ai', methods=['POST']) 
def toggle_ai(): 
    global is_ai_enabled 
    is_ai_enabled = not is_ai_enabled 
    return jsonify({"status": f"AI {'Enabled' if is_ai_enabled else 'Disabled'}"}) 

# MQTT & AI Cấu hình
MQTT_BROKER = os.getenv("MQTT_BROKER", "mqtt_broker")
MQTT_PORT = 1883 
AI_VISION_URL = "http://ai-vision-mock:5001/api/v1/detect" 
CAMERA_URL = os.getenv("CAMERA_URL", "https://camera.labaiotdnu.app/video?key=matkhau_cua_ban") 

# Khởi tạo MQTT Client
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2) 
try: 
    client.connect(MQTT_BROKER, MQTT_PORT, 60) 
    client.loop_start() 
    logger.info("Kết nối MQTT thành công!")
except Exception as e: 
    logger.error(f"Không thể kết nối MQTT: {e}") 

def ai_worker(snapshot_path, motion_score): 
    filename = os.path.basename(snapshot_path) 
    snapshot_url = f"http://camera-stream:5000/snapshots/{filename}" 
    now_str = get_vn_time().isoformat() 
    
    payload = { 
        "event_id": str(uuid.uuid4()), 
        "camera_id": "cam-gate-a", 
        "timestamp": now_str, 
        "motion_score": float(motion_score), 
        "snapshot_url": snapshot_url, 
        "motion_detected": True, 
        "risk_level": "nguy hiểm" 
    } 
    
    # 1. Gửi REST (AI Vision) 
    try: 
        response = requests.post(AI_VISION_URL, json=payload, timeout=5) 
        if response.status_code == 200: 
            ai_result = response.json() 
            if any(d.get("label") == "person" for d in ai_result.get("detections", [])): 
                conn = get_db_connection() 
                conn.execute('INSERT INTO logs (message, timestamp) VALUES (?, ?)', (f"AI Detected Person", now_str)) 
                conn.commit()
                conn.close() 
                send_alert_to_b6({"event": "AI_DETECTED_HUMAN", "ai_result": ai_result}) 
    except Exception as e: 
        logger.error(f"Lỗi gọi AI: {e}") 
    
    # 2. Gửi MQTT 
    publish_to_mqtt(payload) 

def run_service(): 
    global current_frame, is_ai_enabled 
    logger.info(">>> BẮT ĐẦU CHẠY RUN_SERVICE...") 
    os.makedirs("snapshots", exist_ok=True) 
    cam_manager = CameraManager() 
    error_count = 0 
    cap = cv2.VideoCapture(CAMERA_URL) 
    last_trigger_time = 0 
    
    while True: 
        ret, frame = cap.read() 
        if not ret: 
            error_count += 1 
            logger.warning(f"Lỗi đọc stream camera (lần {error_count}).") 
            cap.release() 
            time.sleep(2) 
            cap = cv2.VideoCapture(CAMERA_URL) 
            if error_count > 5: 
                cam_manager = CameraManager() 
                error_count = 0 
            continue 
        
        error_count = 0 
        current_frame = frame 
        
        if is_ai_enabled: 
            has_motion, score, processed_frame = cam_manager.detect_motion(frame) 
            if has_motion and (time.time() - last_trigger_time > 5): 
                img_path = cam_manager.save_snapshot(processed_frame) 
                if img_path and os.path.exists(img_path): 
                    threading.Thread(target=ai_worker, args=(img_path, score), daemon=True).start() 
                    last_trigger_time = time.time() 
        time.sleep(0.03) 

if __name__ == "__main__": 
    threading.Thread(target=run_service, daemon=True).start() 
    app.run(host='0.0.0.0', port=5000, debug=False)