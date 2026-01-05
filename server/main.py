"""
被管理端 - 主程序入口（更新版）
"""
import sys
from PyQt5.QtWidgets import QApplication
from server.ui.server_window import ServerWindow
from server.network.server_connector import ServerConnector


class ServerApp:
    """被管理端应用"""

    def __init__(self):
        self.app = QApplication(sys.argv)
        self.window = ServerWindow()
        self.connector = ServerConnector()

        # 连接信号和槽
        self.setup_connections()

    def setup_connections(self):
        """设置连接"""
        # 重写窗口的连接方法
        self.window.start_connection = self.start_connection
        self.window.stop_connection = self.stop_connection

        # 保存连接器引用到窗口
        self.window._connector = self.connector

        # 连接信号
        self.connector.permission_request_received.connect(
            self.window.show_permission_dialog
        )
        self.connector.connection_lost.connect(self.on_connection_lost)

    def start_connection(self, manager_ip, manager_port):
        """开始连接"""
        success = self.connector.connect(manager_ip, manager_port)
        if success:
            self.window.update_status(True, manager_ip, manager_port)
            self.window.add_log("✅ 连接成功！等待权限确认...")
        else:
            self.window.update_status(False)
            self.window.add_log("❌ 连接失败！")

    def stop_connection(self):
        """停止连接"""
        self.connector.disconnect()
        self.window.update_status(False)
        self.window.add_log("🔌 已断开连接")

    def on_connection_lost(self):
        """连接丢失处理"""
        self.window.update_status(False)
        self.window.add_log("⚠️  连接已断开")

    def run(self):
        """运行应用"""
        self.window.show()
        return self.app.exec_()


if __name__ == '__main__':
    app = ServerApp()
    sys.exit(app.run())
