"""
被管理端 - 主动连接到管理端（完整版）
"""
import socket
import threading
import time
from PyQt5.QtCore import QObject, pyqtSignal
from common.protocol import *
from common.message import *
from server.handlers.file_handler import FileHandler  # ⭐ 重要：导入文件处理器
from server.handlers.process_handler import ProcessHandler  # ⭐ 新增
from server.handlers.screen_handler import ScreenHandler  # ⭐ 新增
from server.handlers.registry_handler import RegistryHandler  # ⭐ 新增




class ServerConnector(QObject):
    """被管理端连接器（支持权限请求和文件操作）"""

    # 定义信号
    permission_request_received = pyqtSignal(str, int)  # 收到权限请求 (IP, Port)
    connection_established = pyqtSignal()  # 连接建立成功
    connection_lost = pyqtSignal()  # 连接断开

    def __init__(self):
        """初始化连接器"""
        super().__init__()
        self.socket = None
        self.is_connected = False
        self.manager_ip = None
        self.manager_port = None
        self.permission_granted = False  # 是否已授权

    def connect(self, manager_ip, manager_port):
        """
        连接到管理端
        :param manager_ip: 管理端IP
        :param manager_port: 管理端端口
        :return: 是否连接成功
        """
        try:
            self.manager_ip = manager_ip
            self.manager_port = manager_port

            print(f"🔌 正在连接到管理端 {manager_ip}:{manager_port}...")

            # 创建socket并连接
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((manager_ip, manager_port))

            self.is_connected = True
            print(f"✅ 已连接到管理端")

            # 发送连接请求
            connect_msg = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_CONNECT,
                data={
                    'client_type': 'managed',
                    'version': '1.0'
                }
            )
            send_message(self.socket, connect_msg)

            # 等待响应
            response = receive_message(self.socket)
            if response and response.data.get('status') == STATUS_OK:
                print(f"✨ 连接确认成功")

                # 启动消息接收线程
                receive_thread = threading.Thread(target=self._receive_messages)
                receive_thread.daemon = True
                receive_thread.start()

                self.connection_established.emit()
                return True
            else:
                print(f"❌ 连接确认失败")
                self.disconnect()
                return False

        except Exception as e:
            print(f"❌ 连接失败: {e}")
            self.is_connected = False
            return False

    def _receive_messages(self):
        """接收消息的线程"""
        print(f"📡 开始监听管理端消息...")

        while self.is_connected:
            try:
                print(f"DEBUG: 等待接收消息...")
                message = receive_message(self.socket)

                if message is None:
                    print(f"⚠️  与管理端的连接已断开")
                    self.is_connected = False
                    self.connection_lost.emit()
                    break

                print(f"📨 收到管理端消息: {message}")
                print(f"DEBUG: 消息类型={message.msg_type}, 操作={message.action}")

                # 处理消息
                self._process_message(message)

            except Exception as e:
                print(f"❌ 接收消息时出错: {e}")
                import traceback
                traceback.print_exc()
                self.is_connected = False
                self.connection_lost.emit()
                break

    def _process_message(self, message):
        """
        处理接收到的消息 ⭐ 完整版本
        :param message: 消息对象
        """
        print(f"DEBUG: _process_message 开始处理 - action: {message.action}")

        if message.msg_type == MSG_TYPE_REQUEST:

            # 权限请求（特殊处理，不需要授权检查）
            if message.action == ACTION_PERMISSION_REQUEST:
                print(f"🔔 收到权限请求")
                self.permission_request_received.emit(self.manager_ip, self.manager_port)
                return  # 权限请求不需要立即响应，等待用户确认

            # ⭐ 其他操作需要先检查是否已授权
            if not self.permission_granted:
                print(f"⚠️  未授权，拒绝操作: {message.action}")
                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=message.action,
                    data={'status': STATUS_ERROR, 'message': '未授权'},
                    request_id=message.request_id
                )
                send_message(self.socket, response)
                return

            # ⭐⭐⭐ 处理文件操作请求 - 这是关键部分！
            if message.action == ACTION_FILE_LIST:
                print(f"📂 处理文件列表请求")
                path = message.data.get('path', '')
                print(f"   请求路径: '{path}'")

                result = FileHandler.list_files(path)
                print(f"   处理结果: {result.get('status')}")

                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=ACTION_FILE_LIST,
                    data=result,
                    request_id=message.request_id
                )
                success = send_message(self.socket, response)
                print(f"   响应发送: {'成功✅' if success else '失败❌'}")

            elif message.action == ACTION_FILE_DOWNLOAD:
                print(f"📥 处理文件下载请求")
                file_path = message.data.get('path')
                print(f"   文件路径: {file_path}")

                result = FileHandler.download_file(file_path)
                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=ACTION_FILE_DOWNLOAD,
                    data=result,
                    request_id=message.request_id
                )
                success = send_message(self.socket, response)
                print(f"   响应发送: {'成功✅' if success else '失败❌'}")

            elif message.action == ACTION_FILE_UPLOAD:
                print(f"📤 处理文件上传请求")
                file_path = message.data.get('path')
                content = message.data.get('content')
                print(f"   目标路径: {file_path}")

                result = FileHandler.upload_file(file_path, content)
                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=ACTION_FILE_UPLOAD,
                    data=result,
                    request_id=message.request_id
                )
                success = send_message(self.socket, response)
                print(f"   响应发送: {'成功✅' if success else '失败❌'}")

            elif message.action == ACTION_FILE_EXECUTE:
                print(f"▶️  处理文件执行请求")
                file_path = message.data.get('path')
                print(f"   文件路径: {file_path}")

                result = FileHandler.execute_file(file_path)
                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=ACTION_FILE_EXECUTE,
                    data=result,
                    request_id=message.request_id
                )
                success = send_message(self.socket, response)
                print(f"   响应发送: {'成功✅' if success else '失败❌'}")

            # ⭐⭐⭐ 处理进程操作请求
            elif message.action == ACTION_PROCESS_LIST:
                print(f"📋 处理进程列表请求")

                result = ProcessHandler.list_processes()
                print(f"   进程数量: {result.get('count', 0)}")

                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=ACTION_PROCESS_LIST,
                    data=result,
                    request_id=message.request_id
                )
                success = send_message(self.socket, response)
                print(f"   响应发送: {'成功✅' if success else '失败❌'}")

            elif message.action == ACTION_PROCESS_KILL:
                print(f"🔪 处理结束进程请求")
                pid = message.data.get('pid')
                print(f"   目标PID: {pid}")

                result = ProcessHandler.kill_process(pid)
                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=ACTION_PROCESS_KILL,
                    data=result,
                    request_id=message.request_id
                )
                success = send_message(self.socket, response)
                print(f"   响应发送: {'成功✅' if success else '失败❌'}")

            elif message.action == ACTION_PROCESS_DETAIL:
                print(f"🔍 处理进程详情请求")
                pid = message.data.get('pid')
                print(f"   目标PID: {pid}")

                result = ProcessHandler.get_process_detail(pid)
                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=ACTION_PROCESS_DETAIL,
                    data=result,
                    request_id=message.request_id
                )
                success = send_message(self.socket, response)
                print(f"   响应发送: {'成功✅' if success else '失败❌'}")

            # ⭐⭐⭐ 处理屏幕监控请求
            elif message.action == ACTION_SCREEN_CAPTURE:
                # 这是一个高频操作，我们减少日志输出，只打印DEBUG
                # print(f"📸 处理截图请求")

                # 获取参数
                quality = message.data.get('quality', 50)
                resize = message.data.get('resize', 0.5)

                result = ScreenHandler.capture_screen(quality, resize)

                response = Message(
                    msg_type=MSG_TYPE_RESPONSE,
                    action=ACTION_SCREEN_CAPTURE,
                    data=result,
                    request_id=message.request_id
                )
                send_message(self.socket, response)

            elif message.action == ACTION_MOUSE_CONTROL:
                # print(f"🖱️ 处理鼠标控制")

                event_type = message.data.get('type')
                x = message.data.get('x')
                y = message.data.get('y')
                button = message.data.get('button')

                ScreenHandler.handle_mouse_event(event_type, x, y, button)
                # 鼠标控制通常不需要回复，或者是单向通知，为了性能可以不发回执
                # 这里为了严谨还是发一个简单的ok

                # response = Message(
                #     msg_type=MSG_TYPE_RESPONSE,
                #     action=ACTION_MOUSE_CONTROL,
                #     data={'status': 'ok'},
                #     request_id=message.request_id
                # )
                # send_message(self.socket, response)

            # ⭐⭐⭐ 处理注册表管理请求
            elif message.action == ACTION_REG_QUERY:
                path = message.data.get('path', '')
                result = RegistryHandler.query_key(path)
                response = Message(MSG_TYPE_RESPONSE, ACTION_REG_QUERY, result, message.request_id)
                send_message(self.socket, response)

            elif message.action == ACTION_REG_DELETE_KEY:
                path = message.data.get('path')
                result = RegistryHandler.delete_key(path)
                response = Message(MSG_TYPE_RESPONSE, ACTION_REG_DELETE_KEY, result, message.request_id)
                send_message(self.socket, response)

            elif message.action == ACTION_REG_DELETE_VALUE:
                path = message.data.get('path')
                name = message.data.get('name')
                result = RegistryHandler.delete_value(path, name)
                response = Message(MSG_TYPE_RESPONSE, ACTION_REG_DELETE_VALUE, result, message.request_id)
                send_message(self.socket, response)

            elif message.action == ACTION_REG_CREATE_KEY:
                path = message.data.get('path')
                result = RegistryHandler.create_key(path)
                response = Message(MSG_TYPE_RESPONSE, ACTION_REG_CREATE_KEY, result, message.request_id)
                send_message(self.socket, response)

            elif message.action == ACTION_REG_SET_VALUE:
                path = message.data.get('path')
                name = message.data.get('name')
                vtype = message.data.get('type')
                data = message.data.get('data')
                result = RegistryHandler.set_value(path, name, vtype, data)
                response = Message(MSG_TYPE_RESPONSE, ACTION_REG_SET_VALUE, result, message.request_id)
                send_message(self.socket, response)


            else:
                print(f"⚠️  未知的操作类型: {message.action}")

    def send_permission_response(self, allowed):
        """
        发送权限响应
        :param allowed: 是否允许
        """
        if not self.is_connected:
            return False

        self.permission_granted = allowed

        response = Message(
            msg_type=MSG_TYPE_RESPONSE,
            action=ACTION_PERMISSION_RESPONSE,
            data={
                'status': STATUS_ALLOWED if allowed else STATUS_DENIED,
                'message': '用户已授权' if allowed else '用户拒绝授权'
            }
        )

        success = send_message(self.socket, response)
        if success:
            print(f"✅ 已发送权限响应: {'允许' if allowed else '拒绝'}")
        return success

    def send_heartbeat(self):
        """发送心跳包"""
        if self.is_connected:
            heartbeat_msg = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_HEARTBEAT
            )
            return send_message(self.socket, heartbeat_msg)
        return False

    def disconnect(self):
        """断开连接"""
        self.is_connected = False
        self.permission_granted = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        print(f"🔌 已断开连接")
