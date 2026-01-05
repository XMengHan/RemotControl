"""
管理端 - 文件管理独立窗口
"""
from PyQt5.QtWidgets import QDialog
from client.ui.file_manager_widget import FileManagerWidget


class FileManagerWindow(QDialog):
    """文件管理独立窗口"""

    def __init__(self, client_socket, client_name, parent=None):
        super().__init__(parent)
        self.client_socket = client_socket
        self.client_name = client_name
        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle(f"文件管理 - {self.client_name}")
        self.setGeometry(150, 150, 1000, 700)

        # 使用 QVBoxLayout
        from PyQt5.QtWidgets import QVBoxLayout
        layout = QVBoxLayout()
        self.setLayout(layout)

        # 添加文件管理组件
        self.file_manager = FileManagerWidget(self.client_socket)
        layout.addWidget(self.file_manager)

        # 设置为非模态对话框，允许同时操作主窗口
        self.setModal(False)

