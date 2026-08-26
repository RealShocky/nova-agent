import base64
from pathlib import Path
from typing import Optional

# pyrefly: ignore [missing-import]
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLabel, QPushButton
)
# pyrefly: ignore [missing-import]
from PyQt6.QtCore import Qt, pyqtSignal, QByteArray, QBuffer, QIODevice
# pyrefly: ignore [missing-import]
from PyQt6.QtGui import QImage, QPixmap, QTextCursor

class InnerChatTextEdit(QTextEdit):
    """QTextEdit that intercepts pasted images and drag-and-drop images."""
    image_pasted = pyqtSignal(str, QPixmap)  # b64_str, pixmap
    submit_requested = pyqtSignal()

    def canInsertFromMimeData(self, source) -> bool:
        if source.hasImage() or self._has_image_url(source):
            return True
        return super().canInsertFromMimeData(source)

    def insertFromMimeData(self, source):
        if source.hasImage():
            image = QImage(source.imageData())
            if not image.isNull():
                self._handle_qimage(image)
                return
                
        if self._has_image_url(source):
            for url in source.urls():
                local_path = url.toLocalFile()
                if local_path and Path(local_path).suffix.lower() in ['.png', '.jpg', '.jpeg', '.bmp', '.webp']:
                    image = QImage(local_path)
                    if not image.isNull():
                        self._handle_qimage(image)
                        return

        super().insertFromMimeData(source)

    def _has_image_url(self, source) -> bool:
        if source.hasUrls():
            for url in source.urls():
                ext = Path(url.toLocalFile()).suffix.lower()
                if ext in ['.png', '.jpg', '.jpeg', '.bmp', '.webp']:
                    return True
        return False

    def _handle_qimage(self, image: QImage):
        # Convert QImage to PNG base64
        byte_array = QByteArray()
        buffer = QBuffer(byte_array)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buffer, "PNG")
        b64_str = bytes(byte_array.toBase64()).decode('utf-8')
        pixmap = QPixmap.fromImage(image)
        self.image_pasted.emit(b64_str, pixmap)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Tab:
            cursor = self.textCursor()
            cursor.insertText("    ")
            return
            
        if event.key() == Qt.Key.Key_Return:
            if event.modifiers() == Qt.KeyboardModifier.ShiftModifier:
                # Shift+Enter creates newline
                super().keyPressEvent(event)
                return
            elif event.modifiers() == Qt.KeyboardModifier.ControlModifier or not event.modifiers():
                # Enter or Ctrl+Enter submits
                self.submit_requested.emit()
                return
                
        super().keyPressEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasImage() or self._has_image_url(event.mimeData()):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event):
        if event.mimeData().hasImage() or self._has_image_url(event.mimeData()):
            self.insertFromMimeData(event.mimeData())
            event.acceptProposedAction()
        else:
            super().dropEvent(event)


class ChatInputWidget(QWidget):
    """Modern input widget with text editing and image attachment preview."""
    textChanged = pyqtSignal()
    submit_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.attached_image_b64: Optional[str] = None
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(4)
        
        # Attachment preview container (hidden by default)
        self.preview_container = QWidget()
        self.preview_container.setStyleSheet("""
            QWidget {
                background-color: rgba(45, 45, 45, 0.95);
                border: 1px solid #444444;
                border-radius: 6px;
                padding: 4px;
            }
        """)
        preview_layout = QHBoxLayout(self.preview_container)
        preview_layout.setContentsMargins(6, 4, 6, 4)
        preview_layout.setSpacing(8)
        
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setFixedSize(48, 48)
        self.thumbnail_label.setScaledContents(True)
        self.thumbnail_label.setStyleSheet("border-radius: 4px;")
        preview_layout.addWidget(self.thumbnail_label)
        
        self.preview_info = QLabel("Image attached (will be sent with prompt)")
        self.preview_info.setStyleSheet("color: #4CAF50; font-size: 11px; font-weight: bold;")
        preview_layout.addWidget(self.preview_info)
        
        preview_layout.addStretch()
        
        # Remove attachment button
        self.remove_btn = QPushButton("✕")
        self.remove_btn.setFixedSize(24, 24)
        self.remove_btn.setStyleSheet("""
            QPushButton {
                background-color: #555555;
                color: #ffffff;
                border: none;
                border-radius: 12px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #ff4444;
            }
        """)
        self.remove_btn.clicked.connect(self.clear_attachment)
        preview_layout.addWidget(self.remove_btn)
        
        self.preview_container.hide()
        main_layout.addWidget(self.preview_container)
        
        # Text input area
        self.text_edit = InnerChatTextEdit()
        self.text_edit.setPlaceholderText("What can I do for you? (You can paste/drop images here)")
        self.text_edit.setFixedHeight(90)
        self.text_edit.textChanged.connect(self.textChanged.emit)
        self.text_edit.submit_requested.connect(self.submit_requested.emit)
        self.text_edit.image_pasted.connect(self.handle_image_pasted)
        main_layout.addWidget(self.text_edit)
        
    def handle_image_pasted(self, b64_str: str, pixmap: QPixmap):
        """Show preview chip for attached image."""
        self.attached_image_b64 = b64_str
        self.thumbnail_label.setPixmap(pixmap.scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.preview_container.show()
        self.textChanged.emit()
        
    def clear_attachment(self):
        """Remove currently attached image."""
        self.attached_image_b64 = None
        self.thumbnail_label.clear()
        self.preview_container.hide()
        self.textChanged.emit()
        
    def get_attached_image_b64(self) -> Optional[str]:
        return self.attached_image_b64
        
    def toPlainText(self) -> str:
        return self.text_edit.toPlainText()
        
    def setText(self, text: str):
        self.text_edit.setText(text)
        
    def setPlaceholderText(self, text: str):
        self.text_edit.setPlaceholderText(text)
        
    def setStyleSheet(self, style: str):
        self.text_edit.setStyleSheet(style)
        
    def clear(self):
        self.text_edit.clear()
        self.clear_attachment()

    def setTabChangesFocus(self, b: bool):
        self.text_edit.setTabChangesFocus(b)
        
    def textCursor(self) -> QTextCursor:
        return self.text_edit.textCursor()
        
    def setTextCursor(self, cursor: QTextCursor):
        self.text_edit.setTextCursor(cursor)
        
    def setFocus(self):
        self.text_edit.setFocus()
        
    def keyPressEvent(self, event):
        self.text_edit.keyPressEvent(event)
        
    def __getattr__(self, name):
        """Forward any missing attributes/methods directly to inner text_edit."""
        if hasattr(self.text_edit, name):
            return getattr(self.text_edit, name)
        raise AttributeError(f"'{self.__class__.__name__}' has no attribute '{name}'")
