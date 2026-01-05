"""
被管理端 - 权限请求对话框
"""
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QTextEdit)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont


class PermissionDialog(QDialog):
    """权限请求对话框"""

    # 定义信号
    permission_granted = pyqtSignal()  # 允许
    permission_denied = pyqtSignal()  # 拒绝

    def __init__(self, manager_ip, manager_port, parent=None):
        """
        初始化对话框
        :param manager_ip: 管理端IP
        :param manager_port: 管理端端口
        :param parent: 父窗口
        """
        super().__init__(parent)
        self.manager_ip = manager_ip
        self.manager_port = manager_port
        self.result = None  # 'allow' 或 'deny'
        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle("⚠️ 远程管理请求")
        self.setModal(True)  # 模态对话框
        self.setFixedSize(450, 280)

        # 主布局
        layout = QVBoxLayout()
        self.setLayout(layout)

        # 标题
        title_label = QLabel("🔔 远程管理请求")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # 分隔线
        line = QLabel("─" * 50)
        line.setAlignment(Qt.AlignCenter)
        layout.addWidget(line)

        # 提示信息
        info_text = QTextEdit()
        info_text.setReadOnly(True)
        info_text.setMaximumHeight(120)
        info_text.setStyleSheet("""
            QTextEdit {
                background-color: #fff3cd;
                border: 2px solid #ffc107;
                border-radius: 5px;
                padding: 10px;
                font-size: 12px;
            }
        """)

        info_content = f"""
<b>来自以下地址的管理端请求对本机进行远程管理：</b>

<b>管理端IP：</b>{self.manager_ip}
<b>管理端口：</b>{self.manager_port}

<b style="color: #d9534f;">⚠️ 允许后，对方将能够：</b>
• 浏览、上传、下载、执行文件
• 查看和管理进程
• 进行屏幕监控和鼠标控制

<b>请确认是否允许此远程管理请求？</b>
        """
        info_text.setHtml(info_content)
        layout.addWidget(info_text)

        # 按钮区域
        button_layout = QHBoxLayout()

        # 拒绝按钮
        deny_btn = QPushButton("❌ 拒绝")
        deny_btn.setFixedSize(120, 40)
        deny_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        deny_btn.clicked.connect(self.on_deny)

        # 允许按钮
        allow_btn = QPushButton("✅ 允许")
        allow_btn.setFixedSize(120, 40)
        allow_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        allow_btn.clicked.connect(self.on_allow)

        button_layout.addStretch()
        button_layout.addWidget(deny_btn)
        button_layout.addSpacing(20)
        button_layout.addWidget(allow_btn)
        button_layout.addStretch()

        layout.addLayout(button_layout)

        # 倒计时提示（可选）
        self.timeout_label = QLabel("⏰ 30秒后自动拒绝")
        self.timeout_label.setAlignment(Qt.AlignCenter)
        self.timeout_label.setStyleSheet("color: #6c757d; font-size: 11px;")
        layout.addWidget(self.timeout_label)

    def on_allow(self):
        """点击允许"""
        self.result = 'allow'
        self.permission_granted.emit()
        self.accept()

    def on_deny(self):
        """点击拒绝"""
        self.result = 'deny'
        self.permission_denied.emit()
        self.reject()


# 测试代码
if __name__ == '__main__':
    import sys
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)
    dialog = PermissionDialog("192.168.1.100", 9999)

    dialog.permission_granted.connect(lambda: print("✅ 用户允许"))
    dialog.permission_denied.connect(lambda: print("❌ 用户拒绝"))

    result = dialog.exec_()
    print(f"对话框结果：{dialog.result}")
