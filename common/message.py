"""
消息封装与解析
"""
import json
import struct
import uuid
from datetime import datetime


class Message:
    """消息类"""

    def __init__(self, msg_type, action, data=None, request_id=None):
        """
        初始化消息
        :param msg_type: 消息类型（request/response/notification）
        :param action: 操作类型
        :param data: 消息数据
        :param request_id: 请求ID（用于匹配请求和响应）
        """
        self.msg_type = msg_type
        self.action = action
        self.data = data if data else {}
        self.request_id = request_id if request_id else str(uuid.uuid4())
        self.timestamp = datetime.now().timestamp()

    def to_dict(self):
        """转换为字典"""
        return {
            'msg_type': self.msg_type,
            'action': self.action,
            'data': self.data,
            'request_id': self.request_id,
            'timestamp': self.timestamp
        }

    def to_json(self):
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @staticmethod
    def from_json(json_str):
        """从JSON字符串创建消息对象"""
        data = json.loads(json_str)
        msg = Message(
            msg_type=data['msg_type'],
            action=data['action'],
            data=data.get('data', {}),
            request_id=data.get('request_id')
        )
        msg.timestamp = data.get('timestamp')
        return msg

    def __str__(self):
        return f"Message(type={self.msg_type}, action={self.action}, id={self.request_id[:8]}...)"


def send_message(sock, message):
    """
    发送消息（带长度头，解决粘包问题）
    :param sock: socket对象
    :param message: Message对象
    """
    try:
        # 转换为JSON字符串
        json_str = message.to_json()
        # 编码为字节
        data = json_str.encode('utf-8')
        # 获取数据长度
        length = len(data)
        # 先发送4字节的长度头（大端序）
        sock.sendall(struct.pack('>I', length))
        # 再发送实际数据
        sock.sendall(data)
        return True
    except Exception as e:
        print(f"❌ 发送消息失败: {e}")
        return False


def receive_message(sock):
    """
    接收消息（带长度头）
    :param sock: socket对象
    :return: Message对象，失败返回None
    """
    try:
        # 先接收4字节的长度头
        length_data = recv_all(sock, 4)
        if not length_data:
            return None

        # 解析长度
        length = struct.unpack('>I', length_data)[0]

        # 接收指定长度的数据
        data = recv_all(sock, length)
        if not data:
            return None

        # 解码并解析JSON
        json_str = data.decode('utf-8')
        message = Message.from_json(json_str)
        return message
    except Exception as e:
        print(f"❌ 接收消息失败: {e}")
        return None


def recv_all(sock, length):
    """
    接收指定长度的数据
    :param sock: socket对象
    :param length: 要接收的字节数
    :return: 接收到的数据
    """
    data = b''
    while len(data) < length:
        packet = sock.recv(length - len(data))
        if not packet:
            return None
        data += packet
    return data
