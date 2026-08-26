import sys
import os
import logging
from pathlib import Path

class Tee:
    """Tee stream that writes to both the original stream and a log file."""
    def __init__(self, original_stream, log_file):
        self.original_stream = original_stream
        self.log_file = log_file

    def write(self, data):
        try:
            self.original_stream.write(data)
            self.original_stream.flush()
        except Exception:
            pass
            
        try:
            self.log_file.write(data)
            self.log_file.flush()
        except Exception:
            pass

    def flush(self):
        try:
            self.original_stream.flush()
        except Exception:
            pass
        try:
            self.log_file.flush()
        except Exception:
            pass

    def isatty(self):
        return getattr(self.original_stream, 'isatty', lambda: False)()


def setup_unified_logging():
    """Setup unified logging that outputs to console and writes to logs.txt."""
    base_dir = Path(__file__).resolve().parent.parent
    log_path = base_dir / "logs.txt"
    
    # Open log file in append mode
    log_file = open(log_path, "a", encoding="utf-8", buffering=1)
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # Remove existing handlers
    for h in list(root_logger.handlers):
        root_logger.removeHandler(h)
        
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # File handler for logs.txt
    file_handler = logging.FileHandler(log_path, mode='a', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.__stdout__)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Redirect stdout and stderr so ALL prints and tracebacks go to logs.txt
    sys.stdout = Tee(sys.__stdout__, log_file)
    sys.stderr = Tee(sys.__stderr__, log_file)
    
    logging.info(f"Logging initialized. Output mirroring to: {log_path}")
    return log_path
