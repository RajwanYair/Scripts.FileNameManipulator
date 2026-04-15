"""
Cross-platform compatibility utilities following universal framework principles.
Handles platform detection, path management, and environment-specific optimizations.
"""
import os
import sys
import platform
import tempfile
import signal
import atexit
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
import logging


@dataclass
class PlatformInfo:
    """Comprehensive platform information"""
    system: str  # Windows, Linux, Darwin
    release: str
    version: str
    machine: str  # x86_64, ARM64, etc.
    processor: str
    is_windows: bool
    is_linux: bool
    is_macos: bool
    is_wsl: bool
    is_docker: bool
    is_vm: bool
    python_version: str
    architecture: str  # 32bit, 64bit


class CrossPlatformUtils:
    """
    Cross-platform utilities with environment detection and adaptation.
    Follows universal framework principles for maximum compatibility.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._platform_info = None
        self._temp_files = []
        self._cleanup_registered = False
        
        # Register cleanup handlers
        self._register_cleanup_handlers()
        
    @property
    def platform_info(self) -> PlatformInfo:
        """Get comprehensive platform information."""
        if self._platform_info is None:
            self._platform_info = self._detect_platform()
        return self._platform_info
        
    def _detect_platform(self) -> PlatformInfo:
        """Detect and analyze the current platform environment."""
        system = platform.system()
        release = platform.release()
        version = platform.version()
        machine = platform.machine()
        processor = platform.processor()
        
        is_windows = system == "Windows"
        is_linux = system == "Linux"
        is_macos = system == "Darwin"
        
        # Detect WSL (Windows Subsystem for Linux)
        is_wsl = is_linux and "microsoft" in platform.uname().release.lower()
        
        # Detect Docker environment
        is_docker = (
            os.path.exists("/.dockerenv") or
            os.path.exists("/proc/self/cgroup") and
            any("docker" in line for line in open("/proc/self/cgroup", "r", errors="ignore"))
        )
        
        # Detect VM environment (basic detection)
        is_vm = (
            "vmware" in processor.lower() or
            "virtualbox" in processor.lower() or
            is_wsl or is_docker
        )
        
        python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        architecture = "64bit" if sys.maxsize > 2**32 else "32bit"
        
        return PlatformInfo(
            system=system,
            release=release,
            version=version,
            machine=machine,
            processor=processor,
            is_windows=is_windows,
            is_linux=is_linux,
            is_macos=is_macos,
            is_wsl=is_wsl,
            is_docker=is_docker,
            is_vm=is_vm,
            python_version=python_version,
            architecture=architecture
        )
        
    def get_app_data_dir(self, app_name: str, create: bool = True) -> Path:
        """
        Get platform-appropriate application data directory.
        Follows XDG specifications on Linux, proper Windows paths.
        """
        platform_info = self.platform_info
        
        if platform_info.is_windows:
            # Windows: Use APPDATA or LOCALAPPDATA
            app_data = os.getenv("APPDATA", os.path.expanduser("~/AppData/Roaming"))
            data_dir = Path(app_data) / app_name
        elif platform_info.is_macos:
            # macOS: Use Application Support
            data_dir = Path.home() / "Library" / "Application Support" / app_name
        else:
            # Linux/Unix: Follow XDG Base Directory Specification
            xdg_data_home = os.getenv("XDG_DATA_HOME", Path.home() / ".local" / "share")
            data_dir = Path(xdg_data_home) / app_name
            
        if create:
            data_dir.mkdir(parents=True, exist_ok=True)
            
        return data_dir
        
    def get_config_dir(self, app_name: str, create: bool = True) -> Path:
        """
        Get platform-appropriate configuration directory.
        """
        platform_info = self.platform_info
        
        if platform_info.is_windows:
            # Windows: Use APPDATA
            app_data = os.getenv("APPDATA", os.path.expanduser("~/AppData/Roaming"))
            config_dir = Path(app_data) / app_name
        elif platform_info.is_macos:
            # macOS: Use Application Support
            config_dir = Path.home() / "Library" / "Application Support" / app_name
        else:
            # Linux/Unix: Follow XDG Base Directory Specification
            xdg_config_home = os.getenv("XDG_CONFIG_HOME", Path.home() / ".config")
            config_dir = Path(xdg_config_home) / app_name
            
        if create:
            config_dir.mkdir(parents=True, exist_ok=True)
            
        return config_dir
        
    def get_cache_dir(self, app_name: str, create: bool = True) -> Path:
        """
        Get platform-appropriate cache directory.
        """
        platform_info = self.platform_info
        
        if platform_info.is_windows:
            # Windows: Use LOCALAPPDATA or temp
            local_app_data = os.getenv("LOCALAPPDATA", os.path.expanduser("~/AppData/Local"))
            cache_dir = Path(local_app_data) / app_name / "Cache"
        elif platform_info.is_macos:
            # macOS: Use Caches
            cache_dir = Path.home() / "Library" / "Caches" / app_name
        else:
            # Linux/Unix: Follow XDG Base Directory Specification
            xdg_cache_home = os.getenv("XDG_CACHE_HOME", Path.home() / ".cache")
            cache_dir = Path(xdg_cache_home) / app_name
            
        if create:
            cache_dir.mkdir(parents=True, exist_ok=True)
            
        return cache_dir
        
    def get_temp_dir(self, create: bool = True) -> Path:
        """
        Get appropriate temporary directory with fallbacks.
        """
        # Try multiple temp directory options with fallbacks
        temp_options = [
            os.getenv("TMPDIR"),
            os.getenv("TEMP"),
            os.getenv("TMP"),
            tempfile.gettempdir(),
            "/tmp",  # Unix fallback
            "C:\\Temp",  # Windows fallback
            str(Path.home() / "tmp"),  # User home fallback
        ]
        
        for temp_path in temp_options:
            if temp_path:
                temp_dir = Path(temp_path)
                try:
                    if create:
                        temp_dir.mkdir(parents=True, exist_ok=True)
                    if temp_dir.exists() and os.access(temp_dir, os.W_OK):
                        return temp_dir
                except (OSError, PermissionError):
                    continue
                    
        # Last resort: current directory
        return Path.cwd()
        
    def create_temp_file(self, suffix: str = "", prefix: str = "tmp", 
                        dir: Optional[Path] = None, text: bool = True) -> Path:
        """
        Create a temporary file with automatic cleanup.
        """
        if dir is None:
            dir = self.get_temp_dir()
            
        fd, temp_path = tempfile.mkstemp(
            suffix=suffix, prefix=prefix, dir=str(dir), text=text
        )
        os.close(fd)  # Close the file descriptor
        
        temp_file = Path(temp_path)
        self._temp_files.append(temp_file)
        
        return temp_file
        
    def normalize_path(self, path: str | Path) -> Path:
        """
        Normalize path for cross-platform compatibility.
        """
        path = Path(path)
        
        # Resolve relative paths
        if not path.is_absolute():
            path = Path.cwd() / path
            
        # Normalize path separators and resolve symlinks
        try:
            return path.resolve()
        except (OSError, RuntimeError):
            # Fallback if resolve fails
            return path.absolute()
            
    def is_admin(self) -> bool:
        """
        Check if running with administrative privileges.
        """
        try:
            if self.platform_info.is_windows:
                import ctypes
                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            else:
                return os.geteuid() == 0
        except Exception:
            return False
            
    def get_available_shells(self) -> List[str]:
        """
        Get list of available shells on the system.
        """
        platform_info = self.platform_info
        shells = []
        
        if platform_info.is_windows:
            # Windows shells
            possible_shells = [
                "powershell.exe",
                "pwsh.exe",  # PowerShell Core
                "cmd.exe",
                "wsl.exe"
            ]
            for shell in possible_shells:
                if self._command_exists(shell):
                    shells.append(shell)
        else:
            # Unix-like shells
            possible_shells = [
                "/bin/bash",
                "/bin/zsh", 
                "/bin/fish",
                "/bin/sh",
                "/usr/bin/bash",
                "/usr/bin/zsh"
            ]
            for shell in possible_shells:
                if Path(shell).exists():
                    shells.append(shell)
                    
        return shells
        
    def _command_exists(self, command: str) -> bool:
        """Check if a command exists in PATH."""
        try:
            if self.platform_info.is_windows:
                # Use 'where' command on Windows
                result = os.system(f'where "{command}" >nul 2>&1')
                return result == 0
            else:
                # Use 'which' command on Unix-like systems
                result = os.system(f'which "{command}" >/dev/null 2>&1')
                return result == 0
        except Exception:
            return False
            
    def get_environment_variables(self) -> Dict[str, str]:
        """
        Get environment variables with platform-specific handling.
        """
        env_vars = dict(os.environ)
        
        # Add platform-specific information
        platform_info = self.platform_info
        env_vars.update({
            "PLATFORM_SYSTEM": platform_info.system,
            "PLATFORM_IS_WINDOWS": str(platform_info.is_windows),
            "PLATFORM_IS_LINUX": str(platform_info.is_linux),
            "PLATFORM_IS_MACOS": str(platform_info.is_macos),
            "PLATFORM_IS_WSL": str(platform_info.is_wsl),
            "PLATFORM_IS_DOCKER": str(platform_info.is_docker),
            "PLATFORM_ARCHITECTURE": platform_info.architecture,
            "PYTHON_VERSION": platform_info.python_version,
        })
        
        return env_vars
        
    def _register_cleanup_handlers(self):
        """Register cleanup handlers for temporary files."""
        if self._cleanup_registered:
            return
            
        def cleanup():
            self._cleanup_temp_files()
            
        # Register cleanup for normal exit
        atexit.register(cleanup)
        
        # Register cleanup for signals (if supported)
        if hasattr(signal, 'SIGTERM'):
            signal.signal(signal.SIGTERM, lambda s, f: cleanup())
        if hasattr(signal, 'SIGINT'):
            signal.signal(signal.SIGINT, lambda s, f: cleanup())
            
        self._cleanup_registered = True
        
    def _cleanup_temp_files(self):
        """Clean up temporary files created by this instance."""
        for temp_file in self._temp_files:
            try:
                if temp_file.exists():
                    temp_file.unlink()
            except Exception as e:
                self.logger.debug(f"Failed to cleanup temp file {temp_file}: {e}")
        self._temp_files.clear()


# Global cross-platform utilities instance
cross_platform = CrossPlatformUtils()


def get_platform_info() -> PlatformInfo:
    """Convenience function to get platform information."""
    return cross_platform.platform_info


def normalize_path(path: str | Path) -> Path:
    """Convenience function to normalize paths."""
    return cross_platform.normalize_path(path)


def get_app_dirs(app_name: str) -> Tuple[Path, Path, Path]:
    """
    Convenience function to get all app directories.
    Returns: (data_dir, config_dir, cache_dir)
    """
    return (
        cross_platform.get_app_data_dir(app_name),
        cross_platform.get_config_dir(app_name), 
        cross_platform.get_cache_dir(app_name)
    )