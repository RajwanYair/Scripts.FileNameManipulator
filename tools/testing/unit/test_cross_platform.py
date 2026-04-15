"""
Unit tests for cross-platform utilities.
Tests platform detection, path handling, and environment management.
"""

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.utils.cross_platform import (
    CrossPlatformUtils,
    PlatformInfo,
    get_app_dirs,
    get_platform_info,
    normalize_path,
)


class TestCrossPlatformUtils:
    """Test cases for CrossPlatformUtils class."""

    def setup_method(self):
        """Setup test fixtures."""
        self.utils = CrossPlatformUtils()

    @patch("platform.system")
    @patch("platform.release")
    @patch("platform.machine")
    def test_platform_detection(self, mock_machine, mock_release, mock_system):
        """Test platform detection and analysis."""
        mock_system.return_value = "Linux"
        mock_release.return_value = "5.4.0"
        mock_machine.return_value = "x86_64"

        # Reset cached platform info
        self.utils._platform_info = None

        platform_info = self.utils.platform_info

        assert platform_info.system == "Linux"
        assert platform_info.is_linux is True
        assert platform_info.is_windows is False
        assert platform_info.is_macos is False

    @patch("platform.system", return_value="Windows")
    def test_windows_app_data_dir(self, mock_system):
        """Test Windows application data directory."""
        with patch.dict("os.environ", {"APPDATA": "C:\\Users\\Test\\AppData\\Roaming"}):
            # Reset platform info
            self.utils._platform_info = None

            data_dir = self.utils.get_app_data_dir("testapp", create=False)
            expected = Path("C:\\Users\\Test\\AppData\\Roaming\\testapp")

            assert data_dir == expected

    @patch("platform.system", return_value="Linux")
    def test_linux_app_data_dir(self, mock_system):
        """Test Linux XDG application data directory."""
        with patch("pathlib.Path.home") as mock_home:
            mock_home.return_value = Path("/home/testuser")
            # Reset platform info
            self.utils._platform_info = None

            data_dir = self.utils.get_app_data_dir("testapp", create=False)
            expected = Path("/home/testuser/.local/share/testapp")

            assert data_dir == expected

    @patch("platform.system", return_value="Darwin")
    def test_macos_app_data_dir(self, mock_system):
        """Test macOS application data directory."""
        with patch("pathlib.Path.home") as mock_home:
            mock_home.return_value = Path("/Users/testuser")
            # Reset platform info
            self.utils._platform_info = None

            data_dir = self.utils.get_app_data_dir("testapp", create=False)
            expected = Path("/Users/testuser/Library/Application Support/testapp")

            assert data_dir == expected

    def test_normalize_path(self):
        """Test path normalization."""
        # Test relative path
        relative_path = "relative/path"
        normalized = self.utils.normalize_path(relative_path)
        assert normalized.is_absolute()

        # Test absolute path
        absolute_path = Path.cwd() / "test"
        normalized = self.utils.normalize_path(absolute_path)
        assert normalized.is_absolute()

    def test_temp_file_creation(self):
        """Test temporary file creation and cleanup."""
        temp_file = self.utils.create_temp_file(suffix=".test", prefix="unittest")

        assert temp_file.exists()
        assert temp_file.suffix == ".test"
        assert temp_file.name.startswith("unittest")
        assert temp_file in self.utils._temp_files

    @patch("platform.system", return_value="Windows")
    @patch("ctypes.windll.shell32.IsUserAnAdmin", return_value=1)
    def test_windows_admin_check(self, mock_admin, mock_system):
        """Test Windows admin privilege check."""
        # Reset platform info
        self.utils._platform_info = None

        assert self.utils.is_admin() is True

    @patch("platform.system", return_value="Linux")
    def test_linux_root_check(self, mock_system):
        """Test Linux root privilege check."""
        # Skip test on Windows where os.geteuid doesn't exist
        if not hasattr(os, "geteuid"):
            pytest.skip("os.geteuid not available on Windows")

        with patch("os.geteuid", return_value=0):
            # Reset platform info
            self.utils._platform_info = None

            assert self.utils.is_admin() is True

    def test_get_temp_dir(self):
        """Test temporary directory selection."""
        temp_dir = self.utils.get_temp_dir()

        assert temp_dir.exists()
        assert os.access(temp_dir, os.W_OK)

    def test_environment_variables(self):
        """Test environment variable handling."""
        env_vars = self.utils.get_environment_variables()

        # Should include platform-specific variables
        assert "PLATFORM_SYSTEM" in env_vars
        assert "PLATFORM_ARCHITECTURE" in env_vars
        assert "PYTHON_VERSION" in env_vars

        # Should include original environment
        assert "PATH" in env_vars  # PATH should always exist


class TestConvenienceFunctions:
    """Test cases for module-level convenience functions."""

    def test_get_platform_info(self):
        """Test get_platform_info convenience function."""
        platform_info = get_platform_info()

        assert isinstance(platform_info, PlatformInfo)
        assert platform_info.system in ["Windows", "Linux", "Darwin"]

    def test_normalize_path_function(self):
        """Test normalize_path convenience function."""
        test_path = "test/path"
        normalized = normalize_path(test_path)

        assert isinstance(normalized, Path)
        assert normalized.is_absolute()

    def test_get_app_dirs(self):
        """Test get_app_dirs convenience function."""
        data_dir, config_dir, cache_dir = get_app_dirs("testapp")

        assert isinstance(data_dir, Path)
        assert isinstance(config_dir, Path)
        assert isinstance(cache_dir, Path)

        # All should contain the app name
        assert "testapp" in str(data_dir)
        assert "testapp" in str(config_dir)
        assert "testapp" in str(cache_dir)
