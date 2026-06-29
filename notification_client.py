import os
import requests
import json
import logging # Thêm logging để quản lý log chuyên nghiệp hơn

# Cấu hình log
logger = logging.getLogger("NotificationClient")

# Sửa lại URL cho đúng endpoint đã xác nhận
B6_URL = os.getenv("B6_SERVICE_URL", "http://26.155.229.84:8000/internal/evaluate-sensor")

def send_alert_to_b6(alert_data):
    print(">>> Hàm send_alert_to_b6 đã được gọi!")
    """
    Gửi dữ liệu cảnh báo tới service của nhóm B6.
    alert_data: dict chứa dữ liệu cần gửi.
    """
    headers = {"Content-Type": "application/json"}
    
    try:
        logger.info(f"Đang đẩy dữ liệu sang nhóm B6 tại: {B6_URL}")
        
        # Gửi request với timeout 5 giây
        response = requests.post(B6_URL, json=alert_data, headers=headers, timeout=5)
        
        # Kiểm tra mã trạng thái phản hồi
        if response.status_code in [200, 202]:
            logger.info(f"Nhóm B6 phản hồi thành công: {response.status_code}")
            return True
        else:
            logger.warning(f"B6 phản hồi mã {response.status_code} - Nội dung: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        logger.error("Lỗi: Timeout khi kết nối tới B6 (Server B6 quá tải hoặc chậm)")
        return False
    except requests.exceptions.ConnectionError:
        logger.error("Lỗi: Không thể kết nối tới server B6 (Kiểm tra lại Radmin/IP/VPN)")
        return False
    except Exception as e:
        logger.error(f"Lỗi không xác định khi gửi tới B6: {e}")
        return False