from camera_engine import CameraManager
import cv2
import numpy as np

# Giả lập một tấm ảnh đen (frame)
dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)

manager = CameraManager()
# Lưu thử 1 ảnh
path = manager.save_snapshot(dummy_frame)
# Ghi thử 1 log
manager.log_event_to_db("Test: Chuyển động giả lập thành công")

print(f"Đã test xong! Kiểm tra file {path} và Database.")