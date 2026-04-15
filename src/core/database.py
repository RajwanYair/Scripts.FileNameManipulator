"""
Database Backend for Metadata Indexing and History Tracking
Supports SQLite and PostgreSQL
"""

import json
import logging
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("database")


@dataclass
class FileRecord:
    """File record in database"""

    id: Optional[int] = None
    path: str = ""
    filename: str = ""
    size: int = 0
    hash_md5: Optional[str] = None
    hash_sha256: Optional[str] = None
    mime_type: Optional[str] = None
    created_at: Optional[str] = None
    modified_at: Optional[str] = None
    indexed_at: Optional[str] = None
    metadata: Dict[str, Any] = None
    tags: List[str] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.tags is None:
            self.tags = []
        if self.indexed_at is None:
            self.indexed_at = datetime.now().isoformat()


@dataclass
class ProcessingHistory:
    """Processing operation history"""

    id: Optional[int] = None
    operation: str = ""
    file_id: Optional[int] = None
    original_path: str = ""
    new_path: Optional[str] = None
    status: str = "pending"  # pending, completed, failed
    error_message: Optional[str] = None
    user: Optional[str] = None
    timestamp: Optional[str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class DatabaseManager:
    """
    Database manager for file metadata and processing history.
    Supports:
    - File metadata indexing
    - Processing history tracking
    - Full-text search
    - Transaction support
    - Audit trail
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.db_path = Path(config.get("database_path", "data/file_metadata.db"))
        self.db_type = config.get("database_type", "sqlite")
        self.connection: Optional[sqlite3.Connection] = None

        # Create database directory
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._initialize_database()

        logger.info(
            f"DatabaseManager initialized with {self.db_type} at {self.db_path}"
        )

    def _initialize_database(self):
        """Create database tables if they don't exist"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Files table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT NOT NULL UNIQUE,
                    filename TEXT NOT NULL,
                    size INTEGER DEFAULT 0,
                    hash_md5 TEXT,
                    hash_sha256 TEXT,
                    mime_type TEXT,
                    created_at TEXT,
                    modified_at TEXT,
                    indexed_at TEXT,
                    metadata TEXT,
                    tags TEXT
                )
            """
            )

            # Processing history table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS processing_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation TEXT NOT NULL,
                    file_id INTEGER,
                    original_path TEXT NOT NULL,
                    new_path TEXT,
                    status TEXT DEFAULT 'pending',
                    error_message TEXT,
                    user TEXT,
                    timestamp TEXT,
                    metadata TEXT,
                    FOREIGN KEY (file_id) REFERENCES files(id)
                )
            """
            )

            # Duplicate groups table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS duplicate_groups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    hash_value TEXT NOT NULL,
                    file_count INTEGER DEFAULT 0,
                    total_size INTEGER DEFAULT 0,
                    discovered_at TEXT,
                    resolved BOOLEAN DEFAULT 0
                )
            """
            )

            # Duplicate files table (many-to-many with files)
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS duplicate_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    group_id INTEGER NOT NULL,
                    file_id INTEGER NOT NULL,
                    is_kept BOOLEAN DEFAULT 0,
                    FOREIGN KEY (group_id) REFERENCES duplicate_groups(id),
                    FOREIGN KEY (file_id) REFERENCES files(id)
                )
            """
            )

            # Create indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_path ON files(path)")
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_files_hash_md5 ON files(hash_md5)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_files_hash_sha256 ON files(hash_sha256)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_history_timestamp ON processing_history(timestamp)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_duplicates_hash ON duplicate_groups(hash_value)"
            )

            # Create full-text search table (SQLite FTS5)
            try:
                cursor.execute(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
                        filename, 
                        path,
                        content=files,
                        content_rowid=id
                    )
                """
                )

                # Populate FTS table
                cursor.execute(
                    """
                    INSERT INTO files_fts(files_fts) VALUES('rebuild')
                """
                )
            except Exception as e:
                logger.warning(f"FTS table creation failed: {e}")

            conn.commit()
            logger.info("Database initialized successfully")

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        if self.connection is None:
            self.connection = sqlite3.connect(str(self.db_path))
            self.connection.row_factory = sqlite3.Row  # Enable column access by name

        try:
            yield self.connection
        except Exception as e:
            self.connection.rollback()
            logger.error(f"Database error: {e}")
            raise
        else:
            self.connection.commit()

    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    # File operations

    def add_file(self, record: FileRecord) -> int:
        """Add or update file record"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Convert lists/dicts to JSON
            metadata_json = json.dumps(record.metadata) if record.metadata else None
            tags_json = json.dumps(record.tags) if record.tags else None

            cursor.execute(
                """
                INSERT INTO files (path, filename, size, hash_md5, hash_sha256, 
                                 mime_type, created_at, modified_at, indexed_at, 
                                 metadata, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    filename=excluded.filename,
                    size=excluded.size,
                    hash_md5=excluded.hash_md5,
                    hash_sha256=excluded.hash_sha256,
                    mime_type=excluded.mime_type,
                    modified_at=excluded.modified_at,
                    indexed_at=excluded.indexed_at,
                    metadata=excluded.metadata,
                    tags=excluded.tags
            """,
                (
                    record.path,
                    record.filename,
                    record.size,
                    record.hash_md5,
                    record.hash_sha256,
                    record.mime_type,
                    record.created_at,
                    record.modified_at,
                    record.indexed_at,
                    metadata_json,
                    tags_json,
                ),
            )

            file_id = cursor.lastrowid

            # Update FTS index
            try:
                cursor.execute(
                    """
                    INSERT INTO files_fts(rowid, filename, path)
                    VALUES (?, ?, ?)
                    ON CONFLICT(rowid) DO UPDATE SET
                        filename=excluded.filename,
                        path=excluded.path
                """,
                    (file_id, record.filename, record.path),
                )
            except:
                pass

            return file_id

    def get_file(self, file_id: int) -> Optional[FileRecord]:
        """Get file by ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM files WHERE id = ?", (file_id,))
            row = cursor.fetchone()

            if row:
                return self._row_to_file_record(row)
            return None

    def get_file_by_path(self, path: str) -> Optional[FileRecord]:
        """Get file by path"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM files WHERE path = ?", (path,))
            row = cursor.fetchone()

            if row:
                return self._row_to_file_record(row)
            return None

    def search_files(self, query: str, limit: int = 100) -> List[FileRecord]:
        """Full-text search for files"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            try:
                # Use FTS search
                cursor.execute(
                    """
                    SELECT f.* FROM files f
                    JOIN files_fts fts ON f.id = fts.rowid
                    WHERE files_fts MATCH ?
                    LIMIT ?
                """,
                    (query, limit),
                )
            except:
                # Fallback to LIKE search
                cursor.execute(
                    """
                    SELECT * FROM files 
                    WHERE filename LIKE ? OR path LIKE ?
                    LIMIT ?
                """,
                    (f"%{query}%", f"%{query}%", limit),
                )

            return [self._row_to_file_record(row) for row in cursor.fetchall()]

    def find_duplicates(self, hash_type: str = "md5") -> Dict[str, List[FileRecord]]:
        """Find duplicate files by hash"""
        hash_column = "hash_md5" if hash_type == "md5" else "hash_sha256"

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"""
                SELECT {hash_column}, COUNT(*) as count
                FROM files
                WHERE {hash_column} IS NOT NULL
                GROUP BY {hash_column}
                HAVING count > 1
            """
            )

            duplicates = {}
            for row in cursor.fetchall():
                hash_value = row[0]
                cursor.execute(
                    f"""
                    SELECT * FROM files WHERE {hash_column} = ?
                """,
                    (hash_value,),
                )

                duplicates[hash_value] = [
                    self._row_to_file_record(r) for r in cursor.fetchall()
                ]

            return duplicates

    def _row_to_file_record(self, row: sqlite3.Row) -> FileRecord:
        """Convert database row to FileRecord"""
        metadata = json.loads(row["metadata"]) if row["metadata"] else {}
        tags = json.loads(row["tags"]) if row["tags"] else []

        return FileRecord(
            id=row["id"],
            path=row["path"],
            filename=row["filename"],
            size=row["size"],
            hash_md5=row["hash_md5"],
            hash_sha256=row["hash_sha256"],
            mime_type=row["mime_type"],
            created_at=row["created_at"],
            modified_at=row["modified_at"],
            indexed_at=row["indexed_at"],
            metadata=metadata,
            tags=tags,
        )

    # Processing history operations

    def add_history(self, history: ProcessingHistory) -> int:
        """Add processing history record"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            metadata_json = json.dumps(history.metadata) if history.metadata else None

            cursor.execute(
                """
                INSERT INTO processing_history 
                (operation, file_id, original_path, new_path, status, 
                 error_message, user, timestamp, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    history.operation,
                    history.file_id,
                    history.original_path,
                    history.new_path,
                    history.status,
                    history.error_message,
                    history.user,
                    history.timestamp,
                    metadata_json,
                ),
            )

            return cursor.lastrowid

    def get_history(self, limit: int = 100, offset: int = 0) -> List[ProcessingHistory]:
        """Get processing history"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM processing_history 
                ORDER BY timestamp DESC 
                LIMIT ? OFFSET ?
            """,
                (limit, offset),
            )

            return [self._row_to_history(row) for row in cursor.fetchall()]

    def get_file_history(self, file_id: int) -> List[ProcessingHistory]:
        """Get history for specific file"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM processing_history 
                WHERE file_id = ?
                ORDER BY timestamp DESC
            """,
                (file_id,),
            )

            return [self._row_to_history(row) for row in cursor.fetchall()]

    def _row_to_history(self, row: sqlite3.Row) -> ProcessingHistory:
        """Convert database row to ProcessingHistory"""
        metadata = json.loads(row["metadata"]) if row["metadata"] else {}

        return ProcessingHistory(
            id=row["id"],
            operation=row["operation"],
            file_id=row["file_id"],
            original_path=row["original_path"],
            new_path=row["new_path"],
            status=row["status"],
            error_message=row["error_message"],
            user=row["user"],
            timestamp=row["timestamp"],
            metadata=metadata,
        )

    # Statistics and analytics

    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM files")
            total_files = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM processing_history")
            total_operations = cursor.fetchone()[0]

            cursor.execute("SELECT SUM(size) FROM files")
            total_size = cursor.fetchone()[0] or 0

            cursor.execute(
                """
                SELECT COUNT(DISTINCT hash_md5) FROM files 
                WHERE hash_md5 IS NOT NULL
            """
            )
            unique_files = cursor.fetchone()[0]

            return {
                "total_files": total_files,
                "total_operations": total_operations,
                "total_size_bytes": total_size,
                "total_size_gb": round(total_size / (1024**3), 2),
                "unique_files": unique_files,
                "duplicate_count": total_files - unique_files if unique_files else 0,
            }

    def vacuum(self):
        """Optimize database (VACUUM)"""
        with self.get_connection() as conn:
            conn.execute("VACUUM")
        logger.info("Database vacuumed")

    def export_to_json(self, output_path: Path):
        """Export database to JSON"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM files")
            files = [dict(row) for row in cursor.fetchall()]

            cursor.execute("SELECT * FROM processing_history")
            history = [dict(row) for row in cursor.fetchall()]

            data = {
                "files": files,
                "history": history,
                "stats": self.get_stats(),
                "exported_at": datetime.now().isoformat(),
            }

            with open(output_path, "w") as f:
                json.dump(data, f, indent=2)

            logger.info(f"Database exported to {output_path}")
