"""
屏幕监控窗口 (支持画质切换版)
"""
import base64
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QCheckBox, QScrollArea,
                             QMessageBox, QSizePolicy, QComboBox)  # ⭐ 新增 QComboBox
from PyQt5.QtCore import Qt, QTimer, QEvent
from PyQt5.QtGui import QPixmap, QImage
from common.protocol import *
from common.message import Message, send_message, receive_message


class ScreenMonitorWindow(QMainWindow):
    """屏幕监控窗口"""

    def __init__(self, client_socket, client_name, parent=None):
        super().__init__(parent)
        self.client_socket = client_socket
        self.client_name = client_name
        self.is_running = False

        # 屏幕尺寸初始化
        self.server_width = 1920
        self.server_height = 1080
        self.display_width = 800
        self.display_height = 600

        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle(f"屏幕监控 - {self.client_name}")
        self.resize(1000, 750)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        # 1. 工具栏
        toolbar = QHBoxLayout()

        self.start_btn = QPushButton("▶️ 开始监控")
        self.start_btn.clicked.connect(self.toggle_monitoring)
        toolbar.addWidget(self.start_btn)

        # ⭐ 新增：画质选择
        toolbar.addWidget(QLabel("画质:"))
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["流畅 (低)", "标准 (中)", "高清 (原画)"])
        self.quality_combo.setCurrentIndex(1)  # 默认选中标准
        self.quality_combo.setFixedWidth(100)
        toolbar.addWidget(self.quality_combo)

        self.control_cb = QCheckBox("🖱️ 开启鼠标控制")
        self.control_cb.setChecked(False)
        toolbar.addWidget(self.control_cb)

        self.info_label = QLabel("状态: 就绪")
        toolbar.addWidget(self.info_label)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        # 2. 屏幕显示区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignCenter)

        self.screen_label = QLabel()
        self.screen_label.setAlignment(Qt.AlignCenter)
        self.screen_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.screen_label.setMouseTracking(True)
        self.screen_label.installEventFilter(self)

        self.scroll_area.setWidget(self.screen_label)
        layout.addWidget(self.scroll_area)

    def toggle_monitoring(self):
        """开始/停止监控"""
        if not self.is_running:
            self.is_running = True
            self.start_btn.setText("⏹️ 停止监控")
            self.start_btn.setStyleSheet("background-color: #ffcccc;")
            self.quality_combo.setEnabled(False)  # 运行时禁止切换画质，防止逻辑混乱
            self.request_next_frame()
        else:
            self.is_running = False
            self.start_btn.setText("▶️ 开始监控")
            self.start_btn.setStyleSheet("")
            self.quality_combo.setEnabled(True)

    def request_next_frame(self):
        """请求下一帧画面"""
        if not self.is_running:
            return

        try:
            # ⭐ 根据下拉框获取画质参数
            # index 0: 流畅 (0.5倍缩放, 30质量)
            # index 1: 标准 (0.75倍缩放, 60质量)
            # index 2: 高清 (1.0原画, 85质量)
            idx = self.quality_combo.currentIndex()
            if idx == 0:
                resize, quality = 0.5, 30
            elif idx == 1:
                resize, quality = 0.75, 60
            else:
                resize, quality = 1.0, 85

            request = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_SCREEN_CAPTURE,
                data={'quality': quality, 'resize': resize}
            )

            if not send_message(self.client_socket, request):
                self.is_running = False
                self.info_label.setText("状态: 发送失败")
                return

            response = receive_message(self.client_socket)

            if response and response.data.get('status') == 'ok':
                img_data = response.data.get('data')
                self.update_screen(img_data)
                QTimer.singleShot(10, self.request_next_frame)
            else:
                self.info_label.setText("状态: 获取失败")
                self.is_running = False
                self.start_btn.setText("▶️ 开始监控")
                self.quality_combo.setEnabled(True)

        except Exception as e:
            print(f"ERROR: 监控循环出错: {e}")
            self.is_running = False
            self.start_btn.setText("▶️ 开始监控")
            self.quality_combo.setEnabled(True)

    def update_screen(self, base64_data):
        """更新屏幕显示"""
        try:
            img_bytes = base64.b64decode(base64_data)
            image = QImage.fromData(img_bytes)

            # 记录服务端真实分辨率
            self.server_width = image.width()
            self.server_height = image.height()

            pixmap = QPixmap.fromImage(image)

            # 获取当前 ScrollArea 的可视区域大小
            view_size = self.scroll_area.viewport().size()

            # 缩放图片以适应窗口 (保持比例)
            scaled_pixmap = pixmap.scaled(
                view_size,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )

            # ⭐ 关键：记录缩放后的图片在界面上实际占据的宽和高
            self.display_width = scaled_pixmap.width()
            self.display_height = scaled_pixmap.height()

            self.screen_label.setPixmap(scaled_pixmap)

            # 更新状态栏
            quality_text = self.quality_combo.currentText()
            self.info_label.setText(f"状态: 监控中 [{quality_text}] ({self.server_width}x{self.server_height})")

        except Exception as e:
            print(f"ERROR: 图片显示失败: {e}")

    def eventFilter(self, source, event):
        """事件过滤器：处理鼠标控制"""
        if source == self.screen_label and self.is_running and self.control_cb.isChecked():
            if event.type() == QEvent.MouseButtonPress:
                self.handle_mouse_click(event.pos(), event.button(), 'press')
                return True
            elif event.type() == QEvent.MouseButtonRelease:
                self.handle_mouse_click(event.pos(), event.button(), 'release')
                return True
            elif event.type() == QEvent.MouseButtonDblClick:
                self.handle_mouse_click(event.pos(), event.button(), 'double_click')
                return True

        return super().eventFilter(source, event)

    def handle_mouse_click(self, pos, button, action_type):
        """处理鼠标点击转换与发送（修复坐标偏移版）"""
        try:
            if self.display_width == 0 or self.display_height == 0:
                return

            # 1. 计算偏移量 (当图片居中时，左右上下会有留白)
            # label的宽度 - 图片实际显示的宽度 = 总留白，除以2就是单边偏移
            offset_x = (self.screen_label.width() - self.display_width) / 2
            offset_y = (self.screen_label.height() - self.display_height) / 2

            # 2. 计算相对于图片的坐标
            # 鼠标在Label上的坐标 - 偏移量 = 鼠标在图片上的坐标
            img_x = pos.x() - offset_x
            img_y = pos.y() - offset_y

            # 3. 边界检查：如果点击了留白区域，直接忽略
            if img_x < 0 or img_x > self.display_width:
                return
            if img_y < 0 or img_y > self.display_height:
                return

            # 4. 坐标映射转换
            # 真实坐标 = (图片上坐标 / 图片显示宽度) * 真实宽度
            real_x = int((img_x / self.display_width) * self.server_width)
            real_y = int((img_y / self.display_height) * self.server_height)

            # 5. 处理按键映射
            btn_str = 'left'
            if button == Qt.RightButton:
                btn_str = 'right'
            elif button == Qt.MiddleButton:
                btn_str = 'middle'

            # 6. 发送指令
            if action_type == 'release':
                cmd_data = {'type': 'click', 'x': real_x, 'y': real_y, 'button': btn_str}
                self.send_mouse_command(cmd_data)
            elif action_type == 'double_click':
                cmd_data = {'type': 'double_click', 'x': real_x, 'y': real_y, 'button': btn_str}
                self.send_mouse_command(cmd_data)
            elif action_type == 'press':
                # 如果你想支持拖拽，这里需要处理 press
                pass

        except Exception as e:
            print(f"ERROR: 鼠标处理失败: {e}")
            import traceback
            traceback.print_exc()

    def send_mouse_command(self, data):
        """发送鼠标指令"""
        try:
            msg = Message(msg_type=MSG_TYPE_REQUEST, action=ACTION_MOUSE_CONTROL, data=data)
            send_message(self.client_socket, msg)
        except:
            pass

    def closeEvent(self, event):
        self.is_running = False
        event.accept()
