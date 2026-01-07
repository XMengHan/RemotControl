"""
通信协议定义
"""

# 消息类型
MSG_TYPE_REQUEST = "request"
MSG_TYPE_RESPONSE = "response"
MSG_TYPE_NOTIFICATION = "notification"

# 操作类型
ACTION_CONNECT = "connect"
ACTION_HEARTBEAT = "heartbeat"
ACTION_DISCONNECT = "disconnect"

# 后续功能的操作类型（先定义，后面用）
ACTION_FILE_LIST = "file_list"
ACTION_FILE_DOWNLOAD = "file_download"
ACTION_FILE_UPLOAD = "file_upload"
ACTION_FILE_EXECUTE = "file_execute"

ACTION_PROCESS_LIST = "process_list"
ACTION_PROCESS_KILL = "process_kill"
ACTION_PROCESS_DETAIL = "process_detail"

ACTION_SCREEN_CAPTURE = "screen_capture"       # 截图请求
ACTION_MOUSE_CONTROL = "mouse_control"         # 鼠标控制

# 默认配置
DEFAULT_PORT = 9999
BUFFER_SIZE = 4096  # 接收缓冲区大小

ACTION_REG_QUERY = "reg_query"                 # 查询键值（获取子键和值）
ACTION_REG_CREATE_KEY = "reg_create_key"       # 创建新键
ACTION_REG_DELETE_KEY = "reg_delete_key"       # 删除键
ACTION_REG_SET_VALUE = "reg_set_value"         # 设置/新建值
ACTION_REG_DELETE_VALUE = "reg_delete_value"   # 删除值

# 在文件末尾添加

# 权限相关
ACTION_PERMISSION_REQUEST = "permission_request"   # 请求权限
ACTION_PERMISSION_RESPONSE = "permission_response" # 权限响应

# 响应状态
STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_DENIED = "denied"
STATUS_ALLOWED = "allowed"
