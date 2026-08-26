from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt6.QtGui import QPixmap, QIcon
from PyQt6.QtCore import Qt, pyqtSignal
import os
from typing import Dict, Any

class ProviderStatusWidget(QWidget):
    """Widget to display provider status in the status bar."""
    
    clicked = pyqtSignal()  # Signal emitted when widget is clicked
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Provider icon (placeholder for now)
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(16, 16)
        layout.addWidget(self.icon_label)
        
        # Provider name
        self.name_label = QLabel("No Provider")
        layout.addWidget(self.name_label)
        
        # Model name
        self.model_label = QLabel()
        self.model_label.setStyleSheet("color: #666;")
        layout.addWidget(self.model_label)
        
        # Status indicator
        self.status_label = QLabel()
        self.status_label.setFixedSize(8, 8)
        layout.addWidget(self.status_label)
        
        self.setLayout(layout)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
    def mousePressEvent(self, event):
        """Handle click events to open provider settings."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)
        
    def update_status(self, provider_info: Dict[str, Any]):
        """Update the status display with provider information."""
        if not provider_info:
            self.name_label.setText("No Provider")
            self.model_label.setText("")
            self.status_label.setStyleSheet(
                "background-color: #666; border-radius: 4px;"
            )
            return
            
        # Update provider name
        self.name_label.setText(provider_info.get("name", "Unknown"))
        
        # Update model if available
        model = provider_info.get("current_model")
        if model:
            self.model_label.setText(f"({model})")
        else:
            self.model_label.setText("")
        
        # Update status indicator
        if provider_info.get("available", False):
            self.status_label.setStyleSheet(
                "background-color: #4CAF50; border-radius: 4px;"  # Green for available
            )
        else:
            self.status_label.setStyleSheet(
                "background-color: #F44336; border-radius: 4px;"  # Red for unavailable
            )
            
        # Update tooltip with detailed info
        tooltip = f"{provider_info['name']}\n"
        if model:
            tooltip += f"Model: {model}\n"
        if "error" in provider_info:
            tooltip += f"Error: {provider_info['error']}"
        self.setToolTip(tooltip)
