"""
进程管理窗口
"""
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QMessageBox, QLabel, QDialog,
                             QFormLayout, QTextEdit)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from common.protocol import *
from common.message import Message, send_message, receive_message


class ProcessManagerWindow(QMainWindow):
    """进程管理窗口"""

    def __init__(self, client_socket, client_name, parent=None):
        super().__init__(parent)
        self.client_socket = client_socket
        self.client_name = client_name
        self.processes = []  # 保存进程列表数据

        self.init_ui()

        # 延迟加载进程列表
        QTimer.singleShot(100, self.load_process_list)

    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle(f"进程管理 - {self.client_name}")
        self.setGeometry(150, 150, 900, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        # 顶部信息栏
        info_layout = QHBoxLayout()
        self.info_label = QLabel("正在加载进程列表...")
        self.info_label.setStyleSheet("font-size: 14px; color: #666;")
        info_layout.addWidget(self.info_label)
        info_layout.addStretch()

        # 自动刷新选项（可选）
        self.auto_refresh_btn = QPushButton("🔄 自动刷新: 关")
        self.auto_refresh_btn.setCheckable(True)
        self.auto_refresh_btn.clicked.connect(self.toggle_auto_refresh)
        info_layout.addWidget(self.auto_refresh_btn)

        layout.addLayout(info_layout)

        # 进程列表表格
        self.process_table = QTableWidget()
        self.process_table.setColumnCount(6)
        self.process_table.setHorizontalHeaderLabels([
            'PID', '进程名称', 'CPU %', '内存 %', '状态', '用户'
        ])

        # 设置列宽
        header = self.process_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        header.setSectionResizeMode(3, QHeaderView.Fixed)
        header.setSectionResizeMode(4, QHeaderView.Fixed)
        header.setSectionResizeMode(5, QHeaderView.Fixed)

        self.process_table.setColumnWidth(0, 80)  # PID
        self.process_table.setColumnWidth(2, 80)  # CPU
        self.process_table.setColumnWidth(3, 80)  # 内存
        self.process_table.setColumnWidth(4, 80)  # 状态
        self.process_table.setColumnWidth(5, 120)  # 用户

        self.process_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.process_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.process_table.setSortingEnabled(True)

        layout.addWidget(self.process_table)

        # 操作按钮
        button_layout = QHBoxLayout()

        refresh_btn = QPushButton("🔄 刷新列表")
        refresh_btn.clicked.connect(self.load_process_list)
        button_layout.addWidget(refresh_btn)

        detail_btn = QPushButton("🔍 查看详情")
        detail_btn.clicked.connect(self.show_process_detail)
        button_layout.addWidget(detail_btn)

        kill_btn = QPushButton("❌ 结束进程")
        kill_btn.setStyleSheet("background-color: #ffcccc;")
        kill_btn.clicked.connect(self.kill_selected_process)
        button_layout.addWidget(kill_btn)

        button_layout.addStretch()
        layout.addLayout(button_layout)

        # 自动刷新定时器
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.load_process_list)

    def toggle_auto_refresh(self):
        """切换自动刷新"""
        if self.auto_refresh_btn.isChecked():
            self.auto_refresh_btn.setText("🔄 自动刷新: 开 (3秒)")
            self.refresh_timer.start(3000)  # 每3秒刷新
        else:
            self.auto_refresh_btn.setText("🔄 自动刷新: 关")
            self.refresh_timer.stop()

    def load_process_list(self):
        """加载进程列表"""
        try:
            self.info_label.setText("正在加载...")

            # 发送请求
            request = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_PROCESS_LIST,
                data={}
            )

            if not send_message(self.client_socket, request):
                self.info_label.setText("❌ 发送请求失败")
                return

            # 接收响应
            response = receive_message(self.client_socket)

            if response is None:
                self.info_label.setText("❌ 接收响应失败")
                return

            if response.data.get('status') == 'ok':
                self.processes = response.data.get('processes', [])
                self.update_table()
                self.info_label.setText(f"共 {len(self.processes)} 个进程")
            else:
                error_msg = response.data.get('message', '未知错误')
                self.info_label.setText(f"❌ {error_msg}")

        except Exception as e:
            print(f"ERROR: 加载进程列表失败: {e}")
            import traceback
            traceback.print_exc()
            self.info_label.setText(f"❌ 加载失败: {e}")

    def update_table(self):
        """更新表格显示"""
        self.process_table.setSortingEnabled(False)  # 暂时禁用排序
        self.process_table.setRowCount(len(self.processes))

        for row, proc in enumerate(self.processes):
            can_operate = proc.get('can_operate', True)

            # PID
            pid_text = str(proc['pid'])
            if not can_operate:
                pid_text = f"🔒 {pid_text}"
            pid_item = QTableWidgetItem(pid_text)
            pid_item.setData(Qt.UserRole, proc['pid'])
            if not can_operate:
                pid_item.setForeground(Qt.gray)
            self.process_table.setItem(row, 0, pid_item)

            # 进程名称
            name_item = QTableWidgetItem(proc['name'])
            if not can_operate:
                name_item.setForeground(Qt.gray)
            self.process_table.setItem(row, 1, name_item)

            # CPU %
            cpu_item = QTableWidgetItem(f"{proc['cpu_percent']:.1f}")
            cpu_item.setData(Qt.UserRole, proc['cpu_percent'])
            if not can_operate:
                cpu_item.setForeground(Qt.gray)
            self.process_table.setItem(row, 2, cpu_item)

            # 内存 %
            mem_item = QTableWidgetItem(f"{proc['memory_percent']:.1f}")
            mem_item.setData(Qt.UserRole, proc['memory_percent'])
            if not can_operate:
                mem_item.setForeground(Qt.gray)
            self.process_table.setItem(row, 3, mem_item)

            # 状态
            status_item = QTableWidgetItem(proc['status'])
            if not can_operate:
                status_item.setForeground(Qt.gray)
            self.process_table.setItem(row, 4, status_item)

            # 用户
            user_item = QTableWidgetItem(proc['username'])
            if not can_operate:
                user_item.setForeground(Qt.gray)
            self.process_table.setItem(row, 5, user_item)

        self.process_table.setSortingEnabled(True)  # 重新启用排序

    def get_selected_pid(self):
        """获取选中的进程PID"""
        selected_rows = self.process_table.selectionModel().selectedRows()
        if not selected_rows:
            return None

        row = selected_rows[0].row()
        pid_item = self.process_table.item(row, 0)
        if pid_item:
            return int(pid_item.text())
        return None

    def show_process_detail(self):
        """显示进程详情"""
        pid = self.get_selected_pid()
        if pid is None:
            QMessageBox.warning(self, "提示", "请先选择一个进程")
            return

        try:
            # 发送请求
            request = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_PROCESS_DETAIL,
                data={'pid': pid}
            )

            if not send_message(self.client_socket, request):
                QMessageBox.warning(self, "错误", "发送请求失败")
                return

            # 接收响应
            response = receive_message(self.client_socket)

            if response is None:
                QMessageBox.warning(self, "错误", "接收响应失败")
                return

            if response.data.get('status') == 'ok':
                detail = response.data.get('detail', {})
                self.show_detail_dialog(detail)
            else:
                error_msg = response.data.get('message', '未知错误')
                QMessageBox.warning(self, "错误", error_msg)

        except Exception as e:
            QMessageBox.critical(self, "错误", f"获取进程详情失败：{e}")

    def show_detail_dialog(self, detail):
        """显示进程详情对话框"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"进程详情 - {detail.get('name', 'Unknown')}")
        dialog.setMinimumSize(500, 400)

        layout = QVBoxLayout()
        dialog.setLayout(layout)

        # 使用文本框显示详情
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setFont(QFont("Consolas", 10))

        # 格式化内存大小
        def format_bytes(bytes_val):
            for unit in ['B', 'KB', 'MB', 'GB']:
                if bytes_val < 1024:
                    return f"{bytes_val:.2f} {unit}"
                bytes_val /= 1024
            return f"{bytes_val:.2f} TB"

        # 格式化时间
        import datetime
        create_time = detail.get('create_time', 0)
        if create_time:
            create_time_str = datetime.datetime.fromtimestamp(create_time).strftime('%Y-%m-%d %H:%M:%S')
        else:
            create_time_str = 'N/A'

        memory_info = detail.get('memory_info', {})

        info_text = f"""
