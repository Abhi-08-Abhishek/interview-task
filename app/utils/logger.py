import logging
import sys
from logging.handlers import RotatingFileHandler
from colorama import Fore, Style, init as colorama_init

# Initialize colorama for cross-platform color support
colorama_init(autoreset=True)

class ColoredFormatter(logging.Formatter):
    """Custom formatter to add colors to console logs."""
    COLORS = {
        logging.DEBUG: Fore.CYAN,
        logging.INFO: Fore.GREEN,
        logging.WARNING: Fore.YELLOW,
        logging.ERROR: Fore.RED,
        logging.CRITICAL: Fore.RED + Style.BRIGHT,
    }

    def format(self, record):
        color = self.COLORS.get(record.levelno, "")
        if color:
            # Color the level name
            record.levelname = f"{color}{record.levelname}{Style.RESET_ALL}"
            # Color the message if it's an error or warning
            if record.levelno >= logging.WARNING:
                record.msg = f"{color}{record.msg}{Style.RESET_ALL}"
        return super().format(record)

# Root logger setup
logger = logging.getLogger("retail_ai")
logger.setLevel(logging.INFO)

# 1. Console Handler (Standard Error to keep stdout clean for UI)
c_handler = logging.StreamHandler(sys.stderr)
c_handler.setLevel(logging.INFO)
c_format = ColoredFormatter('%(name)s - %(levelname)s - %(message)s')
c_handler.setFormatter(c_format)

# 2. File Handler (Rotating to manage disk space)
f_handler = RotatingFileHandler("app.log", maxBytes=1024*1024, backupCount=3) # 1MB per file
f_handler.setLevel(logging.DEBUG)
f_format = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s')
f_handler.setFormatter(f_format)

# Add handlers safely
if not logger.handlers:
    logger.addHandler(c_handler)
    logger.addHandler(f_handler)

def get_logger(name: str):
    """Return a child logger that inherits settings from the core logger."""
    return logger.getChild(name)
