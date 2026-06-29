import cv2
import time
import uuid
import requests
import logging
import os
from datetime import datetime
from camera_engine import CameraManager

# Cấu hình log
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CameraStreamService")

# Cấu hình URL (Nên lấy từ biến môi trường trong tương lai)
AI_VISION_URL = "http://localhost:5001/api/v1/detect"
CAMERA_URL = "https://camera.labaiotdnu.app/video?key=matkhau_cua_ban"

# --- HÀM GỬI DỮ LIỆU ĐẾN NHÓM AI (ĐÃ THÊM) ---
def send_to_ai_team(frame_data):
    try:
        response = requests.post(AI_VISION_URL, json=frame_data, timeout=5)
        if response.status_code == 200:
            return response.json()
        else:
            logger.warning(f"AI Team returned error code: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        logger.error(f"Không thể kết nối tới AI Vision tại {AI_VISION_URL}: {e}")
        return None
# ----------------------------------------------

def run_service():
    # Kiểm tra và tạo thư mục chứa ảnh
    os.makedirs("snapshots", exist_ok=True)
    cam_manager = CameraManager()
    cap = cv2.VideoCapture(CAMERA_URL)
    last_trigger_time = 0
    
    logger.info("Camera Stream Service đã khởi động và đang kết nối tới camera...")

    while True:
        ret, frame = cap.read()
        if not ret:
            logger.error("Không thể đọc frame từ camera, thử lại sau 5 giây...")
            time.sleep(5)
            # Thử khởi động lại kết nối nếu mất stream
            cap = cv2.VideoCapture(CAMERA_URL)
            continue

        # Xử lý motion
        has_motion, score, processed_frame = cam_manager.detect_motion(frame)

        if has_motion and (time.time() - last_trigger_time > 5):
            # 1. Lưu ảnh qua hàm của CameraManager
            img_path = cam_manager.save_snapshot(processed_frame)
            
            # 2. Ghi log vào Database
            cam_manager.log_event_to_db(f"Motion Detected (Score: {score:.4f})")
            
            # 3. Tạo payload gửi sang AI Vision
            payload = {
                "request_id": f"vision-{uuid.uuid4().hex[:8]}",
                "camera_id": "cam-gate-a",
                "timestamp": datetime.now().isoformat(),
                "location": "Main Gate A",
                "motion_score": float(round(score, 2)),
                "snapshot_url": f"http://camera-stream:5001/{img_path}"
            }

            # 4. Gọi hàm gửi sang nhóm AI
            ai_result = send_to_ai_team(payload)
            
            if ai_result:
                logger.info(f"Đã gửi dữ liệu sang AI thành công. Kết quả nhận về: {ai_result}")
            
            last_trigger_time = time.time()

        # Tối ưu CPU
        time.sleep(0.1)

if __name__ == "__main__":
    run_service()