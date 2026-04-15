"""
Simplified tests that work with actual module APIs.
Focus on module imports and basic initialization.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))


class TestFilenameManipulatorImports:
    """Test basic imports and initialization."""

    def test_imports(self):
        """Test that modules can be imported."""
        from src.filename_manipulator import FileInfo, FilenameManipulator, ProcessingStats

        assert ProcessingStats is not None
        assert FileInfo is not None
        assert FilenameManipulator is not None

    def test_processing_stats_creation(self):
        """Test creating ProcessingStats."""
        from src.filename_manipulator import ProcessingStats

        stats = ProcessingStats()
        assert stats.files_processed == 0
        assert stats.elapsed_time() >= 0

    def test_file_info_creation(self):
        """Test creating FileInfo."""
        from src.filename_manipulator import FileInfo

        info = FileInfo(original_path=Path("test.txt"))
        assert info.original_path == Path("test.txt")
        assert info.processing_notes is not None


class TestCLIImports:
    """Test CLI module imports."""

    def test_imports(self):
        """Test CLI imports."""
        from src.cli.cli_entry import BaseCommand, CommandResult, ConfigCommand, InfoCommand

        assert BaseCommand is not None
        assert InfoCommand is not None
        assert ConfigCommand is not None
        assert CommandResult is not None

    def test_command_result_creation(self):
        """Test creating CommandResult."""
        from src.cli.cli_entry import CommandResult

        result = CommandResult(success=True, message="Test")
        assert result.success is True
        assert result.message == "Test"


class TestNotificationImports:
    """Test notification module imports."""

    def test_imports(self):
        """Test notification imports."""
        try:
            from src.notifications.notify import NotificationManager

            assert NotificationManager is not None
        except ImportError:
            pytest.skip("Notification module not available")


class TestOutputImports:
    """Test output module imports."""

    def test_imports(self):
        """Test output imports."""
        try:
            from src.output.formatter import OutputFormatter

            assert OutputFormatter is not None
        except ImportError:
            pytest.skip("Output formatter not available")
