# Camera Stream Service - Hướng Dẫn Chạy
## Mục đích dự án
**Camera Stream Service** là service trung gian nhận luồng video từ camera Pi, xử lý frame đầu vào, phát hiện chuyển động (motion detection), và gửi snapshot phù hợp sang nhóm **AI Vision** để phân tích.
---
## Yêu cầu hệ thống
- **Python**: >= 3.8
- **OS**: Windows, macOS, Linux
- **Dependencies**:
  - `opencv-python` >= 4.5.0
  - `python-dotenv` >= 0.19.0
  - `requests` >= 2.26.0
---
## Cài đặt môi trường
### 1. Clone hoặc tải project
```bash
cd /path/to/A2\ \(Camera\ Stream\)
```
### 2. Tạo virtual environment (khuyến khích)
**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

Hoặc cài thủ công:
```bash
pip install opencv-python python-dotenv requests
```

### 4. Cấu hình file `.env`

File `.env` đã được chuẩn bị. Bạn có thể tùy chỉnh các giá trị:

```env
# Camera source
CAMERA_URL=https://camera.labaiotdnu.app/video?key=matkhau_cua_ban
CAMERA_ID=cam-gate-a
LOCATION=Main Gate A

# Motion detection
MOTION_THRESHOLD=0.5  # Ngưỡng phát hiện (0.0-1.0)
COOLDOWN_TIME=5       # Giây chờ giữa các lần phát hiện

# Frame processing
PROCESS_INTERVAL_SECONDS=1  # Xử lý 1 frame mỗi 1 giây
MAX_FRAME_WIDTH=640         # Resize frame max 640px
JPEG_QUALITY=80             # Chất lượng JPEG (0-100)

# AI Vision integration (nếu có)
AI_VISION_URL=http://localhost:5000/api/v1/detect
AI_SNAPSHOT_BASE_URL=http://localhost:8080/snapshots
AI_REQUEST_TIMEOUT=5
AI_RETRY_COUNT=2
```

---

## Cấu trúc thư mục

```
A2 (Camera Stream)//+87'
├── camera_stream_service.py          # File service chính
├── ai_vision_mock_server.py          # Server mock AI Vision (cho test)
├── .env                              # Cấu hình thực tế
├── .env.example                      # Ví dụ cấu hình
├── requirements.txt                  # Dependencies
├── HƯỚNG_DẪN_CHẠY.md                # File này
├── snapshots/                        # Thư mục lưu snapshot (tự tạo)
│   ├── cam-gate-a/
│   │   ├── 20260607_143010.jpg
│   │   └── 20260607_143015.jpg
│   └── ...
└── logs/                            # Thư mục lưu log (nếu cần)
```

---

## Chạy Camera Stream Service

### Bước 1: Khởi động AI Vision Mock Server (nếu test)

Nếu bạn có service AI Vision thực tế, bỏ qua bước này.  
Nếu muốn test, hãy chạy mock server trước:

```bash
# Terminal 1
python ai_vision_mock_server.py
```

Mock server sẽ chạy tại `http://localhost:5000/api/v1/detect`

### Bước 2: Khởi động Camera Stream Service

```bash
# Terminal 2 (hoặc terminal khác)
python camera_stream_service.py
```

### Output mong đợi

```
2026-06-16 14:30:10,123 - INFO - Thử kết nối lại camera cam-gate-a tại https://camera.labaiotdnu.app/video?key=matkhau_cua_ban
2026-06-16 14:30:11,456 - INFO - Kết nối thành công đến camera cam-gate-a
2026-06-16 14:30:11,789 - INFO - Đang nhận luồng từ cam-gate-a - Kích thước: 640 x 480
2026-06-16 14:30:40,123 - INFO - {"motion_detected": true, "motion_score": 0.82, "motion_threshold": 0.5, "snapshot_path": "snapshots/cam-gate-a/20260607_143010.jpg"}
2026-06-16 14:30:40,456 - INFO - {"event_type": "camera.ai_call_succeeded", "camera_id": "cam-gate-a", "request_id": "vision-request-a1b2c3d4", ...}
```

---

## Các tính năng chính

### 1. Đọc Camera Stream

