"""
管理端 - 文件管理界面（增强版 - 带返回上一级按钮）
"""
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QFileDialog, QMessageBox)
from PyQt5.QtCore import Qt, QTimer
import os
from datetime import datetime
from common.protocol import *
from common.message import *
import base64


class FileManagerWidget(QWidget):
    """文件管理界面"""

    def __init__(self, client_socket, parent=None):
        super().__init__(parent)
        self.client_socket = client_socket
        self.current_path = ""
        print("DEBUG: FileManagerWidget __init__ 开始")
        self.init_ui()
        print("DEBUG: FileManagerWidget UI 创建完成")

        # 使用QTimer延迟加载，避免阻塞主线程
        QTimer.singleShot(100, self.initial_load)
        print("DEBUG: FileManagerWidget __init__ 完成")

    def initial_load(self):
        """初始加载"""
        print("DEBUG: initial_load 开始执行")
        try:
            self.load_directory("")
            print("DEBUG: initial_load 完成")
        except Exception as e:
            print(f"ERROR: initial_load 失败: {e}")
            import traceback
            traceback.print_exc()

    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # 路径导航栏
        nav_layout = QHBoxLayout()

        # 返回上一级按钮 ⭐ 新增
        self.back_btn = QPushButton("⬆️ 返回上级")
        self.back_btn.clicked.connect(self.go_back)
        self.back_btn.setFixedWidth(120)
        self.back_btn.setEnabled(False)  # 初始禁用
        nav_layout.addWidget(self.back_btn)

        nav_layout.addWidget(QLabel("当前路径："))

        self.path_input = QLineEdit()
        self.path_input.setReadOnly(True)
        nav_layout.addWidget(self.path_input)

        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self.refresh_file_list)
        nav_layout.addWidget(refresh_btn)

        layout.addLayout(nav_layout)

        # 文件列表表格
        self.file_table = QTableWidget()
        self.file_table.setColumnCount(4)
        self.file_table.setHorizontalHeaderLabels(['名称', '类型', '大小', '修改时间'])
        self.file_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.file_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.file_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.file_table.itemDoubleClicked.connect(self.on_item_double_clicked)
        layout.addWidget(self.file_table)

        # 操作按钮
        button_layout = QHBoxLayout()

        download_btn = QPushButton("📥 下载文件")
        download_btn.clicked.connect(self.download_file)
        button_layout.addWidget(download_btn)

        upload_btn = QPushButton("📤 上传文件")
        upload_btn.clicked.connect(self.upload_file)
        button_layout.addWidget(upload_btn)

        execute_btn = QPushButton("▶️ 执行文件")
        execute_btn.clicked.connect(self.execute_file)
        button_layout.addWidget(execute_btn)

        button_layout.addStretch()
        layout.addLayout(button_layout)

    def go_back(self):
        """返回上一级目录 ⭐ 新增方法"""
        if not self.current_path:
            # 已经在根目录
            QMessageBox.information(self, "提示", "已经在根目录了")
            return

        # Windows: C:\ 返回到驱动器列表
        if os.name == 'nt' and len(self.current_path) == 3 and self.current_path.endswith(':\\'):
            parent_path = ""
        else:
            parent_path = os.path.dirname(self.current_path)

        print(f"DEBUG: 返回上一级 - 当前: '{self.current_path}' -> 上级: '{parent_path}'")
        self.load_directory(parent_path)

    def update_back_button(self):
        """更新返回按钮状态 ⭐ 新增方法"""
        # 在根目录（空路径）时禁用返回按钮
        if not self.current_path:
            self.back_btn.setEnabled(False)
            self.back_btn.setToolTip("已经在根目录")
        else:
            self.back_btn.setEnabled(True)
            parent = os.path.dirname(self.current_path)
            if parent:
                self.back_btn.setToolTip(f"返回到: {parent}")
            else:
                self.back_btn.setToolTip("返回到根目录")

    def load_directory(self, path):
        """
        加载目录内容
        :param path: 目录路径
        """
        print(f"DEBUG: load_directory 开始，路径='{path}'")
        try:
            # 发送文件列表请求
            request = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_FILE_LIST,
                data={'path': path}
            )
            print(f"DEBUG: 准备发送请求...")
            send_message(self.client_socket, request)
            print(f"DEBUG: 请求已发送，等待响应...")

            # 接收响应
            response = receive_message(self.client_socket)
            print(f"DEBUG: 收到响应: {response}")

            if response and response.data.get('status') == 'ok':
                self.current_path = response.data.get('path', path)
                self.path_input.setText(self.current_path if self.current_path else "根目录")

                # ⭐ 更新返回按钮状态
                self.update_back_button()

                # 清空表格
                self.file_table.setRowCount(0)

                # 填充表格
                items = response.data.get('items', [])
                print(f"DEBUG: 收到 {len(items)} 个项目")

                for item in items:
                    row = self.file_table.rowCount()
                    self.file_table.insertRow(row)

                    # 名称
                    self.file_table.setItem(row, 0, QTableWidgetItem(item['name']))

                    # 类型
                    type_text = {
                        'drive': '💾 驱动器',
                        'parent': '⬆️ 上级目录',
                        'dir': '📁 文件夹',
                        'file': '📄 文件'
                    }.get(item['type'], '❓ 未知')
                    self.file_table.setItem(row, 1, QTableWidgetItem(type_text))

                    # 大小
                    size = item['size']
                    size_text = self.format_size(size) if item['type'] == 'file' else ''
                    self.file_table.setItem(row, 2, QTableWidgetItem(size_text))

                    # 修改时间
                    if item['modified']:
                        time_text = datetime.fromtimestamp(item['modified']).strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        time_text = ''
                    self.file_table.setItem(row, 3, QTableWidgetItem(time_text))

                print(f"DEBUG: 文件列表加载完成")
            else:
                error_msg = response.data.get('message', '加载失败') if response else '无响应'
                print(f"ERROR: 加载失败 - {error_msg}")
                QMessageBox.warning(self, "错误", error_msg)

        except Exception as e:
            print(f"ERROR: load_directory 异常: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "错误", f"加载目录失败：{str(e)}")

    def on_item_double_clicked(self, item):
        """双击项目"""
        row = item.row()
        name = self.file_table.item(row, 0).text()
        type_text = self.file_table.item(row, 1).text()

        # 移除表情符号，只保留文本
        type_name = type_text.split()[-1] if ' ' in type_text else type_text

        if type_name in ['驱动器', '上级目录', '文件夹']:
            # 进入目录
            if name == '..':
                self.go_back()  # ⭐ 使用新的返回方法
            elif type_name == '驱动器':
                new_path = name
                self.load_directory(new_path)
            else:
                new_path = os.path.join(self.current_path, name) if self.current_path else name
                self.load_directory(new_path)

    def refresh_file_list(self):
        """刷新文件列表"""
        self.load_directory(self.current_path)

    def download_file(self):
        """下载文件"""
        selected_rows = self.file_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请选择要下载的文件")
            return

        row = selected_rows[0].row()
        filename = self.file_table.item(row, 0).text()
        type_text = self.file_table.item(row, 1).text()

        if '文件' not in type_text:
            QMessageBox.warning(self, "提示", "只能下载文件")
            return

        # 选择保存位置
        save_path, _ = QFileDialog.getSaveFileName(self, "保存文件", filename)
        if not save_path:
            return

        try:
            # 发送下载请求
            file_path = os.path.join(self.current_path, filename) if self.current_path else filename
            request = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_FILE_DOWNLOAD,
                data={'path': file_path}
            )
            send_message(self.client_socket, request)

            # 接收响应
            response = receive_message(self.client_socket)

            if response and response.data.get('status') == 'ok':
                # 解码并保存文件
                content = base64.b64decode(response.data['content'])
                with open(save_path, 'wb') as f:
                    f.write(content)

                QMessageBox.information(self, "成功", f"文件已下载到：{save_path}")
            else:
                QMessageBox.warning(self, "错误", response.data.get('message', '下载失败'))

        except Exception as e:
            QMessageBox.critical(self, "错误", f"下载失败：{str(e)}")

    def upload_file(self):
        """上传文件"""
        # 选择要上传的文件
        file_path, _ = QFileDialog.getOpenFileName(self, "选择文件")
        if not file_path:
            return

        try:
            # 读取文件
            with open(file_path, 'rb') as f:
                content = f.read()

            # Base64编码
            content_base64 = base64.b64encode(content).decode('utf-8')

            # 目标路径
            filename = os.path.basename(file_path)
            target_path = os.path.join(self.current_path, filename) if self.current_path else filename

            # 发送上传请求
            request = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_FILE_UPLOAD,
                data={
                    'path': target_path,
                    'content': content_base64
                }
            )
            send_message(self.client_socket, request)

            # 接收响应
            response = receive_message(self.client_socket)

            if response and response.data.get('status') == 'ok':
                QMessageBox.information(self, "成功", "文件上传成功")
                self.refresh_file_list()
            else:
                QMessageBox.warning(self, "错误", response.data.get('message', '上传失败'))

        except Exception as e:
            QMessageBox.critical(self, "错误", f"上传失败：{str(e)}")

    def execute_file(self):
        """执行文件"""
        selected_rows = self.file_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请选择要执行的文件")
            return

        row = selected_rows[0].row()
        filename = self.file_table.item(row, 0).text()
        type_text = self.file_table.item(row, 1).text()

        if '文件' not in type_text:
            QMessageBox.warning(self, "提示", "只能执行文件")
            return

        # 确认执行
        reply = QMessageBox.question(
            self, '确认',
            f'确定要执行文件 "{filename}" 吗？',
            QMessageBox.Yes | QMessageBox.No
        )

        if reply != QMessageBox.Yes:
            return

        try:
            # 发送执行请求
            file_path = os.path.join(self.current_path, filename) if self.current_path else filename
            request = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_FILE_EXECUTE,
                data={'path': file_path}
            )
            send_message(self.client_socket, request)

            # 接收响应
            response = receive_message(self.client_socket)

            if response and response.data.get('status') == 'ok':
                QMessageBox.information(self, "成功", "文件已执行")
            else:
                QMessageBox.warning(self, "错误", response.data.get('message', '执行失败'))

        except Exception as e:
            QMessageBox.critical(self, "错误", f"执行失败：{str(e)}")

    @staticmethod
    def format_size(size):
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"
