from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                               QComboBox, QLineEdit, QPushButton, QGroupBox, QMessageBox)
from PyQt6.QtCore import Qt
import os
from dotenv import load_dotenv, set_key
from pathlib import Path

from .providers import ProviderManager

class ProviderSettingsDialog(QDialog):
    def __init__(self, parent=None, store=None):
        super().__init__(parent)
        self.store = store
        self.provider_manager = ProviderManager()
        self.setWindowTitle("AI Provider Settings")
        self.setFixedSize(800, 500)  # Made dialog bigger
        
        # Load current settings
        load_dotenv()
        self.anthropic_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.openai_key = os.getenv("OPENAI_API_KEY", "")
        
        # Define available models
        self.provider_models = {
            "anthropic": [
                "claude-3-5-sonnet-20241022"
            ],
            "openai": [
                "gpt-4-1106-preview",
                "gpt-4",
                "gpt-3.5-turbo-1106"
            ]
        }
        
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Provider selection
        provider_group = QGroupBox("Default Provider")
        provider_layout = QVBoxLayout()
        
        provider_label = QLabel("Select AI Provider:")
        self.provider_combo = QComboBox()
        self.provider_combo.addItem("Claude (Anthropic)", "anthropic")
        self.provider_combo.addItem("GPT (OpenAI)", "openai")
            
        # Set current provider
        current_provider = os.getenv("DEFAULT_PROVIDER", "anthropic")
        index = self.provider_combo.findData(current_provider)
        if index >= 0:
            self.provider_combo.setCurrentIndex(index)
            
        provider_layout.addWidget(provider_label)
        provider_layout.addWidget(self.provider_combo)
        provider_group.setLayout(provider_layout)
        layout.addWidget(provider_group)
        
        # API Keys
        keys_group = QGroupBox("API Keys")
        keys_layout = QVBoxLayout()
        
        # Anthropic API Key
        anthropic_layout = QHBoxLayout()
        anthropic_label = QLabel("Anthropic API Key:")
        self.anthropic_key_input = QLineEdit()
        self.anthropic_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.anthropic_key_input.setText(self.anthropic_key)
        anthropic_layout.addWidget(anthropic_label)
        anthropic_layout.addWidget(self.anthropic_key_input)
        keys_layout.addLayout(anthropic_layout)
        
        # OpenAI API Key
        openai_layout = QHBoxLayout()
        openai_label = QLabel("OpenAI API Key:")
        self.openai_key_input = QLineEdit()
        self.openai_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.openai_key_input.setText(self.openai_key)
        openai_layout.addWidget(openai_label)
        openai_layout.addWidget(self.openai_key_input)
        keys_layout.addLayout(openai_layout)
        
        keys_group.setLayout(keys_layout)
        layout.addWidget(keys_group)
        
        # Model selection (will be populated based on provider)
        model_group = QGroupBox("Model Selection")
        model_layout = QVBoxLayout()
        
        model_label = QLabel("Select Model:")
        self.model_combo = QComboBox()
        self.model_combo.setMinimumWidth(300)  # Make dropdown wider
        self.update_model_list()  # Populate models for current provider
        
        model_layout.addWidget(model_label)
        model_layout.addWidget(self.model_combo)
        model_group.setLayout(model_layout)
        layout.addWidget(model_group)
        
        # Connect signals
        self.provider_combo.currentIndexChanged.connect(self.update_model_list)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save")
        cancel_button = QPushButton("Cancel")
        save_button.clicked.connect(self.save_settings)
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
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
                
        # Set current model if exists
        current_model = os.getenv(f"{provider_id.upper()}_MODEL")
        if current_model:
            index = self.model_combo.findText(current_model)
            if index >= 0:
                self.model_combo.setCurrentIndex(index)
        
    def save_settings(self):
        # Get .env file path
        env_path = Path(".env")
        
        # Save API keys
        anthropic_key = self.anthropic_key_input.text()
        openai_key = self.openai_key_input.text()
        if anthropic_key:
            set_key(env_path, "ANTHROPIC_API_KEY", anthropic_key)
        if openai_key:
            set_key(env_path, "OPENAI_API_KEY", openai_key)
            
        # Get selected provider and model
        provider_id = self.provider_combo.currentData()
        model = self.model_combo.currentText()
        
        # Save provider and model selection
        if provider_id:
            set_key(env_path, "DEFAULT_PROVIDER", provider_id)
        if model:
            set_key(env_path, f"{provider_id.upper()}_MODEL", model)
            
        # Switch provider at runtime if store is available
        if self.store and provider_id:
            if self.store.switch_provider(provider_id):
                # Update the main window's provider status
                if self.parent():
                    self.parent().update_provider_status()
                self.accept()
            else:
                # Show error if switch failed
                QMessageBox.critical(self, "Error", 
                    "Failed to switch provider. Please check your API key and try again.")
                return
