"""
Portable deployment and cross-platform utilities.
Handles temp/cache directories, cleanup, and platform-specific operations.
"""

import os
import sys
import atexit
import signal
import tempfile
import shutil
from pathlib import Path
from typing import Optional, List
import logging

logger = logging.getLogger('portable')

class PortableManager:
    """Manages portable deployment, temp files, and cross-platform operations."""
    
    def __init__(self):
        self.temp_dirs_created: List[Path] = []
        self.cache_dir: Optional[Path] = None
        self.temp_dir: Optional[Path] = None
        self._setup_cleanup_handlers()
        
    def _setup_cleanup_handlers(self):
        """Setup cleanup handlers for proper resource management."""
        atexit.register(self.cleanup)
        
        # Setup signal handlers for graceful shutdown
        if hasattr(signal, 'SIGTERM'):
            signal.signal(signal.SIGTERM, self._signal_handler)
        if hasattr(signal, 'SIGINT'):
            signal.signal(signal.SIGINT, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, cleaning up...")
        self.cleanup()
        sys.exit(0)
    
    def get_project_root(self) -> Path:
        """Get the project root directory dynamically."""
        # Try to find project root by looking for known files
        current = Path(__file__).parent
        
        # Walk up the directory tree looking for project markers
        markers = ['setup.py', 'requirements.txt', 'README.md']
        
        while current != current.parent:  # Not at filesystem root
            if any((current / marker).exists() for marker in markers):
                return current
            current = current.parent
        
        # Fallback to current working directory
        return Path.cwd()
    
    def get_temp_directory(self) -> Path:
        """Get optimal temp directory with cross-platform fallbacks."""
        if self.temp_dir and self.temp_dir.exists():
            return self.temp_dir
        
        # Platform-specific preferred locations
        if sys.platform.startswith('win'):
            preferred_dirs = [
                Path("C:/temp"),
                Path(os.environ.get('TEMP', '')),
                Path(tempfile.gettempdir())
            ]
        else:  # Linux, macOS, WSL
            preferred_dirs = [
                Path("/tmp"),
                Path(os.environ.get('TMPDIR', '')),
                Path(tempfile.gettempdir())
            ]
        
        # Find first writable directory
        for temp_dir in preferred_dirs:
            if temp_dir and temp_dir.exists():
                try:
                    # Test write access
                    test_file = temp_dir / f"test_write_{os.getpid()}"
                    test_file.write_text("test")
                    test_file.unlink()
                    self.temp_dir = temp_dir
                    logger.debug(f"Using temp directory: {temp_dir}")
                    return temp_dir
                except (PermissionError, OSError):
                    continue
        
        # Ultimate fallback
        self.temp_dir = Path(tempfile.gettempdir())
        return self.temp_dir
    
    def get_cache_directory(self) -> Path:
        """Get cache directory following XDG standards."""
        if self.cache_dir and self.cache_dir.exists():
            return self.cache_dir
        
        app_name = "filename_manipulator"
        
        if sys.platform.startswith('win'):
            # Windows: Use LOCALAPPDATA
            cache_base = Path(os.environ.get('LOCALAPPDATA', '~/AppData/Local')).expanduser()
        elif sys.platform == 'darwin':
            # macOS: Use ~/Library/Caches
            cache_base = Path("~/Library/Caches").expanduser()
        else:
            # Linux/WSL: Follow XDG Base Directory Specification
            cache_base = Path(os.environ.get('XDG_CACHE_HOME', '~/.cache')).expanduser()
        
        self.cache_dir = cache_base / app_name
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Using cache directory: {self.cache_dir}")
        return self.cache_dir
    
    def create_temp_directory(self, prefix: str = "filename_manipulator_") -> Path:
        """Create a temporary directory with automatic cleanup."""
        temp_base = self.get_temp_directory()
        temp_dir = Path(tempfile.mkdtemp(prefix=prefix, dir=temp_base))
        self.temp_dirs_created.append(temp_dir)
        logger.debug(f"Created temp directory: {temp_dir}")
        return temp_dir
    
    def cleanup_cache(self, max_size_mb: int = 100, max_age_days: int = 7):
        """Clean up cache directory based on size and age limits."""
        cache_dir = self.get_cache_directory()
        if not cache_dir.exists():
            return
        
        import time
        current_time = time.time()
        total_size = 0
        files_by_age = []
        
        # Collect file information
        for file_path in cache_dir.rglob('*'):
            if file_path.is_file():
                try:
                    stat = file_path.stat()
                    age_days = (current_time - stat.st_mtime) / 86400  # seconds to days
                    size_mb = stat.st_size / (1024 * 1024)  # bytes to MB
                    
                    total_size += size_mb
                    files_by_age.append((age_days, size_mb, file_path))
                    
                    # Remove files older than max_age_days
                    if age_days > max_age_days:
                        file_path.unlink()
                        logger.debug(f"Removed old cache file: {file_path}")
                        total_size -= size_mb
                        
                except (OSError, PermissionError):
                    continue
        
        # Remove files if cache is too large (oldest first)
        if total_size > max_size_mb:
            files_by_age.sort(reverse=True)  # Oldest first
            for age_days, size_mb, file_path in files_by_age:
                if total_size <= max_size_mb:
                    break
                try:
                    file_path.unlink()
                    total_size -= size_mb
                    logger.debug(f"Removed cache file for size limit: {file_path}")
                except (OSError, PermissionError):
                    continue
    
    def cleanup(self):
        """Clean up all temporary directories and files."""
        for temp_dir in self.temp_dirs_created:
            if temp_dir.exists():
                try:
                    shutil.rmtree(temp_dir)
                    logger.debug(f"Cleaned up temp directory: {temp_dir}")
                except (OSError, PermissionError) as e:
                    logger.warning(f"Failed to clean up {temp_dir}: {e}")
        
        self.temp_dirs_created.clear()
    
    def get_platform_info(self) -> dict:
        """Get comprehensive platform information."""
        return {
            'platform': sys.platform,
            'os_name': os.name,
            'python_version': sys.version,
            'architecture': os.uname() if hasattr(os, 'uname') else 'unknown',
            'temp_dir': str(self.get_temp_directory()),
            'cache_dir': str(self.get_cache_directory()),
            'project_root': str(self.get_project_root()),
            'is_wsl': self._is_wsl(),
        }
    
    def _is_wsl(self) -> bool:
        """Detect if running under Windows Subsystem for Linux."""
        try:
            with open('/proc/version', 'r') as f:
                return 'microsoft' in f.read().lower()
        except (FileNotFoundError, PermissionError):
            return False

# Global instance for easy access
portable_manager = PortableManager()
