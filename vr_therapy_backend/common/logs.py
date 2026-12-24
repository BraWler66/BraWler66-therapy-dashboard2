"""Log files, coloured console output and the live log stream."""

import asyncio
import logging
import logging.handlers
import os
from collections import deque
from datetime import datetime
from typing import Any, Dict, List, Optional

from config import settings


def setup_logging():
    """Configure comprehensive logging system"""
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(settings.LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # Remove existing handlers
    root_logger.handlers = []
    
    # Console handler with colored output
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = ColoredFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        settings.LOG_FILE,
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    
    # Add handlers
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # Add custom handler for live log streaming
    stream_handler = LogStreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(file_formatter)
    root_logger.addHandler(stream_handler)
    
    # Suppress noisy loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    logging.getLogger('aiohttp').setLevel(logging.WARNING)
    
    logging.info("=" * 80)
    logging.info("Logging system initialized")
    logging.info(f"Log file: {settings.LOG_FILE}")
    logging.info(f"Log level: {settings.LOG_LEVEL}")
    logging.info("=" * 80)


class ColoredFormatter(logging.Formatter):
    """Colored log formatter for console output"""
    
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        log_color = self.COLORS.get(record.levelname, self.RESET)
        # Restore the name afterwards: the same record also goes to the log file
        original = record.levelname
        record.levelname = f"{log_color}{original}{self.RESET}"
        try:
            return super().format(record)
        finally:
            record.levelname = original


class LogStreamHandler(logging.Handler):
    """Custom handler for streaming logs to WebSocket clients"""
    
    def emit(self, record):
        try:
            log_entry = {
                'timestamp': datetime.fromtimestamp(record.created).isoformat(),
                'level': record.levelname,
                'logger': record.name,
                'message': record.getMessage(),
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno
            }

            log_stream_manager.publish(log_entry)

        except Exception:
            self.handleError(record)


class LogStreamManager:
    """Keep recent logs and send each new one to every connected client"""
    
    CLIENT_QUEUE_SIZE = 500
    
    def __init__(self, max_logs: int = 1000):
        self.log_buffer = deque(maxlen=max_logs)
        self.clients: Dict[asyncio.Queue, asyncio.AbstractEventLoop] = {}
    
    def publish(self, log_entry: Dict[str, Any]):
        """Record a log entry. Safe to call from any thread."""
        self.log_buffer.append(log_entry)
        for queue, loop in list(self.clients.items()):
            try:
                loop.call_soon_threadsafe(self._offer, queue, log_entry)
            except RuntimeError:  # the client's event loop has closed
                self.clients.pop(queue, None)
    
    @staticmethod
    def _offer(queue: asyncio.Queue, log_entry: Dict[str, Any]):
        if not queue.full():  # a slow client misses entries instead of using up memory
            queue.put_nowait(log_entry)
    
    def subscribe(self) -> asyncio.Queue:
        queue = asyncio.Queue(maxsize=self.CLIENT_QUEUE_SIZE)
        self.clients[queue] = asyncio.get_running_loop()
        return queue
    
    def unsubscribe(self, queue: asyncio.Queue):
        self.clients.pop(queue, None)
    
    async def get_recent_logs(
        self,
        limit: int = 100,
        level: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get recent logs with optional filtering"""
        logs = list(self.log_buffer)
        
        if level:
            logs = [log for log in logs if log['level'] == level]
        
        return logs[-limit:]


log_stream_manager = LogStreamManager()