═══════════════════════════════════════════════════
                    进程详细信息
═══════════════════════════════════════════════════

【基本信息】
  PID:          {detail.get('pid', 'N/A')}
  进程名称:     {detail.get('name', 'N/A')}
  状态:         {detail.get('status', 'N/A')}
  用户:         {detail.get('username', 'N/A')}

【资源使用】
  CPU 使用率:   {detail.get('cpu_percent', 0):.1f}%
  内存 使用率:  {detail.get('memory_percent', 0):.1f}%
  物理内存:     {format_bytes(memory_info.get('rss', 0))}
  虚拟内存:     {format_bytes(memory_info.get('vms', 0))}
  线程数:       {detail.get('num_threads', 'N/A')}

【其他信息】
  启动时间:     {create_time_str}
  可执行文件:   {detail.get('exe', 'N/A')}

【命令行】
  {detail.get('cmdline', 'N/A')}

═══════════════════════════════════════════════════
"""
        text_edit.setText(info_text)
        layout.addWidget(text_edit)

        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.close)
        layout.addWidget(close_btn)

        dialog.exec_()

    def kill_selected_process(self):
        """结束选中的进程"""
        pid = self.get_selected_pid()
        if pid is None:
            QMessageBox.warning(self, "提示", "请先选择一个进程")
            return

        # 获取进程名称和权限信息
        selected_rows = self.process_table.selectionModel().selectedRows()
        row = selected_rows[0].row()
        proc_name = self.process_table.item(row, 1).text()

        # ⭐ 检查是否有权限
        proc_info = None
        for p in self.processes:
            if p['pid'] == pid:
                proc_info = p
                break

        if proc_info and not proc_info.get('can_operate', True):
            reply = QMessageBox.warning(
                self, "权限警告",
                f"⚠️ 进程 {proc_name} (PID: {pid}) 可能没有操作权限！\n\n"
                f"该进程属于用户: {proc_info.get('username', 'N/A')}\n\n"
                f"如需结束此进程，请以管理员身份运行程序。\n\n"
                f"是否仍要尝试结束？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        # 确认对话框
        reply = QMessageBox.question(
            self, "确认",
            f"确定要结束进程 {proc_name} (PID: {pid}) 吗？\n\n⚠️ 这可能导致数据丢失！",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply != QMessageBox.Yes:
            return

        try:
            # 发送请求
            request = Message(
                msg_type=MSG_TYPE_REQUEST,
                action=ACTION_PROCESS_KILL,
                data={'pid': pid}
            )

            if not send_message(self.client_socket, request):
                QMessageBox.warning(self, "错误", "发送请求失败")
                return

            # 接收响应
            response = receive_message(self.client_socket)

            if response is None:
                QMessageBox.warning(self, "错误", "接收响应失败")
                return

            if response.data.get('status') == 'ok':
                QMessageBox.information(self, "成功", response.data.get('message', '进程已结束'))
                # 刷新列表
                self.load_process_list()
            else:
                error_msg = response.data.get('message', '未知错误')
                QMessageBox.warning(self, "错误", error_msg)

        except Exception as e:
            QMessageBox.critical(self, "错误", f"结束进程失败：{e}")

    def closeEvent(self, event):
        """窗口关闭事件"""
        # 停止自动刷新
        self.refresh_timer.stop()
        event.accept()
