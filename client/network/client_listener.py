"""
管理端 - 监听等待被管理端连接（修复socket冲突版）
"""
import socket
import threading
from PyQt5.QtCore import QObject, pyqtSignal
from common.protocol import *
from common.message import *


class ClientListener(QObject):
    """管理端监听器"""

    # 定义信号
    client_connected_signal = pyqtSignal(object, tuple)  # socket, address
    client_disconnected_signal = pyqtSignal(tuple)  # address

    def __init__(self, port=DEFAULT_PORT, parent=None):
        """
        初始化监听器
        :param port: 监听端口
        :param parent: 父对象
        """
        super().__init__(parent)
        self.port = port
        self.server_socket = None
        self.is_running = False
        self.connected_clients = []

    def start(self):
        """启动监听"""
        try:
            # 创建socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # 设置端口复用
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # 绑定端口
            self.server_socket.bind(('0.0.0.0', self.port))
            # 开始监听
            self.server_socket.listen(5)
            self.is_running = True

            print(f"✅ 管理端已启动，监听端口: {self.port}")
            print(f"📡 等待被管理端连接...")

            # 在新线程中接受连接
            accept_thread = threading.Thread(target=self._accept_connections)
            accept_thread.daemon = True
            accept_thread.start()

            return True
        except Exception as e:
            print(f"❌ 启动监听失败: {e}")
            return False

    def _accept_connections(self):
        """接受连接的线程"""
        while self.is_running:
            try:
                # 接受连接
                client_socket, address = self.server_socket.accept()
                print(f"🔗 收到连接请求: {address[0]}:{address[1]}")

                # 发射信号（这会在主线程中处理）
                self.client_connected_signal.emit(client_socket, address)

                # 为每个连接创建处理线程
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()

            except Exception as e:
                if self.is_running:
                    print(f"❌ 接受连接时出错: {e}")

    def _handle_client(self, client_socket, address):
        """
        处理单个客户端连接 - 只处理握手，之后释放socket给业务层使用
        :param client_socket: 客户端socket
        :param address: 客户端地址
        """
        client_info = {
            'socket': client_socket,
            'address': address,
            'authorized': False
        }
        self.connected_clients.append(client_info)

        print(f"✨ 开始处理来自 {address[0]}:{address[1]} 的连接")

        try:
            # 只处理握手阶段的消息
            handshake_complete = False
            message_count = 0
            max_handshake_messages = 10  # 最多处理10条握手消息

            while self.is_running and not handshake_complete and message_count < max_handshake_messages:
                # 接收消息
                message = receive_message(client_socket)
                message_count += 1

                if message is None:
                    print(f"⚠️  客户端 {address[0]}:{address[1]} 已断开")
                    break

                print(f"📨 [握手阶段] 收到消息: action={message.action}, type={message.msg_type}")

                # 处理握手消息
                if message.action == ACTION_CONNECT:
                    # 连接请求
                    print(f"🤝 处理连接请求")
                    response = Message(
                        msg_type=MSG_TYPE_RESPONSE,
                        action=ACTION_CONNECT,
                        data={'status': STATUS_OK, 'message': '连接成功'},
                        request_id=message.request_id
                    )
                    send_message(client_socket, response)

                    # 发送权限请求
                    print(f"📤 发送权限请求...")
                    permission_req = Message(
                        msg_type=MSG_TYPE_REQUEST,
                        action=ACTION_PERMISSION_REQUEST,
                        data={'request': '请求远程管理权限'}
                    )
                    send_message(client_socket, permission_req)

                elif message.action == ACTION_PERMISSION_RESPONSE:
                    # 权限响应
                    status = message.data.get('status')
                    if status == STATUS_ALLOWED:
                        print(f"✅ 客户端已授权")
                        client_info['authorized'] = True
                    else:
                        print(f"❌ 客户端拒绝授权")
                        client_info['authorized'] = False

                    # 握手完成，退出循环
                    handshake_complete = True
                    print(f"🎉 握手完成！")
                    print(f"💡 Socket 现在交给 FileManagerWidget 独占使用")
                    print(f"💤 ClientListener 不再监听此 socket，避免消息冲突")
                    break

                elif message.action == ACTION_HEARTBEAT:
                    # 心跳包
                    print(f"💓 收到心跳包")
                    response = Message(
                        msg_type=MSG_TYPE_RESPONSE,
                        action=ACTION_HEARTBEAT,
                        data={'status': STATUS_OK},
                        request_id=message.request_id
                    )
                    send_message(client_socket, response)

                else:
                    # 其他消息（如文件操作）
                    # 这些消息应该由FileManagerWidget处理，不应该到这里
                    print(f"⚠️  收到业务消息: {message.action}，但握手尚未完成")

            # 握手完成后，不再循环接收消息
            # socket 的所有权交给 FileManagerWidget
            if handshake_complete:
                print(f"✅ {address[0]}:{address[1]} 的握手线程正常退出")
            else:
                print(f"⚠️  {address[0]}:{address[1]} 握手未完成或超时")

        except Exception as e:


            print(f"❌ 处理客户端时出错: {e}")
            import traceback
            traceback.print_exc()

            # 出错时清理连接
            if client_info in self.connected_clients:
                self.connected_clients.remove(client_info)
            try:
                client_socket.close()
            except:
                pass
            self.client_disconnected_signal.emit(address)

    def stop(self):
        """停止监听"""
        self.is_running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        print("⏹️  管理端已停止")
