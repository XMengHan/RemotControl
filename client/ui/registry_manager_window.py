"""
注册表管理窗口
"""
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QTreeWidget, QTreeWidgetItem, QTableWidget, QTableWidgetItem,
                             QHeaderView, QMessageBox, QSplitter, QMenu, QInputDialog, QLabel)
from PyQt5.QtCore import Qt
from common.protocol import *
from common.message import Message, send_message, receive_message


class RegistryManagerWindow(QMainWindow):
    def __init__(self, client_socket, client_name, parent=None):
        super().__init__(parent)
        self.client_socket = client_socket
        self.client_name = client_name
        self.current_path = ""
        self.init_ui()
        self.load_root_keys()

    def init_ui(self):
        self.setWindowTitle(f"注册表管理 - {self.client_name}")
        self.resize(1000, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        # 地址栏
        self.path_label = QLabel("当前路径: ")
        layout.addWidget(self.path_label)

        # 分割器
        splitter = QSplitter(Qt.Horizontal)

        # 左侧树 (Keys)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("注册表键 (Keys)")
        self.tree.itemExpanded.connect(self.on_item_expanded)
        self.tree.itemClicked.connect(self.on_item_clicked)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_tree_menu)
        splitter.addWidget(self.tree)

        # 右侧表 (Values)
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(['名称', '类型', '数据'])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_table_menu)
        splitter.addWidget(self.table)

        # 设置分割比例
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        layout.addWidget(splitter)

    def load_root_keys(self):
        """加载根键"""
        roots = ['HKEY_CLASSES_ROOT', 'HKEY_CURRENT_USER', 'HKEY_LOCAL_MACHINE',
                 'HKEY_USERS', 'HKEY_CURRENT_CONFIG']
        for root in roots:
            item = QTreeWidgetItem(self.tree)
            item.setText(0, root)
            item.setChildIndicatorPolicy(QTreeWidgetItem.ShowIndicator)  # 显示展开箭头
            item.setData(0, Qt.UserRole, root)  # 存储完整路径

    def get_item_path(self, item):
        """获取节点的完整路径"""
        path = []
        while item:
            path.insert(0, item.text(0))
            item = item.parent()
        return "\\".join(path)

    def on_item_expanded(self, item):
        """展开节点时加载子键"""
        # 如果已经加载过子节点，就不再加载
        if item.childCount() > 0:
            return

        path = self.get_item_path(item)
        self.load_keys(path, item)

    def on_item_clicked(self, item, column):
        """点击节点时加载值"""
        path = self.get_item_path(item)
        self.current_path = path
        self.path_label.setText(f"当前路径: {path}")

        # 如果没有子节点且没加载过，顺便尝试加载子节点
        if item.childCount() == 0:
            self.load_keys(path, item)

        # 加载右侧的值
        self.load_values(path)

    def load_keys(self, path, parent_item):
        """从服务器获取子键"""
        response = self.send_request(ACTION_REG_QUERY, {'path': path})
        if response and response.data.get('status') == 'ok':
            subkeys = response.data.get('subkeys', [])

            # 避免重复添加
            existing_texts = [parent_item.child(i).text(0) for i in range(parent_item.childCount())]

            for key in subkeys:
                if key not in existing_texts:
                    child = QTreeWidgetItem(parent_item)
                    child.setText(0, key)
                    child.setChildIndicatorPolicy(QTreeWidgetItem.ShowIndicator)

    def load_values(self, path):
        """从服务器获取值"""
        response = self.send_request(ACTION_REG_QUERY, {'path': path})
        if response and response.data.get('status') == 'ok':
            values = response.data.get('values', [])
            self.table.setRowCount(0)
            for row, val in enumerate(values):
                self.table.insertRow(row)
                self.table.setItem(row, 0, QTableWidgetItem(str(val['name'])))

                # 转换类型显示
                type_id = val['type']
                type_str = "REG_SZ"
                if type_id == 1:
                    type_str = "REG_SZ"
                elif type_id == 4:
                    type_str = "REG_DWORD"
                else:
                    type_str = str(type_id)

                self.table.setItem(row, 1, QTableWidgetItem(type_str))
                self.table.setItem(row, 2, QTableWidgetItem(str(val['data'])))

    def send_request(self, action, data):
        """发送请求通用方法"""
        try:
            msg = Message(MSG_TYPE_REQUEST, action, data)
            send_message(self.client_socket, msg)
            return receive_message(self.client_socket)
        except Exception as e:
            print(f"请求失败: {e}")
            return None

    # --- 右键菜单与操作 ---

    def show_tree_menu(self, pos):
        """左侧树右键菜单"""
        item = self.tree.itemAt(pos)
        if not item: return

        menu = QMenu()
        del_action = menu.addAction("❌ 删除此键")
        create_action = menu.addAction("➕ 新建子键")

        action = menu.exec_(self.tree.mapToGlobal(pos))

        if action == del_action:
            self.delete_key(item)
        elif action == create_action:
            self.create_key(item)

    def show_table_menu(self, pos):
        """右侧表右键菜单"""
        menu = QMenu()
        create_str = menu.addAction("➕ 新建字符串值 (REG_SZ)")
        create_dword = menu.addAction("➕ 新建DWORD值")

        item = self.table.itemAt(pos)
        del_action = None
        if item:
            menu.addSeparator()
            del_action = menu.addAction("❌ 删除此值")

        action = menu.exec_(self.table.mapToGlobal(pos))

        if action == del_action and item:
            row = item.row()
            name = self.table.item(row, 0).text()
            self.delete_value(name)
        elif action == create_str:
            self.create_value("REG_SZ")
        elif action == create_dword:
            self.create_value("REG_DWORD")

    def delete_key(self, item):
        path = self.get_item_path(item)
        reply = QMessageBox.warning(self, "警告", f"确定要删除键 '{path}' 吗？\n这是高风险操作！",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            resp = self.send_request(ACTION_REG_DELETE_KEY, {'path': path})
            if resp and resp.data.get('status') == 'ok':
                parent = item.parent()
                if parent:
                    parent.removeChild(item)
                QMessageBox.information(self, "成功", "删除成功")
            else:
                QMessageBox.warning(self, "失败", resp.data.get('message', '未知错误'))

    def create_key(self, parent_item):
        name, ok = QInputDialog.getText(self, "新建键", "输入新键名称:")
        if ok and name:
            parent_path = self.get_item_path(parent_item)
            new_path = f"{parent_path}\\{name}"
            resp = self.send_request(ACTION_REG_CREATE_KEY, {'path': new_path})
            if resp and resp.data.get('status') == 'ok':
                child = QTreeWidgetItem(parent_item)
                child.setText(0, name)
                QMessageBox.information(self, "成功", "创建成功")

    def delete_value(self, name):
        reply = QMessageBox.warning(self, "警告", f"确定要删除值 '{name}' 吗？", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            resp = self.send_request(ACTION_REG_DELETE_VALUE, {'path': self.current_path, 'name': name})
            if resp and resp.data.get('status') == 'ok':
                self.load_values(self.current_path)
            else:
                QMessageBox.warning(self, "失败", resp.data.get('message', '删除失败'))

    def create_value(self, vtype):
        name, ok = QInputDialog.getText(self, "新建值", "输入值名称:")
        if not (ok and name): return

        data, ok = QInputDialog.getText(self, "输入数据", f"输入数据 ({vtype}):")
        if not ok: return

        resp = self.send_request(ACTION_REG_SET_VALUE, {
            'path': self.current_path,
            'name': name,
            'type': vtype,
            'data': data
        })

        if resp and resp.data.get('status') == 'ok':
            self.load_values(self.current_path)
        else:
            QMessageBox.warning(self, "失败", resp.data.get('message', '设置失败'))
