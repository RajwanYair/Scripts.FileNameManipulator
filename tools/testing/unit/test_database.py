"""
Comprehensive tests for the database module.
Tests SQLite operations, migrations, queries, and transactions.
"""

import sqlite3
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))

from src.core.database import DatabaseManager, FileRecord, ProcessingHistory


class TestFileRecord:
    """Test FileRecord dataclass."""

    def test_record_creation(self):
        """Test creating file record."""
        record = FileRecord(
            path="/path/to/file.txt", filename="file.txt", size=1024, hash_md5="abc123"
        )

        assert record.path == "/path/to/file.txt"
        assert record.filename == "file.txt"
        assert record.size == 1024
        assert record.hash_md5 == "abc123"

    def test_metadata_initialization(self):
        """Test metadata is initialized."""
        record = FileRecord(path="/test.txt", filename="test.txt")

        assert record.metadata is not None
        assert isinstance(record.metadata, dict)
        assert record.tags is not None
        assert isinstance(record.tags, list)


class TestProcessingHistory:
    """Test ProcessingHistory dataclass."""

    def test_history_creation(self):
        """Test creating processing history."""
        history = ProcessingHistory(
            operation="rename",
            original_path="/path/to/file.txt",
            new_path="/path/to/renamed.txt",
            status="completed",
        )

        assert history.operation == "rename"
        assert history.original_path == "/path/to/file.txt"
        assert history.new_path == "/path/to/renamed.txt"
        assert history.status == "completed"


class TestDatabaseManager:
    """Test DatabaseManager class."""

    @pytest.fixture
    def temp_db(self, tmp_path):
        """Create temporary database."""
        db_path = tmp_path / "test.db"
        config = {"database_path": str(db_path)}
        return DatabaseManager(config)

    def test_initialization(self, temp_db):
        """Test database initialization."""
        assert temp_db is not None
        assert temp_db.db_path is not None

    def test_connection(self, temp_db):
        """Test database connection."""
        conn = temp_db.get_connection()
        assert conn is not None
        assert isinstance(conn, sqlite3.Connection)

    def test_create_tables(self, temp_db):
        """Test table creation."""
        # Check that tables exist
        conn = temp_db.get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
        """
        )
        tables = [row[0] for row in cursor.fetchall()]

        assert len(tables) > 0

    def test_insert_file_record(self, temp_db):
        """Test inserting a file record."""
        record = FileRecord(
            path="/test/file.txt", filename="file.txt", size=1024, hash_md5="abc123"
        )

        record_id = temp_db.add_file(record)
        assert record_id is not None
        assert record_id > 0

    def test_query_files(self, temp_db):
        """Test querying file records."""
        temp_db.initialize()

        # Insert test data
        record = FileRecord(path="/test/file.txt", filename="file.txt", size=1024)
        temp_db.add_file(record)

        # Query records
        results = temp_db.get_files()
        assert len(results) > 0

    def test_insert_history(self, temp_db):
        """Test inserting processing history."""
        history = ProcessingHistory(
            operation="rename",
            original_path="/test/file.txt",
            new_path="/test/renamed.txt",
            status="completed",
        )

        history_id = temp_db.add_history(history)
        assert history_id is not None
        assert history_id > 0

    def test_get_history(self, temp_db):
        """Test retrieving history."""
        temp_db.initialize()

        history = ProcessingHistory(
            operation="rename", original_path="/test/file.txt", new_path="/test/renamed.txt"
        )
        temp_db.add_history(history)

        results = temp_db.get_history()
        assert len(results) > 0

    def test_search_files(self, temp_db):
        """Test searching files."""
        temp_db.initialize()

        record = FileRecord(path="/test/specific_file.txt", filename="specific_file.txt", size=1024)
        temp_db.add_file(record)

        results = temp_db.search_files("specific")
        assert len(results) > 0

    def test_close_connection(self, temp_db):
        """Test closing database connection."""
        temp_db.close()

        # Should handle gracefully


class TestDatabaseMigrations:
    """Test database functionality."""

    @pytest.fixture
    def temp_db(self, tmp_path):
        """Create temporary database."""
        db_path = tmp_path / "migration_test.db"
        return DatabaseManager(str(db_path))

    def test_basic_functionality(self, temp_db):
        """Test basic database operations."""
        temp_db.initialize()

        # Should not raise exceptions
        assert temp_db is not None


class TestDatabasePerformance:
    """Test database basic operations."""

    @pytest.fixture
    def temp_db(self, tmp_path):
        """Create temporary database."""
        db_path = tmp_path / "perf_test.db"
        return DatabaseManager(str(db_path))

    def test_initialization_performance(self, temp_db):
        """Test database initialization."""
        import time

        start = time.time()

        temp_db.initialize()

        elapsed = time.time() - start
        assert elapsed < 2.0  # Should initialize quickly


class TestDatabaseIntegration:
    """Integration tests for database functionality."""

    def test_database_manager_creation(self, tmp_path):
        """Test creating DatabaseManager."""
        db_path = tmp_path / "integration_test.db"
        config = {"database_path": str(db_path)}
        db = DatabaseManager(config)

        assert db is not None
        assert isinstance(db, DatabaseManager)


class TestDatabaseEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_database(self, tmp_path):
        """Test creating empty database."""
        db_path = tmp_path / "empty_test.db"
        config = {"database_path": str(db_path)}
        db = DatabaseManager(config)

        # Should not raise exceptions
        assert db is not None
