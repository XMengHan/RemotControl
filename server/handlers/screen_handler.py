"""
屏幕监控处理器
"""
import io
import base64
import pyautogui
from PIL import ImageGrab


class ScreenHandler:
    """屏幕操作处理器"""

    @staticmethod
    def get_screen_size():
        """获取屏幕分辨率"""
        try:
            width, height = pyautogui.size()
            return {'width': width, 'height': height}
        except Exception as e:
            return {'width': 1920, 'height': 1080}  # 默认值

    @staticmethod
    def capture_screen(quality=50, resize_ratio=0.5):
        """
        截取屏幕
        :param quality: JPEG压缩质量 (1-100)
        :param resize_ratio: 缩放比例 (0.1-1.0)，越小传输越快
        :return: Base64编码的图片数据
        """
        try:
            # 1. 截图
            screenshot = ImageGrab.grab()

            # 2. 缩放 (为了提高传输速度)
            if resize_ratio < 1.0:
                original_size = screenshot.size
                new_size = (int(original_size[0] * resize_ratio), int(original_size[1] * resize_ratio))
                screenshot = screenshot.resize(new_size)

            # 3. 转换为字节流
            img_byte_arr = io.BytesIO()
            # optimize=True 和 quality 控制压缩
            screenshot.save(img_byte_arr, format='JPEG', quality=quality, optimize=True)
            img_bytes = img_byte_arr.getvalue()

            # 4. Base64编码
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')

            return {
                'status': 'ok',
                'data': img_base64,
                'format': 'jpeg',
                'size': len(img_bytes)
            }

        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def handle_mouse_event(event_type, x, y, button=None):
        """
        处理鼠标事件
        :param event_type: move, click, double_click
        :param x: 目标X坐标
        :param y: 目标Y坐标
        :param button: left, right, middle
        """
        try:
            # 安全防范：避免鼠标移动到角落触发 PyAutoGUI 的 FailSafe
            pyautogui.FAILSAFE = False

            if event_type == 'move':
                pyautogui.moveTo(x, y)

            elif event_type == 'click':
                if button not in ['left', 'right', 'middle']:
                    button = 'left'
                pyautogui.click(x=x, y=y, button=button)

            elif event_type == 'double_click':
                pyautogui.doubleClick(x=x, y=y)

            elif event_type == 'press':
                pyautogui.mouseDown(x=x, y=y, button=button)

            elif event_type == 'release':
                pyautogui.mouseUp(x=x, y=y, button=button)

            return {'status': 'ok'}

        except Exception as e:
            return {'status': 'error', 'message': str(e)}
