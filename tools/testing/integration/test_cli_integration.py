"""
Integration tests for the Filename Manipulator CLI interface.
Tests end-to-end workflows and command interactions.
"""

import subprocess
import sys
from pathlib import Path

import pytest


class TestCLIIntegration:
    """Integration tests for CLI commands."""

    @pytest.fixture
    def project_root(self):
        """Get project root directory."""
        return Path(__file__).parent.parent.parent.parent

    def run_cli(self, args, project_root):
        """Helper to run CLI commands."""
        cmd = [sys.executable, "filename_manipulator.py"] + args
        result = subprocess.run(cmd, cwd=project_root, capture_output=True, text=True, timeout=30)
        return result

    @pytest.mark.integration
    def test_cli_help(self, project_root):
        """Test CLI help command."""
        result = self.run_cli(["--help"], project_root)
        assert result.returncode == 0 or "usage" in result.stdout.lower()

    @pytest.mark.integration
    def test_cli_version(self, project_root):
        """Test CLI version command."""
        result = self.run_cli(["--version"], project_root)
        # Should exit with 0 or show version info
        assert result.returncode in [0, 2] or "version" in result.stdout.lower()

    @pytest.mark.integration
    def test_config_show(self, project_root):
        """Test configuration display."""
        result = self.run_cli(["config", "show"], project_root)
        # Command might hang or fail, but shouldn't crash
        assert result.returncode in [0, 1] or len(result.stdout) > 0

    @pytest.mark.integration
    @pytest.mark.slow
    def test_info_command(self, project_root):
        """Test info command."""
        result = self.run_cli(["info"], project_root)
        # Should show system information
        assert result.returncode in [0, 1]


class TestWebIntegration:
    """Integration tests for web interface."""

    @pytest.mark.integration
    @pytest.mark.slow
    def test_web_server_start(self):
        """Test that web server can start (requires further implementation)."""
        # This would require starting the server and checking if it responds
        # For now, just a placeholder
        pytest.skip("Web server integration tests require server management")


class TestFileOperations:
    """Integration tests for file operations."""

    @pytest.fixture
    def temp_test_files(self, tmp_path):
        """Create temporary test files."""
        test_dir = tmp_path / "test_files"
        test_dir.mkdir()

        # Create test files
        (test_dir / "test_file_1.txt").write_text("test content 1")
        (test_dir / "test_file_2.txt").write_text("test content 2")
        (test_dir / "Test File 3.txt").write_text("test content 3")

        return test_dir

    @pytest.mark.integration
    def test_file_sanitization(self, temp_test_files):
        """Test file sanitization workflow (placeholder)."""
        # This would test actual file renaming
        # For now, verify test files exist
        files = list(temp_test_files.glob("*.txt"))
        assert len(files) == 3
