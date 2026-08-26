from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                               QComboBox, QLineEdit, QPushButton, QGroupBox, QMessageBox, QTabWidget, QWidget)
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
        self.setWindowTitle("AI Provider & Custom Endpoint Settings")
        self.setMinimumSize(600, 520)
        
        # Load current settings from .env
        load_dotenv(override=True)
        self.anthropic_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.anthropic_url = os.getenv("ANTHROPIC_BASE_URL", "")
        
        self.openai_key = os.getenv("OPENAI_API_KEY", "")
        self.openai_url = os.getenv("OPENAI_BASE_URL", "")
        
        self.custom_key = os.getenv("CUSTOM_API_KEY", "")
        self.custom_url = os.getenv("CUSTOM_BASE_URL", "http://localhost:11434/v1")
        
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
                "deepseek-chat",
                "deepseek-reasoner",
                "llama3.3:70b",
                "qwen-2.5-coder-32b",
                "mistral-large-latest",
                "gemini-2.0-flash",
                "gpt-5.6-sol",
                "claude-sonnet-5"
            ]
        }
        
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Provider selection
        provider_group = QGroupBox("Active AI Provider")
        provider_layout = QVBoxLayout()
        
        provider_label = QLabel("Choose Active Provider:")
        provider_label.setStyleSheet("font-weight: bold; color: #4CAF50;")
        self.provider_combo = QComboBox()
        self.provider_combo.addItem("Claude (Anthropic)", "anthropic")
        self.provider_combo.addItem("OpenAI (GPT / o-series)", "openai")
        self.provider_combo.addItem("Custom Endpoint (OpenAI-Compatible / Ollama / OpenRouter / vLLM)", "custom")
            
        current_provider = os.getenv("DEFAULT_PROVIDER", "anthropic")
        index = self.provider_combo.findData(current_provider)
        if index >= 0:
            self.provider_combo.setCurrentIndex(index)
            
        provider_layout.addWidget(provider_label)
        provider_layout.addWidget(self.provider_combo)
        provider_group.setLayout(provider_layout)
        layout.addWidget(provider_group)
        
        # Model selection (Editable dropdown)
        model_group = QGroupBox("Model Configuration")
        model_layout = QVBoxLayout()
        
        model_label = QLabel("Select or Type Custom Model Name:")
        model_label.setStyleSheet("font-weight: bold;")
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)  # Allows entering any custom model name!
        self.model_combo.setPlaceholderText("Select or enter model ID (e.g. claude-3-7-sonnet, gpt-4o, deepseek-chat)")
        
        model_layout.addWidget(model_label)
        model_layout.addWidget(self.model_combo)
        model_group.setLayout(model_layout)
        layout.addWidget(model_group)
        
        # Endpoints & API Keys Configuration Tab / Box
        creds_group = QGroupBox("Endpoints & API Keys")
        creds_layout = QVBoxLayout()
        creds_layout.setSpacing(10)
        
        # Anthropic Section
        anthropic_header = QLabel("Anthropic Claude Settings:")
        anthropic_header.setStyleSheet("font-weight: bold; color: #d97706;")
        creds_layout.addWidget(anthropic_header)
        
        anthropic_key_layout = QHBoxLayout()
        anthropic_key_label = QLabel("API Key:")
        anthropic_key_label.setFixedWidth(85)
        self.anthropic_key_input = QLineEdit()
        self.anthropic_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.anthropic_key_input.setText(self.anthropic_key)
        self.anthropic_key_input.setPlaceholderText("sk-ant-...")
        anthropic_key_layout.addWidget(anthropic_key_label)
        anthropic_key_layout.addWidget(self.anthropic_key_input)
        creds_layout.addLayout(anthropic_key_layout)
        
        anthropic_url_layout = QHBoxLayout()
        anthropic_url_label = QLabel("Base URL:")
        anthropic_url_label.setFixedWidth(85)
        self.anthropic_url_input = QLineEdit()
        self.anthropic_url_input.setText(self.anthropic_url)
        self.anthropic_url_input.setPlaceholderText("Default: https://api.anthropic.com (optional)")
        anthropic_url_layout.addWidget(anthropic_url_label)
        anthropic_url_layout.addWidget(self.anthropic_url_input)
        creds_layout.addLayout(anthropic_url_layout)
        
        # OpenAI & Custom Section
        openai_header = QLabel("OpenAI / Custom Endpoint Settings:")
        openai_header.setStyleSheet("font-weight: bold; color: #2563eb; margin-top: 8px;")
        creds_layout.addWidget(openai_header)
        
        openai_key_layout = QHBoxLayout()
        openai_key_label = QLabel("API Key:")
        openai_key_label.setFixedWidth(85)
        self.openai_key_input = QLineEdit()
        self.openai_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.openai_key_input.setText(self.openai_key or self.custom_key)
        self.openai_key_input.setPlaceholderText("sk-... (optional for local Ollama/LMStudio)")
        openai_key_layout.addWidget(openai_key_label)
        openai_key_layout.addWidget(self.openai_key_input)
        creds_layout.addLayout(openai_key_layout)
        
        openai_url_layout = QHBoxLayout()
        openai_url_label = QLabel("Base URL:")
        openai_url_label.setFixedWidth(85)
        self.openai_url_input = QLineEdit()
        self.openai_url_input.setText(self.openai_url or self.custom_url)
        self.openai_url_input.setPlaceholderText("e.g. http://localhost:11434/v1 or https://openrouter.ai/api/v1")
        openai_url_layout.addWidget(openai_url_label)
        openai_url_layout.addWidget(self.openai_url_input)
        creds_layout.addLayout(openai_url_layout)
        
        creds_group.setLayout(creds_layout)
        layout.addWidget(creds_group)
        
        # Initialize model list
        self.update_model_list()
        
        # Connect signals
        self.provider_combo.currentIndexChanged.connect(self.update_model_list)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save & Apply")
        save_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px 20px;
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
        
    def update_model_list(self):
        self.model_combo.clear()
        provider_id = self.provider_combo.currentData()
        if not provider_id:
            return
            
        # Add models for selected provider
        models = self.provider_models.get(provider_id, [])
        for model in models:
            self.model_combo.addItem(model)
                
        # Set current model if exists in env or config
        current_model = os.getenv(f"{provider_id.upper()}_MODEL") or self.config_manager.get_current_model(provider_id)
        if current_model:
            index = self.model_combo.findText(current_model)
            if index >= 0:
                self.model_combo.setCurrentIndex(index)
            else:
                self.model_combo.setEditText(current_model)
        elif models:
            self.model_combo.setCurrentIndex(0)
            
        # Update placeholder or helper based on provider
        if provider_id == "custom":
            if not self.openai_url_input.text():
                self.openai_url_input.setText("http://localhost:11434/v1")
        
    def save_settings(self):
        env_path = Path(".env")
        if not env_path.exists():
            env_path.touch()
            
        # Save Keys and URLs
        anthropic_key = self.anthropic_key_input.text().strip()
        anthropic_url = self.anthropic_url_input.text().strip()
        openai_key = self.openai_key_input.text().strip()
        openai_url = self.openai_url_input.text().strip()
        
        if anthropic_url:
            anthropic_url = anthropic_url.rstrip("/")
            if anthropic_url.endswith("/messages"):
                anthropic_url = anthropic_url[:-len("/messages")]
            anthropic_url = anthropic_url.rstrip("/")
            
        if openai_url:
            openai_url = openai_url.rstrip("/")
            if openai_url.endswith("/chat/completions"):
                openai_url = openai_url[:-len("/chat/completions")]
            elif openai_url.endswith("/completions"):
                openai_url = openai_url[:-len("/completions")]
            openai_url = openai_url.rstrip("/")
            
        if anthropic_key:
            set_key(env_path, "ANTHROPIC_API_KEY", anthropic_key)
        if anthropic_url:
            set_key(env_path, "ANTHROPIC_BASE_URL", anthropic_url)
        elif os.getenv("ANTHROPIC_BASE_URL"):
            set_key(env_path, "ANTHROPIC_BASE_URL", "")
            
        if openai_key:
            set_key(env_path, "OPENAI_API_KEY", openai_key)
            set_key(env_path, "CUSTOM_API_KEY", openai_key)
        if openai_url:
            set_key(env_path, "OPENAI_BASE_URL", openai_url)
            set_key(env_path, "CUSTOM_BASE_URL", openai_url)
            
        # Get selected provider and model
        provider_id = self.provider_combo.currentData()
        model = self.model_combo.currentText().strip()
        
        if provider_id:
            set_key(env_path, "DEFAULT_PROVIDER", provider_id)
        if model:
            set_key(env_path, f"{provider_id.upper()}_MODEL", model)
            self.config_manager.update_provider_config(provider_id, {"model": model})
            
        # Determine base_url for the active provider
        active_url = anthropic_url if provider_id == "anthropic" else openai_url
        active_key = anthropic_key if provider_id == "anthropic" else openai_key
        
        # Switch provider dynamically at runtime
        if self.store and provider_id:
            success = self.store.switch_provider(
                provider_id,
                model=model,
                base_url=active_url if active_url else None
            )
            if success:
                if self.parent() and hasattr(self.parent(), "update_provider_status"):
                    self.parent().update_provider_status()
                QMessageBox.information(self, "Success", f"Active provider switched to {provider_id} ({model}) successfully!")
                self.accept()
            else:
                QMessageBox.critical(self, "Error", f"Failed to switch provider: {self.store.error}")
                return
        else:
            self.accept()
