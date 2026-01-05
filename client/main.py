"""
管理端 - 主程序入口（修复版）
"""
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QObject
from client.ui.main_window import MainWindow
from client.network.client_listener import ClientListener


class ClientApp(QObject):
    """管理端应用"""

    def __init__(self):
        super().__init__()
        self.app = QApplication(sys.argv)
        self.window = MainWindow()
        self.listener = None

        # 设置连接
        self.setup_connections()

    def setup_connections(self):
        """设置连接"""
        # 重写窗口的方法
        self.window.start_listening = self.start_listening
        self.window.stop_listening = self.stop_listening

    def start_listening(self, port):
        """启动监听"""
        # 创建监听器，传入self作为parent
        self.listener = ClientListener(port=port, parent=self)

        # 连接监听器的信号
        self.listener.client_connected_signal.connect(self.on_client_connected)
        self.listener.client_disconnected_signal.connect(self.on_client_disconnected)

        success = self.listener.start()

        if success:
            self.window.status_label.setText(f"🟢 监听中 (端口:{port})")
            self.window.status_label.setStyleSheet("font-size: 14px; color: #4CAF50;")
            self.window.start_btn.setEnabled(False)
            self.window.stop_btn.setEnabled(True)
            self.window.port_input.setEnabled(False)
            self.window.add_log(f"✅ 监听已启动，等待客户端连接...")
        else:
            self.window.add_log("❌ 启动监听失败！")

    def stop_listening(self):
        """停止监听"""
        if self.listener:
            self.listener.stop()
            self.listener = None

        self.window.status_label.setText("⚫ 未启动")
        self.window.status_label.setStyleSheet("font-size: 14px; color: #666;")
        self.window.start_btn.setEnabled(True)
        self.window.stop_btn.setEnabled(False)
        self.window.port_input.setEnabled(True)
        self.window.add_log("⏹️ 监听已停止")

    def on_client_connected(self, client_socket, address):
        """客户端连接回调"""
        # print(f"DEBUG: on_client_connected 被调用 - {address}")
        self.window.add_client(client_socket, address)

    def on_client_disconnected(self, address):
        """客户端断开回调"""
        # print(f"DEBUG: on_client_disconnected 被调用 - {address}")
        self.window.remove_client(address)

    def run(self):
        """运行应用"""
        self.window.show()
        return self.app.exec_()


if __name__ == '__main__':
    app = ClientApp()
    sys.exit(app.run())
