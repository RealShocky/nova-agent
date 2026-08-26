from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                               QComboBox, QLineEdit, QPushButton, QGroupBox, QMessageBox, QStackedWidget, QWidget)
from PyQt6.QtCore import Qt
import os
from dotenv import load_dotenv, set_key
from pathlib import Path

from .providers import ProviderManager
from .provider_config import ProviderConfig

class ProviderSettingsDialog(QDialog):
    def __init__(self, parent=None, store=None):
        super().__init__(parent)
        self.store = store
        self.provider_manager = ProviderManager()
        self.config_manager = ProviderConfig()
        self.setWindowTitle("AI Provider & Endpoint Settings")
        self.setMinimumSize(560, 480)
        
        # Load current settings from .env
        load_dotenv(override=True)
        self.anthropic_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.anthropic_url = os.getenv("ANTHROPIC_BASE_URL", "")
        
        self.openai_key = os.getenv("OPENAI_API_KEY", "")
        self.openai_url = os.getenv("OPENAI_BASE_URL", "")
        
        self.custom_key = os.getenv("CUSTOM_API_KEY", "") or os.getenv("OPENAI_API_KEY", "")
        self.custom_url = os.getenv("CUSTOM_BASE_URL", "https://api.iamvision.tech/v1")
        
        # Modern 2026 Model Lists
        self.provider_models = {
            "anthropic": [
                "claude-sonnet-5",
                "claude-opus-5",
                "claude-fable-5",
                "claude-haiku-4-5-20251001",
                "claude-3-7-sonnet-20250219",
                "claude-3-5-sonnet-20241022"
            ],
            "openai": [
                "gpt-5.6-sol",
                "gpt-5.6-terra",
                "gpt-5.6-luna",
                "o4-mini",
                "o3",
                "o3-pro",
                "o3-mini",
                "gpt-5",
                "gpt-4o",
                "gpt-4o-mini"
            ],
            "custom": [
                "bygheart-reasoning",
                "bygheart-v5",
                "bygheart-vision-v2",
                "bygheart-coder-enterprise",
                "bygheart-clinical-assist",
                "bygheart-cobol-v1",
                "bygheart-music-v1",
                "deepseek-chat",
                "deepseek-reasoner",
                "llama3.3:70b",
                "qwen-2.5-coder-32b",
                "gemini-2.0-flash",
                "gpt-5.6-sol",
                "claude-sonnet-5"
            ]
        }
        
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(14)
        
        # 1. Provider Selection Dropdown
        provider_group = QGroupBox("Select Active Provider")
        provider_layout = QVBoxLayout()
        
        self.provider_combo = QComboBox()
        self.provider_combo.addItem("Anthropic (Claude 5 / 3.7)", "anthropic")
        self.provider_combo.addItem("OpenAI (GPT-5.6 / o-series)", "openai")
        self.provider_combo.addItem("Custom Endpoint (Bygheart / OpenRouter / Ollama / vLLM)", "custom")
            
        current_provider = os.getenv("DEFAULT_PROVIDER", "custom" if (self.custom_url and "iamvision" in self.custom_url) else "anthropic")
        index = self.provider_combo.findData(current_provider)
        if index >= 0:
            self.provider_combo.setCurrentIndex(index)
            
        provider_layout.addWidget(self.provider_combo)
        provider_group.setLayout(provider_layout)
        layout.addWidget(provider_group)
        
        # 2. Dynamic Provider Credentials Stack (Separated per provider)
        self.creds_group = QGroupBox("Provider Connection & Endpoint")
        creds_main_layout = QVBoxLayout()
        
        self.stacked_widget = QStackedWidget()
        
        # Page 0: Anthropic View
        anthropic_page = QWidget()
        anthropic_layout = QVBoxLayout(anthropic_page)
        anthropic_layout.setContentsMargins(5, 5, 5, 5)
        
        anthropic_key_layout = QHBoxLayout()
        anthropic_key_label = QLabel("API Key:")
        anthropic_key_label.setFixedWidth(80)
        self.anthropic_key_input = QLineEdit()
        self.anthropic_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.anthropic_key_input.setText(self.anthropic_key)
        self.anthropic_key_input.setPlaceholderText("sk-ant-...")
        anthropic_key_layout.addWidget(anthropic_key_label)
        anthropic_key_layout.addWidget(self.anthropic_key_input)
        anthropic_layout.addLayout(anthropic_key_layout)
        
        anthropic_url_layout = QHBoxLayout()
        anthropic_url_label = QLabel("Base URL:")
        anthropic_url_label.setFixedWidth(80)
        self.anthropic_url_input = QLineEdit()
        self.anthropic_url_input.setText(self.anthropic_url)
        self.anthropic_url_input.setPlaceholderText("Default: https://api.anthropic.com (optional)")
        anthropic_url_layout.addWidget(anthropic_url_label)
        anthropic_url_layout.addWidget(self.anthropic_url_input)
        anthropic_layout.addLayout(anthropic_url_layout)
        
        self.stacked_widget.addWidget(anthropic_page)
        
        # Page 1: OpenAI View
        openai_page = QWidget()
        openai_layout = QVBoxLayout(openai_page)
        openai_layout.setContentsMargins(5, 5, 5, 5)
        
        openai_key_layout = QHBoxLayout()
        openai_key_label = QLabel("API Key:")
        openai_key_label.setFixedWidth(80)
        self.openai_key_input = QLineEdit()
        self.openai_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.openai_key_input.setText(self.openai_key)
        self.openai_key_input.setPlaceholderText("sk-proj-...")
        openai_key_layout.addWidget(openai_key_label)
        openai_key_layout.addWidget(self.openai_key_input)
        openai_layout.addLayout(openai_key_layout)
        
        openai_url_layout = QHBoxLayout()
        openai_url_label = QLabel("Base URL:")
        openai_url_label.setFixedWidth(80)
        self.openai_url_input = QLineEdit()
        self.openai_url_input.setText(self.openai_url)
        self.openai_url_input.setPlaceholderText("Default: https://api.openai.com/v1 (optional)")
        openai_url_layout.addWidget(openai_url_label)
        openai_url_layout.addWidget(self.openai_url_input)
        openai_layout.addLayout(openai_url_layout)
        
        self.stacked_widget.addWidget(openai_page)
        
        # Page 2: Custom Endpoint View
        custom_page = QWidget()
        custom_layout = QVBoxLayout(custom_page)
        custom_layout.setContentsMargins(5, 5, 5, 5)
        
        custom_url_layout = QHBoxLayout()
        custom_url_label = QLabel("Base URL:")
        custom_url_label.setFixedWidth(80)
        self.custom_url_input = QLineEdit()
        self.custom_url_input.setText(self.custom_url)
        self.custom_url_input.setPlaceholderText("e.g. https://api.iamvision.tech/v1 or http://localhost:11434/v1")
        custom_url_layout.addWidget(custom_url_label)
        custom_url_layout.addWidget(self.custom_url_input)
        custom_layout.addLayout(custom_url_layout)
        
        custom_key_layout = QHBoxLayout()
        custom_key_label = QLabel("API Key:")
        custom_key_label.setFixedWidth(80)
        self.custom_key_input = QLineEdit()
        self.custom_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.custom_key_input.setText(self.custom_key)
        self.custom_key_input.setPlaceholderText("bgh_... or sk-... (optional for local Ollama)")
        custom_key_layout.addWidget(custom_key_label)
        custom_key_layout.addWidget(self.custom_key_input)
        custom_layout.addLayout(custom_key_layout)
        
        self.stacked_widget.addWidget(custom_page)
        
        creds_main_layout.addWidget(self.stacked_widget)
        self.creds_group.setLayout(creds_main_layout)
        layout.addWidget(self.creds_group)
        
        # 3. Model Selection (Editable dropdown)
        model_group = QGroupBox("Model Selection")
        model_layout = QVBoxLayout()
        
        model_label = QLabel("Select or Type Any Custom Model Name:")
        model_label.setStyleSheet("font-weight: bold;")
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)  # Allows entering any custom model name!
        
        model_layout.addWidget(model_label)
        model_layout.addWidget(self.model_combo)
        model_group.setLayout(model_layout)
        layout.addWidget(model_group)
        
        # Initialize UI state
        self.on_provider_changed()
        
        # Connect signals
        self.provider_combo.currentIndexChanged.connect(self.on_provider_changed)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save & Apply")
        save_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px 22px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        cancel_button = QPushButton("Cancel")
        cancel_button.setStyleSheet("padding: 8px 16px;")
        save_button.clicked.connect(self.save_settings)
        cancel_button.clicked.connect(self.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
    def on_provider_changed(self):
        provider_id = self.provider_combo.currentData()
        
        # Switch visible section in stacked widget
        if provider_id == "anthropic":
            self.stacked_widget.setCurrentIndex(0)
            self.creds_group.setTitle("Anthropic Connection")
        elif provider_id == "openai":
            self.stacked_widget.setCurrentIndex(1)
            self.creds_group.setTitle("OpenAI Connection")
        else:
            self.stacked_widget.setCurrentIndex(2)
            self.creds_group.setTitle("Custom Endpoint Connection")
            
        # Update model list for selected provider
        self.model_combo.clear()
        models = self.provider_models.get(provider_id, [])
        for m in models:
            self.model_combo.addItem(m)
            
        current_model = os.getenv(f"{provider_id.upper()}_MODEL") or self.config_manager.get_current_model(provider_id)
        if current_model:
            idx = self.model_combo.findText(current_model)
            if idx >= 0:
                self.model_combo.setCurrentIndex(idx)
            else:
                self.model_combo.setEditText(current_model)
        elif models:
            self.model_combo.setCurrentIndex(0)
        
    def save_settings(self):
        env_path = Path(".env")
        if not env_path.exists():
            env_path.touch()
            
        provider_id = self.provider_combo.currentData()
        model = self.model_combo.currentText().strip()
        
        anthropic_key = self.anthropic_key_input.text().strip()
        anthropic_url = self.anthropic_url_input.text().strip()
        
        openai_key = self.openai_key_input.text().strip()
        openai_url = self.openai_url_input.text().strip()
        
        custom_key = self.custom_key_input.text().strip()
        custom_url = self.custom_url_input.text().strip()
        
        # URL normalizations
        def clean_url(url: str, is_anthropic: bool = False) -> str:
            if not url:
                return ""
            u = url.strip().rstrip("/")
            if is_anthropic:
                if u.endswith("/messages"):
                    u = u[:-len("/messages")].rstrip("/")
            else:
                if u.endswith("/chat/completions"):
                    u = u[:-len("/chat/completions")].rstrip("/")
                elif u.endswith("/completions"):
                    u = u[:-len("/completions")].rstrip("/")
            return u
            
        anthropic_url = clean_url(anthropic_url, is_anthropic=True)
        openai_url = clean_url(openai_url, is_anthropic=False)
        custom_url = clean_url(custom_url, is_anthropic=False)
        
        # Save to .env
        if anthropic_key:
            set_key(env_path, "ANTHROPIC_API_KEY", anthropic_key)
        if anthropic_url:
            set_key(env_path, "ANTHROPIC_BASE_URL", anthropic_url)
        elif os.getenv("ANTHROPIC_BASE_URL"):
            set_key(env_path, "ANTHROPIC_BASE_URL", "")
            
        if openai_key:
            set_key(env_path, "OPENAI_API_KEY", openai_key)
        if openai_url:
            set_key(env_path, "OPENAI_BASE_URL", openai_url)
            
        if custom_key:
            set_key(env_path, "CUSTOM_API_KEY", custom_key)
        if custom_url:
            set_key(env_path, "CUSTOM_BASE_URL", custom_url)
            
        # Determine active key and url
        if provider_id == "anthropic":
            active_key = anthropic_key
            active_url = anthropic_url
        elif provider_id == "openai":
            active_key = openai_key
            active_url = openai_url
        else:
            active_key = custom_key
            active_url = custom_url
            
        if provider_id:
            set_key(env_path, "DEFAULT_PROVIDER", provider_id)
        if model:
            set_key(env_path, f"{provider_id.upper()}_MODEL", model)
            self.config_manager.update_provider_config(provider_id, {"model": model})
            
        # Switch provider dynamically at runtime
        if self.store and provider_id:
            success = self.store.switch_provider(
                provider_id,
                api_key=active_key if active_key else None,
                model=model,
                base_url=active_url if active_url else None
            )
            if success:
                if self.parent() and hasattr(self.parent(), "update_provider_status"):
                    self.parent().update_provider_status()
                QMessageBox.information(self, "Success", f"Active provider switched to {self.provider_combo.currentText()} with model {model}!")
                self.accept()
            else:
                QMessageBox.critical(self, "Error", f"Failed to switch provider: {self.store.error}")
                return
        else:
            self.accept()
