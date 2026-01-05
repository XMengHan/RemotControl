"""
被管理端 - 文件处理器
"""
import os
import subprocess
import base64
from pathlib import Path


class FileHandler:
    """文件操作处理器"""

    @staticmethod
    def list_files(path):
        """
        列出指定路径下的文件和文件夹
        :param path: 目录路径
        :return: 文件列表
        """
        try:
            if not path or path == "":
                # 如果路径为空，返回所有驱动器（Windows）
                if os.name == 'nt':  # Windows
                    import string
                    drives = []
                    for letter in string.ascii_uppercase:
                        drive = f"{letter}:\\"
                        if os.path.exists(drive):
                            drives.append({
                                'name': drive,
                                'type': 'drive',
                                'size': 0,
                                'modified': ''
                            })
                    return {'status': 'ok', 'path': '', 'items': drives}
                else:  # Linux/Mac
                    path = '/'

            # 验证路径
            if not os.path.exists(path):
                return {'status': 'error', 'message': '路径不存在'}

            if not os.path.isdir(path):
                return {'status': 'error', 'message': '不是有效的目录'}

            items = []

            # 添加返回上级目录选项
            parent = os.path.dirname(path)
            if parent != path:  # 不是根目录
                items.append({
                    'name': '..',
                    'type': 'parent',
                    'size': 0,
                    'modified': ''
                })

            # 列出目录内容
            for entry in os.listdir(path):
                try:
                    full_path = os.path.join(path, entry)
                    stat_info = os.stat(full_path)

                    item = {
                        'name': entry,
                        'type': 'dir' if os.path.isdir(full_path) else 'file',
                        'size': stat_info.st_size if os.path.isfile(full_path) else 0,
                        'modified': stat_info.st_mtime
                    }
                    items.append(item)
                except (PermissionError, OSError):
                    # 跳过无法访问的文件
                    continue

            return {
                'status': 'ok',
                'path': path,
                'items': items
            }

        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def download_file(file_path):
        """
        读取文件内容用于下载
        :param file_path: 文件路径
        :return: 文件数据
        """
        try:
            if not os.path.exists(file_path):
                return {'status': 'error', 'message': '文件不存在'}

            if not os.path.isfile(file_path):
                return {'status': 'error', 'message': '不是有效的文件'}

            # 读取文件
            with open(file_path, 'rb') as f:
                content = f.read()

            # Base64编码
            encoded_content = base64.b64encode(content).decode('utf-8')

            return {
                'status': 'ok',
                'filename': os.path.basename(file_path),
                'size': len(content),
                'content': encoded_content
            }

        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def upload_file(file_path, content_base64):
        """
        上传文件到指定路径
        :param file_path: 目标文件路径
        :param content_base64: Base64编码的文件内容
        :return: 结果
        """
        try:
            # Base64解码
            content = base64.b64decode(content_base64)

            # 确保目录存在
            directory = os.path.dirname(file_path)
            if directory and not os.path.exists(directory):
                os.makedirs(directory)

            # 写入文件
            with open(file_path, 'wb') as f:
                f.write(content)

            return {
                'status': 'ok',
                'message': '文件上传成功',
                'path': file_path,
                'size': len(content)
            }

        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def execute_file(file_path):
        """
        执行文件
        :param file_path: 文件路径
        :return: 执行结果
        """
        try:
            if not os.path.exists(file_path):
                return {'status': 'error', 'message': '文件不存在'}

            if not os.path.isfile(file_path):
                return {'status': 'error', 'message': '不是有效的文件'}

            # 执行文件（非阻塞）
            if os.name == 'nt':  # Windows
                subprocess.Popen(file_path, shell=True)
            else:  # Linux/Mac
                subprocess.Popen([file_path])

            return {
                'status': 'ok',
                'message': '文件已执行'
            }

        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def delete_file(file_path):
        """
        删除文件
        :param file_path: 文件路径
        :return: 删除结果
        """
        try:
            if not os.path.exists(file_path):
                return {'status': 'error', 'message': '文件不存在'}

            if os.path.isfile(file_path):
                os.remove(file_path)
            elif os.path.isdir(file_path):
                import shutil
                shutil.rmtree(file_path)

            return {
                'status': 'ok',
                'message': '删除成功'
            }

        except Exception as e:
            return {'status': 'error', 'message': str(e)}
