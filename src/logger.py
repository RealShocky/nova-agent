import contextlib
import sys
import logging
from pathlib import Path

class Tee:
    """Tee stream that writes to both the original stream and a log file."""
    def __init__(self, original_stream, log_file):
        self.original_stream = original_stream
        self.log_file = log_file

    def write(self, data):
        with contextlib.suppress(Exception):
            self.original_stream.write(data)
            self.original_stream.flush()

        with contextlib.suppress(Exception):
            self.log_file.write(data)
            self.log_file.flush()

    def flush(self):
        with contextlib.suppress(Exception):
            self.original_stream.flush()
        with contextlib.suppress(Exception):
            self.log_file.flush()

    def isatty(self):
        return getattr(self.original_stream, 'isatty', lambda: False)()


def setup_unified_logging():
    """Setup unified logging that outputs to console and writes to logs.txt."""
    base_dir = Path(__file__).resolve().parent.parent
    log_path = base_dir / "logs.txt"

    # Open log file in append mode. Kept open for the process lifetime because
    # the Tee below holds this reference and mirrors stdout/stderr into it.
    log_file = open(log_path, "a", encoding="utf-8", buffering=1)  # noqa: SIM115

    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Silence noisy third-party loggers so logs.txt stays focused on the app's
    # own INFO/WARNING/ERROR output (comtypes/pyttsx3 SAPI and httpx/httpcore
    # otherwise flood the file with DEBUG chatter).
    noisy = {
        "comtypes": logging.WARNING,
        "pyttsx3": logging.WARNING,
        "speech_recognition": logging.WARNING,
        "httpx": logging.WARNING,
        "httpcore": logging.WARNING,
        "httpcore2": logging.WARNING,
        "openai": logging.WARNING,
        "openai._base_client": logging.WARNING,
        "urllib3": logging.WARNING,
        "PIL": logging.WARNING,
        "anyio": logging.WARNING,
    }
    for name, level in noisy.items():
        logging.getLogger(name).setLevel(level)

    # Remove existing handlers
    for h in list(root_logger.handlers):
        root_logger.removeHandler(h)

    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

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
