"""
管理端 - 主窗口
"""
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QGroupBox, QTextEdit, QTabWidget, QListWidget,
                             QListWidgetItem, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
import sys
from client.ui.process_manager_window import ProcessManagerWindow  # ⭐ 新增
from client.ui.screen_monitor_window import ScreenMonitorWindow  # ⭐ 新增
from client.ui.registry_manager_window import RegistryManagerWindow  # ⭐ 新增



class MainWindow(QMainWindow):
    """管理端主窗口"""

    def __init__(self):
        super().__init__()
        self.listener = None
        self.connected_clients = {}  # 使用字典保存 {address: socket}
        self.current_client_socket = None
        self.current_client_address = None  # 保存当前选中的客户端地址
        self.file_manager_windows = {}  # 保存文件管理窗口 {address: window}
        self.init_ui()
        # print("DEBUG: MainWindow 初始化完成")

    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle("徐浩然制作的远程管理系统 - 管理端")
        self.setGeometry(100, 100, 900, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # 1. 监听配置区域
        config_group = self._create_config_group()
        main_layout.addWidget(config_group)

        # 2. 已连接客户端列表
        client_group = self._create_client_list_group()
        main_layout.addWidget(client_group)

        # 3. 功能按钮区域（替代标签页）
        function_group = self._create_function_buttons()
        main_layout.addWidget(function_group)

        # 4. 日志区域
        log_group = self._create_log_group()
        main_layout.addWidget(log_group)

        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QPushButton {
                padding: 5px 15px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)

    def _create_config_group(self):
        """创建监听配置组"""
        group = QGroupBox("监听配置")
        layout = QHBoxLayout()

        # 端口输入
        port_label = QLabel("监听端口：")
        self.port_input = QLineEdit()
        self.port_input.setText("9999")
        self.port_input.setFixedWidth(100)

        # 启动/停止按钮
        self.start_btn = QPushButton("🚀 启动监听")
        self.start_btn.clicked.connect(self.on_start_clicked)
        self.stop_btn = QPushButton("⏹️ 停止监听")
        self.stop_btn.clicked.connect(self.on_stop_clicked)
        self.stop_btn.setEnabled(False)

        # 状态标签
        self.status_label = QLabel("⚫ 未启动")
        self.status_label.setStyleSheet("font-size: 14px; color: #666;")

        layout.addWidget(port_label)
        layout.addWidget(self.port_input)
        layout.addWidget(self.start_btn)
        layout.addWidget(self.stop_btn)
        layout.addStretch()
        layout.addWidget(self.status_label)

        group.setLayout(layout)
        return group

    def _create_client_list_group(self):
        """创建客户端列表组"""
        group = QGroupBox("已连接的客户端")
        layout = QVBoxLayout()

        self.client_list = QListWidget()
        # 连接点击事件
        self.client_list.itemClicked.connect(self.on_client_selected)
        # print("DEBUG: itemClicked信号已连接")

        layout.addWidget(self.client_list)

        # 刷新按钮
        refresh_btn = QPushButton("🔄 刷新列表")
        refresh_btn.clicked.connect(self.refresh_client_list)
        layout.addWidget(refresh_btn)

        group.setLayout(layout)
        group.setMaximumHeight(200)
        return group

    def _create_function_buttons(self):
        """创建功能按钮组"""
        group = QGroupBox("远程管理功能")
        layout = QVBoxLayout()

        # 提示标签
        self.function_hint = QLabel("请先选择一个已连接的客户端")
        self.function_hint.setStyleSheet("color: #999; font-style: italic;")
        layout.addWidget(self.function_hint)

        # 按钮布局
        button_layout = QHBoxLayout()

        # 文件管理按钮
        self.file_manager_btn = QPushButton("📁 文件管理")
        self.file_manager_btn.setMinimumHeight(50)
        self.file_manager_btn.setEnabled(False)
        self.file_manager_btn.clicked.connect(self.open_file_manager)
        button_layout.addWidget(self.file_manager_btn)

        # 进程管理按钮
        self.process_manager_btn = QPushButton("⚙️ 进程管理")
        self.process_manager_btn.setMinimumHeight(50)
        self.process_manager_btn.setEnabled(False)
        self.process_manager_btn.clicked.connect(self.open_process_manager)
        button_layout.addWidget(self.process_manager_btn)

        # 屏幕监控按钮
        self.screen_monitor_btn = QPushButton("🖥️ 屏幕监控")
        self.screen_monitor_btn.setMinimumHeight(50)
        self.screen_monitor_btn.setEnabled(False)
        self.screen_monitor_btn.clicked.connect(self.open_screen_monitor)
        button_layout.addWidget(self.screen_monitor_btn)

        # 注册表管理按钮
        self.reg_manager_btn = QPushButton("📝 注册表管理")
        self.reg_manager_btn.setMinimumHeight(50)
        self.reg_manager_btn.setEnabled(False)
        self.reg_manager_btn.clicked.connect(self.open_reg_manager)
        button_layout.addWidget(self.reg_manager_btn)


        layout.addLayout(button_layout)
        group.setLayout(layout)
        return group

    def _create_log_group(self):
        """创建日志组"""
        group = QGroupBox("运行日志")
        layout = QVBoxLayout()

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        layout.addWidget(self.log_text)

        group.setLayout(layout)
        return group

    def on_client_selected(self, item):
        """当用户点击客户端列表时调用"""
        # print("=" * 50)
        # print("DEBUG: on_client_selected 被调用!!!")
        # print("=" * 50)

        client_text = item.text()
        # print(f"DEBUG: 点击的项目文本: '{client_text}'")

        self.add_log(f"选择了客户端：{client_text}")

        # 解析地址
        try:
            parts = client_text.split(':')
            address = (parts[0], int(parts[1]))
            # print(f"DEBUG: 解析地址成功: {address}")

            # 查找socket
            if address in self.connected_clients:
                self.current_client_socket = self.connected_clients[address]
                self.current_client_address = address
                # print(f"DEBUG: 找到socket!")

                # 更新提示文本和启用按钮
                self.function_hint.setText(f"当前选中：{client_text}")
                self.function_hint.setStyleSheet("color: #4CAF50; font-weight: bold;")
                self.file_manager_btn.setEnabled(True)
                self.process_manager_btn.setEnabled(True)
                self.screen_monitor_btn.setEnabled(True)
                self.reg_manager_btn.setEnabled(True)

                self.add_log(f"✅ 已选中客户端，可以使用远程管理功能")
            else:
                print(f"ERROR: 地址不在字典中")
                # print(f"  查找: {address}")
                # print(f"  字典: {list(self.connected_clients.keys())}")
        except Exception as e:
            # print(f"ERROR: 解析失败: {e}")
            import traceback
            traceback.print_exc()

    def open_file_manager(self):
        """打开文件管理窗口"""
        if not self.current_client_socket or not self.current_client_address:
            QMessageBox.warning(self, "提示", "请先选择一个客户端")
            return

        address = self.current_client_address
        client_text = f"{address[0]}:{address[1]}"

        # 如果窗口已存在，则激活它
        if address in self.file_manager_windows:
            window = self.file_manager_windows[address]
            if window.isVisible():
                window.activateWindow()
                window.raise_()
                self.add_log(f"📁 激活已打开的文件管理窗口: {client_text}")
                return
            else:
                # 窗口已关闭，移除引用
                del self.file_manager_windows[address]

        # 创建新窗口
        try:
            from client.ui.file_manager_window import FileManagerWindow
            window = FileManagerWindow(self.current_client_socket, client_text, self)
            self.file_manager_windows[address] = window
            window.show()
            self.add_log(f"📁 打开文件管理窗口: {client_text}")
        except Exception as e:
            print(f"ERROR: 打开文件管理窗口失败: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "错误", f"打开文件管理窗口失败：{str(e)}")

    def open_process_manager(self):
        """打开进程管理窗口"""
        if not self.current_client_socket or not self.current_client_address:
            QMessageBox.warning(self, "提示", "请先选择一个客户端")
            return

        address = self.current_client_address
        client_text = f"{address[0]}:{address[1]}"

        # 如果窗口已存在，则激活它
        if not hasattr(self, 'process_manager_windows'):
            self.process_manager_windows = {}

        if address in self.process_manager_windows:
            window = self.process_manager_windows[address]
            if window.isVisible():
                window.activateWindow()
                window.raise_()
                self.add_log(f"⚙️ 激活已打开的进程管理窗口: {client_text}")
                return
            else:
                # 窗口已关闭，移除引用
                del self.process_manager_windows[address]

        # 创建新窗口
        try:
            window = ProcessManagerWindow(self.current_client_socket, client_text, self)
            self.process_manager_windows[address] = window
            window.show()
            self.add_log(f"⚙️ 打开进程管理窗口: {client_text}")
        except Exception as e:
            print(f"ERROR: 打开进程管理窗口失败: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "错误", f"打开进程管理窗口失败：{str(e)}")

    def open_screen_monitor(self):
        """打开屏幕监控窗口"""
        if not self.current_client_socket or not self.current_client_address:
            QMessageBox.warning(self, "提示", "请先选择一个客户端")
            return

        address = self.current_client_address
        client_text = f"{address[0]}:{address[1]}"

        # 检查是否已存在
        if not hasattr(self, 'screen_monitor_windows'):
            self.screen_monitor_windows = {}

        if address in self.screen_monitor_windows:
            window = self.screen_monitor_windows[address]
            if window.isVisible():
                window.activateWindow()
                window.raise_()
                self.add_log(f"🖥️ 激活已打开的屏幕监控: {client_text}")
                return
            else:
                del self.screen_monitor_windows[address]

        # 创建新窗口
        try:
            window = ScreenMonitorWindow(self.current_client_socket, client_text, self)
            self.screen_monitor_windows[address] = window
            window.show()
            self.add_log(f"🖥️ 打开屏幕监控: {client_text}")
        except Exception as e:
            print(f"ERROR: 打开屏幕监控失败: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "错误", f"打开屏幕监控失败：{str(e)}")

    def open_reg_manager(self):
        """打开注册表管理窗口"""
        if not self.current_client_socket or not self.current_client_address:
            QMessageBox.warning(self, "提示", "请先选择一个客户端")
            return

        address = self.current_client_address
        client_text = f"{address[0]}:{address[1]}"

        # 检查缓存
        if not hasattr(self, 'reg_manager_windows'):
            self.reg_manager_windows = {}

        if address in self.reg_manager_windows:
            window = self.reg_manager_windows[address]
            if window.isVisible():
                window.activateWindow()
                window.raise_()
                self.add_log(f"📝 激活已打开的注册表管理: {client_text}")
                return
            else:
                del self.reg_manager_windows[address]

        # 创建新窗口
        try:
            window = RegistryManagerWindow(self.current_client_socket, client_text, self)
            self.reg_manager_windows[address] = window
            window.show()
            self.add_log(f"📝 打开注册表管理: {client_text}")
        except Exception as e:
            print(f"ERROR: 打开注册表管理失败: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "错误", f"打开注册表管理失败：{str(e)}")



    def add_client(self, client_socket, address):
        """添加客户端"""
        # print(f"DEBUG: add_client - address={address}")

        self.connected_clients[address] = client_socket
        client_text = f"{address[0]}:{address[1]}"
        self.client_list.addItem(client_text)

        # print(f"DEBUG: 列表项数量: {self.client_list.count()}")
        self.add_log(f"✅ 客户端已连接: {client_text}")

    def remove_client(self, address):
        """移除客户端"""
        if address in self.connected_clients:
            del self.connected_clients[address]

        # 从列表中移除
        client_text = f"{address[0]}:{address[1]}"
        items = self.client_list.findItems(client_text, Qt.MatchExactly)
        for item in items:
            self.client_list.takeItem(self.client_list.row(item))

        # 关闭相关窗口
        if address in self.file_manager_windows:
            window = self.file_manager_windows[address]
            window.close()
            del self.file_manager_windows[address]

        self.add_log(f"⚠️  客户端已断开: {client_text}")

    def on_start_clicked(self):
        """点击启动监听"""
        port = self.port_input.text().strip()

        if not port.isdigit():
            QMessageBox.warning(self, "输入错误", "端口必须是数字！")
            return

        port = int(port)
        self.add_log(f"正在启动监听，端口：{port}...")
        self.start_listening(port)

    def on_stop_clicked(self):
        """点击停止监听"""
        self.add_log("停止监听...")
        self.stop_listening()

    def start_listening(self, port):
        """启动监听（占位，由main.py实现）"""
        pass

    def stop_listening(self):
        """停止监听（占位，由main.py实现）"""
        pass

    def refresh_client_list(self):
        """刷新客户端列表"""
        self.add_log("刷新客户端列表")
        # print(f"DEBUG: 当前连接的客户端: {list(self.connected_clients.keys())}")

    def add_log(self, message):
        """添加日志"""
        self.log_text.append(message)
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )

