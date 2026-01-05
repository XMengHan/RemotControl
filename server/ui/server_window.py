"""
被管理端 - 主窗口（配置和状态显示）
"""
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QGroupBox, QTextEdit, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont
import socket
from server.ui.permission_dialog import PermissionDialog


class ServerWindow(QMainWindow):
    """被管理端主窗口"""

    def __init__(self):
        super().__init__()
        self.connector = None  # 后面会导入连接器
        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle("徐浩然制作的远程管理系统 - 被管理端")
        self.setGeometry(100, 100, 600, 500)

        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # 1. 连接配置区域
        config_group = self._create_config_group()
        main_layout.addWidget(config_group)

        # 2. 状态显示区域
        status_group = self._create_status_group()
        main_layout.addWidget(status_group)

        # 3. 日志显示区域
        log_group = self._create_log_group()
        main_layout.addWidget(log_group)

        # 设置样式
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QPushButton {
                padding: 5px 15px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)

    def _create_config_group(self):
        """创建连接配置组"""
        group = QGroupBox("连接配置")
        layout = QVBoxLayout()

        # IP输入
        ip_layout = QHBoxLayout()
        ip_label = QLabel("管理端IP：")
        ip_label.setFixedWidth(80)
        self.ip_input = QLineEdit()
        self.ip_input.setPlaceholderText("例如：192.168.1.100")
        self.ip_input.setText("127.0.0.1")  # 默认值
        ip_layout.addWidget(ip_label)
        ip_layout.addWidget(self.ip_input)

        # 端口输入
        port_layout = QHBoxLayout()
        port_label = QLabel("管理端口：")
        port_label.setFixedWidth(80)
        self.port_input = QLineEdit()
        self.port_input.setPlaceholderText("例如：9999")
        self.port_input.setText("9999")  # 默认值
        port_layout.addWidget(port_label)
        port_layout.addWidget(self.port_input)

        # 连接按钮
        button_layout = QHBoxLayout()
        self.connect_btn = QPushButton("🔌 连接到管理端")
        self.connect_btn.clicked.connect(self.on_connect_clicked)
        self.disconnect_btn = QPushButton("🔌 断开连接")
        self.disconnect_btn.clicked.connect(self.on_disconnect_clicked)
        self.disconnect_btn.setEnabled(False)
        button_layout.addWidget(self.connect_btn)
        button_layout.addWidget(self.disconnect_btn)

        layout.addLayout(ip_layout)
        layout.addLayout(port_layout)
        layout.addLayout(button_layout)

        group.setLayout(layout)
        return group

    def _create_status_group(self):
        """创建状态显示组"""
        group = QGroupBox("连接状态")
        layout = QVBoxLayout()

        # 状态标签
        self.status_label = QLabel("⚫ 未连接")
        self.status_label.setStyleSheet("font-size: 14px; color: #666;")
        layout.addWidget(self.status_label)

        # 详细信息
        info_layout = QVBoxLayout()
        self.manager_info_label = QLabel("管理端：--")
        self.local_info_label = QLabel("本地：--")
        info_layout.addWidget(self.manager_info_label)
        info_layout.addWidget(self.local_info_label)

        layout.addLayout(info_layout)
        group.setLayout(layout)
        return group

    def _create_log_group(self):
        """创建日志显示组"""
        group = QGroupBox("运行日志")
        layout = QVBoxLayout()

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(200)
        layout.addWidget(self.log_text)

        group.setLayout(layout)
        return group

    def on_connect_clicked(self):
        """点击连接按钮"""
        manager_ip = self.ip_input.text().strip()
        manager_port = self.port_input.text().strip()

        # 验证输入
        if not manager_ip:
            QMessageBox.warning(self, "输入错误", "请输入管理端IP地址！")
            return

        if not manager_port.isdigit():
            QMessageBox.warning(self, "输入错误", "端口必须是数字！")
            return

        manager_port = int(manager_port)

        # 添加日志
        self.add_log(f"正在连接到 {manager_ip}:{manager_port}...")

        # 执行连接（后面会实现）
        self.start_connection(manager_ip, manager_port)

    def on_disconnect_clicked(self):
        """点击断开按钮"""
        self.add_log("断开连接...")
        self.stop_connection()

    def start_connection(self, manager_ip, manager_port):
        """开始连接（占位，后面实现）"""
        # 暂时模拟连接成功
        self.update_status(True, manager_ip, manager_port)
        self.add_log("✅ 连接成功！")

    def stop_connection(self):
        """停止连接（占位，后面实现）"""
        self.update_status(False)
        self.add_log("🔌 已断开连接")

    def update_status(self, connected, manager_ip=None, manager_port=None):
        """
        更新连接状态
        :param connected: 是否已连接
        :param manager_ip: 管理端IP
        :param manager_port: 管理端端口
        """
        if connected:
            self.status_label.setText("🟢 已连接")
            self.status_label.setStyleSheet("font-size: 14px; color: #4CAF50;")

            # 获取本地IP
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(("8.8.8.8", 80))
                local_ip = s.getsockname()[0]
                s.close()
            except:
                local_ip = "127.0.0.1"

            self.manager_info_label.setText(f"管理端：{manager_ip}:{manager_port}")
            self.local_info_label.setText(f"本地：{local_ip}")

            # 按钮状态
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.ip_input.setEnabled(False)
            self.port_input.setEnabled(False)
        else:
            self.status_label.setText("⚫ 未连接")
            self.status_label.setStyleSheet("font-size: 14px; color: #666;")
            self.manager_info_label.setText("管理端：--")
            self.local_info_label.setText("本地：--")

            # 按钮状态
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(False)
            self.ip_input.setEnabled(True)
            self.port_input.setEnabled(True)

    def add_log(self, message):
        """添加日志"""
        self.log_text.append(message)
        # 滚动到底部
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )

    def show_permission_dialog(self, manager_ip, manager_port):
        """
        显示权限请求对话框
        :param manager_ip: 管理端IP
        :param manager_port: 管理端端口
        """
        self.add_log(f"⚠️  收到来自 {manager_ip}:{manager_port} 的权限请求")

        # 创建并显示对话框
        dialog = PermissionDialog(manager_ip, manager_port, self)

        # 连接信号
        dialog.permission_granted.connect(lambda: self.on_permission_granted())
        dialog.permission_denied.connect(lambda: self.on_permission_denied())

        # 显示对话框
        dialog.exec_()

    def on_permission_granted(self):
        """用户允许权限"""
        self.add_log("✅ 用户已授予远程管理权限")
        # 通知连接器发送允许响应
        if hasattr(self, '_connector'):
            self._connector.send_permission_response(True)

    def on_permission_denied(self):
        """用户拒绝权限"""
        self.add_log("❌ 用户拒绝远程管理权限")
        # 通知连接器发送拒绝响应
        if hasattr(self, '_connector'):
            self._connector.send_permission_response(False)
            # 断开连接
            self.stop_connection()


def main():
    """主函数"""
    app = QApplication(sys.argv)
    window = ServerWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