- Kết nối MJPEG stream qua OpenCV `VideoCapture`
- Tự động reconnect nếu mất kết nối (max 2 phút)
- Kiểm tra frame rỗng hoặc không hợp lệ

### 2. Motion Detection

- So sánh frame hiện tại với frame trước dó bằng **frame difference**
- Tính motion score (tỷ lệ pixel thay đổi)
- So sánh với ngưỡng `MOTION_THRESHOLD`
- Cooldown `COOLDOWN_TIME` giây sau mỗi lần phát hiện

### 3. Tiền xử lý Frame

- Resize frame về `MAX_FRAME_WIDTH`
- Lưu snapshot JPEG với `JPEG_QUALITY`
- Gắn metadata (timestamp, camera_id, location, frame_id)

### 4. Gửi AI Vision

- Đóng gói payload JSON theo contract
- Gửi POST request đến `AI_VISION_URL`
- Retry tối đa `AI_RETRY_COUNT` lần nếu timeout
- Log lỗi JSON khi AI Vision unavailable hoặc error

### 5. Logging

Toàn bộ sự kiện được log dạng JSON để dễ parse và tích hợp:

```json
{
  "motion_detected": true,
  "motion_score": 0.82,
  "motion_threshold": 0.5,
  "snapshot_path": "snapshots/cam-gate-a/20260607_143010.jpg"
}
```

---

## Troubleshooting

### 1. Không kết nối được camera

**Lỗi:** `Cannot open camera stream`

**Giải pháp:**
- Kiểm tra URL camera đúng: `https://camera.labaiotdnu.app/video?key=matkhau_cua_ban`
- Kiểm tra kết nối Internet
- Kiểm tra firewall/proxy
- Liên hệ giảng viên nếu camera server down

### 2. Service crash

**Lỗi:** `Exception: ... `

**Giải pháp:**
- Xem log chi tiết
- Kiểm tra Python version >= 3.8
- Cài đặt lại dependencies: `pip install --upgrade opencv-python requests`

### 3. Snapshot không được lưu

**Lỗi:** `snapshots/ folder not found`

**Giải pháp:**
- Tạo thư mục thủ công:
  ```bash
  mkdir snapshots
  ```
- Service sẽ tự tạo thư mục con `snapshots/cam-gate-a/` khi cần

### 4. AI Vision call failed

**Lỗi:** `ai_timeout` hoặc `ai_unavailable`

**Giải pháp:**
- Kiểm tra `AI_VISION_URL` đúng
- Kiểm tra AI Vision service đang chạy
- Kiểm tra `AI_REQUEST_TIMEOUT` có đủ lâu không
- Nếu không có AI Vision, để `AI_VISION_URL=` trống, service sẽ skip

---

## API Contract với AI Vision

### Request Format

```json
{
  "request_id": "vision-request-a1b2c3d4",
  "event_type": "camera.motion.triggered",
  "source_service": "team-camera",
  "camera_id": "cam-gate-a",
  "timestamp": "2026-06-07T14:30:10+07:00",
  "location": "Main Gate A",
  "motion_detected": true,
  "motion_score": 0.82,
  "snapshot_url": "http://localhost:8080/snapshots/cam-gate-a/20260607_143010.jpg"
}
```

### Expected Response (HTTP 200)

```json
{
  "request_id": "vision-request-a1b2c3d4",
  "camera_id": "cam-gate-a",
  "timestamp": "2026-06-07T14:30:11+07:00",
  "detections": [
    {
      "label": "person",
      "confidence": 0.92,
      "bbox": {
        "x": 120,
        "y": 80,
        "width": 210,
        "height": 430
      }
    }
  ],
  "unknown_person": true,
  "risk_level": "warning"
}
```

---

## Dừng Service

```bash
# Ctrl + C trong terminal chạy service
```

---

## Phát triển tiếp

Để mở rộng service:

1. **Thêm API endpoint** để fetch metadata realtime
2. **Integration MQTT** để publish event sang Core Business
3. **Database** để lưu history motion events
4. **Dashboard** để monitor camera status
5. **Multiple cameras** support

---

## Liên hệ hỗ trợ

Nếu gặp vấn đề:
1. Kiểm tra `.env` configuration
2. Xem log output trên console
3. Liên hệ giảng viên hoặc team AI Vision
