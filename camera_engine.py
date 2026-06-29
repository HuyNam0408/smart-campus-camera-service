import cv2
import numpy as np
import os
import datetime
import sqlite3

class CameraManager:
    def __init__(self):
        self.prev_frame = None

    def preprocess_frame(self, frame):
        # Resize về kích thước chuẩn 640x480
        return cv2.resize(frame, (640, 480))

    def detect_motion(self, frame):
        """Phát hiện motion bằng frame difference"""
        processed = self.preprocess_frame(frame)
        gray = cv2.cvtColor(processed, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)
        
        if self.prev_frame is None:
            self.prev_frame = gray
            return False, 0.0, processed
        
        # Tính độ khác biệt giữa 2 frame
        frame_delta = cv2.absdiff(self.prev_frame, gray)
        thresh = cv2.threshold(frame_delta, 25, 255, cv2.THRESH_BINARY)[1]
        
        # Tính điểm motion (tỉ lệ pixel thay đổi)
        motion_score = np.sum(thresh) / (thresh.shape[0] * thresh.shape[1] * 255)
        self.prev_frame = gray
        
        # Ngưỡng 0.02 (2%) là đủ nhạy
        return motion_score > 0.02, motion_score, processed

    def save_snapshot(self, frame, camera_id="cam-gate-a"):
        """Lưu snapshot khi phát hiện motion"""
        # Đảm bảo thư mục tồn tại
        folder = f"snapshots/{camera_id}"
        os.makedirs(folder, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{folder}/{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        return filename

    def log_event_to_db(self, event_name, db_path='surveillance.db'):
        """Ghi log vào database SQLite"""
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            # Đảm bảo bảng đã tồn tại
            cursor.execute('''CREATE TABLE IF NOT EXISTS logs 
                             (id INTEGER PRIMARY KEY AUTOINCREMENT, time TEXT, event TEXT)''')
            cursor.execute("INSERT INTO logs (time, event) VALUES (?, ?)", 
                           (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), event_name))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Database Error: {e}")