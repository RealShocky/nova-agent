import os
from datetime import datetime
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QListWidget, QListWidgetItem, QWidget, QMessageBox, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

class SessionItemWidget(QWidget):
    """Custom widget for a session entry in the list."""
    open_requested = pyqtSignal(str)
    delete_requested = pyqtSignal(str)
    
    def __init__(self, session_info: dict, is_dark: bool = True):
        super().__init__()
        self.session_id = session_info["id"]
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(10)
        
        # Info column
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        title_text = session_info.get("title", "Untitled Session")
        title_label = QLabel(title_text)
        title_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #ffffff;" if is_dark else "font-weight: bold; font-size: 13px; color: #111111;")
        info_layout.addWidget(title_label)
        
        # Format date & message count
        date_str = session_info.get("updated_at", "")
        try:
            dt = datetime.fromisoformat(date_str)
            formatted_date = dt.strftime("%b %d, %H:%M")
        except Exception:
            formatted_date = date_str[:16] if date_str else "Recent"
            
        msg_count = session_info.get("message_count", 0)
        active_badge = " (Active)" if session_info.get("is_active") else ""
        meta_label = QLabel(f"{formatted_date} • {msg_count} messages{active_badge}")
        meta_color = "#4CAF50" if session_info.get("is_active") else ("#888888" if is_dark else "#666666")
        meta_label.setStyleSheet(f"font-size: 11px; color: {meta_color};")
        info_layout.addWidget(meta_label)
        
        layout.addLayout(info_layout, stretch=1)
        
        # Open button
        open_btn = QPushButton("Open")
        open_btn.setFixedHeight(28)
        open_btn.setStyleSheet("""
            QPushButton {
                background-color: #2e7d32;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 4px 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #388e3c;
            }
        """)
        open_btn.clicked.connect(lambda: self.open_requested.emit(self.session_id))
        layout.addWidget(open_btn)
        
        # Delete button
        del_btn = QPushButton("✕")
        del_btn.setFixedSize(28, 28)
        del_btn.setStyleSheet("""
            QPushButton {
                background-color: #424242;
                color: #ff5252;
                border: none;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d32f2f;
                color: white;
            }
        """)
        del_btn.clicked.connect(lambda: self.delete_requested.emit(self.session_id))
        layout.addWidget(del_btn)

class SessionDialog(QDialog):
    """Dialog to manage, create, and switch chat sessions."""
    session_selected = pyqtSignal(str)
    new_session_created = pyqtSignal()
    
    def __init__(self, session_manager, parent=None, is_dark: bool = True):
        super().__init__(parent)
        self.session_manager = session_manager
        self.is_dark = is_dark
        
        self.setWindowTitle("Chat Sessions & Memory")
        self.setFixedSize(480, 520)
        self.setup_ui()
        self.load_sessions()
        
    def setup_ui(self):
        bg_color = "#1e1e1e" if self.is_dark else "#f5f5f5"
        text_color = "#ffffff" if self.is_dark else "#000000"
        self.setStyleSheet(f"background-color: {bg_color}; color: {text_color}; font-family: Inter, Segoe UI, sans-serif;")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        # Header layout
        header_layout = QHBoxLayout()
        title_label = QLabel("💬 Chat Sessions")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        # New Chat button
        new_chat_btn = QPushButton("+ New Chat")
        new_chat_btn.setFixedHeight(32)
        new_chat_btn.setStyleSheet("""
            QPushButton {
                background-color: #1976D2;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 14px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #2196F3;
            }
        """)
        new_chat_btn.clicked.connect(self.handle_new_chat)
        header_layout.addWidget(new_chat_btn)
        
        layout.addLayout(header_layout)
        
        # Workspace info
        ws_name = os.path.basename(self.session_manager.workspace_path) or self.session_manager.workspace_path
        ws_label = QLabel(f"📁 Workspace: {ws_name}")
        ws_label.setStyleSheet("font-size: 11px; color: #888888;")
        layout.addWidget(ws_label)
        
        # Sessions list
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(f"""
            QListWidget {{
                background-color: {'#262626' if self.is_dark else '#ffffff'};
                border: 1px solid {'#333333' if self.is_dark else '#e0e0e0'};
                border-radius: 8px;
                padding: 4px;
            }}
            QListWidget::item {{
                border-bottom: 1px solid {'#333333' if self.is_dark else '#f0f0f0'};
                border-radius: 6px;
                margin: 2px 0px;
            }}
        """)
        layout.addWidget(self.list_widget, stretch=1)
        
        # Close button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setFixedSize(80, 30)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {'#333333' if self.is_dark else '#e0e0e0'};
                color: {text_color};
                border: none;
                border-radius: 4px;
            }}
            QPushButton:hover {{
                background-color: {'#444444' if self.is_dark else '#d0d0d0'};
            }}
        """)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)
        
    def load_sessions(self):
        """Populate the sessions list."""
        self.list_widget.clear()
        sessions = self.session_manager.list_sessions()
        
        if not sessions:
            empty_item = QListWidgetItem("No saved sessions in this workspace.")
            empty_item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list_widget.addItem(empty_item)
            return
            
        for sess in sessions:
            item = QListWidgetItem(self.list_widget)
            item_widget = SessionItemWidget(sess, is_dark=self.is_dark)
            item_widget.open_requested.connect(self.handle_open_session)
            item_widget.delete_requested.connect(self.handle_delete_session)
            
            item.setSizeHint(item_widget.sizeHint())
            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, item_widget)

    def handle_new_chat(self):
        self.new_session_created.emit()
        self.accept()

    def handle_open_session(self, session_id: str):
        self.session_selected.emit(session_id)
        self.accept()

    def handle_delete_session(self, session_id: str):
        reply = QMessageBox.question(
            self,
            "Delete Session",
            "Are you sure you want to delete this chat session?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.session_manager.delete_session(session_id)
            self.load_sessions()
