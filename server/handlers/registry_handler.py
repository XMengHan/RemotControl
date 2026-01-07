"""
注册表操作处理器
"""
import winreg
import os


class RegistryHandler:
    """注册表操作处理器"""

    # 根键映射
    ROOT_KEYS = {
        'HKEY_CLASSES_ROOT': winreg.HKEY_CLASSES_ROOT,
        'HKEY_CURRENT_USER': winreg.HKEY_CURRENT_USER,
        'HKEY_LOCAL_MACHINE': winreg.HKEY_LOCAL_MACHINE,
        'HKEY_USERS': winreg.HKEY_USERS,
        'HKEY_CURRENT_CONFIG': winreg.HKEY_CURRENT_CONFIG
    }

    @staticmethod
    def parse_path(path):
        """解析路径，返回 (root_key_handle, sub_key_string)"""
        parts = path.split('\\', 1)
        root_name = parts[0]
        sub_key = parts[1] if len(parts) > 1 else ""

        if root_name not in RegistryHandler.ROOT_KEYS:
            raise Exception("无效的根键")

        return RegistryHandler.ROOT_KEYS[root_name], sub_key

    @staticmethod
    def query_key(path):
        """获取指定路径下的子键和值"""
        try:
            # 根节点特殊处理
            if not path:
                return {
                    'status': 'ok',
                    'subkeys': list(RegistryHandler.ROOT_KEYS.keys()),
                    'values': []
                }

            root_key, sub_key = RegistryHandler.parse_path(path)

            key_handle = winreg.OpenKey(root_key, sub_key, 0, winreg.KEY_READ)

            subkeys = []
            values = []

            # 枚举子键
            try:
                i = 0
                while True:
                    subkeys.append(winreg.EnumKey(key_handle, i))
                    i += 1
            except OSError:
                pass

            # 枚举值
            try:
                i = 0
                while True:
                    name, data, type_id = winreg.EnumValue(key_handle, i)
                    # 处理一些特殊类型的数据显示
                    if isinstance(data, bytes):
                        data = str(data)
                    values.append({'name': name, 'type': type_id, 'data': str(data)})
                    i += 1
            except OSError:
                pass

            winreg.CloseKey(key_handle)

            return {'status': 'ok', 'subkeys': subkeys, 'values': values}

        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def delete_key(path):
        """删除键"""
        try:
            root_key, sub_key = RegistryHandler.parse_path(path)
            # 注意：Windows API 不允许直接删除带子键的键，需要递归删除
            # 这里为了安全，我们暂时只允许删除空键，或者调用系统命令
            # 简单实现：尝试直接删除
            parent_path, key_name = os.path.split(sub_key)

            key_handle = winreg.OpenKey(root_key, parent_path, 0, winreg.KEY_WRITE)
            winreg.DeleteKey(key_handle, key_name)
            winreg.CloseKey(key_handle)

            return {'status': 'ok', 'message': '删除成功'}
        except Exception as e:
            return {'status': 'error', 'message': f"删除失败: {str(e)}"}

    @staticmethod
    def delete_value(path, value_name):
        """删除值"""
        try:
            root_key, sub_key = RegistryHandler.parse_path(path)
            key_handle = winreg.OpenKey(root_key, sub_key, 0, winreg.KEY_WRITE)
            winreg.DeleteValue(key_handle, value_name)
            winreg.CloseKey(key_handle)
            return {'status': 'ok', 'message': '删除成功'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def set_value(path, name, value_type, data):
        """设置或创建值"""
        try:
            root_key, sub_key = RegistryHandler.parse_path(path)
            key_handle = winreg.OpenKey(root_key, sub_key, 0, winreg.KEY_WRITE)

            # 类型转换
            reg_type = winreg.REG_SZ
            if value_type == 'REG_DWORD':
                reg_type = winreg.REG_DWORD
                data = int(data)
            elif value_type == 'REG_SZ':
                reg_type = winreg.REG_SZ
                data = str(data)

            winreg.SetValueEx(key_handle, name, 0, reg_type, data)
            winreg.CloseKey(key_handle)
            return {'status': 'ok', 'message': '设置成功'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def create_key(path):
        """创建新键"""
        try:
            root_key, sub_key = RegistryHandler.parse_path(path)
            winreg.CreateKey(root_key, sub_key)
            return {'status': 'ok', 'message': '创建成功'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
