from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QTextEdit, QPushButton, 
                           QLabel, QComboBox, QHBoxLayout)
from PyQt6.QtCore import Qt

class SystemPromptDialog(QDialog):
    """Dialog for editing the system prompt."""
    
    def __init__(self, parent=None, prompt_manager=None):
        super().__init__(parent)
        self.prompt_manager = prompt_manager
        self.current_provider = "Claude"
        self.setup_ui()
        
    def setup_ui(self):
        """Set up the dialog UI."""
        self.setWindowTitle("Edit System Prompt")
        self.setFixedSize(800, 600)
        
        layout = QVBoxLayout()
        
        # Provider selector
        provider_layout = QHBoxLayout()
        provider_label = QLabel("Select Provider:")
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(["Claude", "GPT"])
        self.provider_combo.currentTextChanged.connect(self.on_provider_changed)
        provider_layout.addWidget(provider_label)
        provider_layout.addWidget(self.provider_combo)
        provider_layout.addStretch()
        layout.addLayout(provider_layout)
        
        # Instructions
        instructions = QLabel(
            "Edit the system prompt below. This will be used to guide the AI's behavior. "
            "Different prompts can be set for Claude and GPT to optimize their performance."
        )
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # Prompt editor
        self.prompt_edit = QTextEdit()
        if self.prompt_manager:
            self.prompt_edit.setText(self.prompt_manager.get_current_prompt(self.current_provider))
        layout.addWidget(self.prompt_edit)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        # Reset button
        reset_button = QPushButton("Reset to Default")
        reset_button.clicked.connect(self.reset_prompt)
        button_layout.addWidget(reset_button)
        
        button_layout.addStretch()
        
        # Save button
        save_button = QPushButton("Save")
        save_button.clicked.connect(self.save_prompt)
        button_layout.addWidget(save_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
    def on_provider_changed(self, provider):
        """Update prompt when provider is changed."""
        self.current_provider = provider
        if self.prompt_manager:
            self.prompt_edit.setText(self.prompt_manager.get_current_prompt(provider))
    
    def reset_prompt(self):
        """Reset to default prompt."""
        if self.prompt_manager:
            self.prompt_manager.reset_to_default()
            self.prompt_edit.setText(self.prompt_manager.get_current_prompt(self.current_provider))
        
    def save_prompt(self):
        """Save the edited prompt."""
        if self.prompt_manager:
            self.prompt_manager.save_prompt(
                self.prompt_edit.toPlainText(), 
                provider=self.current_provider
            )
        self.accept()
