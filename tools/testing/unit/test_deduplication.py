"""
Tests for Deduplication Engine
"""

import shutil
import tempfile
from pathlib import Path

import pytest

from src.core.deduplication import (
    DeduplicationEngine,
    FileSignature,
    find_and_report_duplicates,
)


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests"""
    temp = Path(tempfile.mkdtemp())
    yield temp
    shutil.rmtree(temp)


@pytest.fixture
def config():
    """Default configuration for tests"""
    return {
        "dedup_chunk_size": 8192,
        "dedup_use_quick_hash": True,
        "dedup_use_full_hash": True,
        "dedup_use_sha256": False,
        "dedup_max_workers": 2,
        "dedup_min_size": 0,
    }


@pytest.fixture
def sample_files(temp_dir):
    """Create sample files for testing"""
    # Create identical files
    content1 = b"This is test content for duplicate detection"
    for i in range(3):
        (temp_dir / f"duplicate_{i}.txt").write_bytes(content1)

    # Create unique files
    (temp_dir / "unique_1.txt").write_bytes(b"Unique content 1")
    (temp_dir / "unique_2.txt").write_bytes(b"Unique content 2")

    # Create files with same size but different content
    (temp_dir / "same_size_1.txt").write_bytes(b"A" * 100)
    (temp_dir / "same_size_2.txt").write_bytes(b"B" * 100)

    return temp_dir


class TestDeduplicationEngine:

    def test_engine_initialization(self, config):
        """Test engine initializes correctly"""
        engine = DeduplicationEngine(config)
        assert engine.chunk_size == 8192
        assert engine.use_quick_hash == True
        assert engine.use_full_hash == True

    def test_compute_quick_hash(self, temp_dir, config):
        """Test quick hash computation"""
        engine = DeduplicationEngine(config)

        # Create test file
        test_file = temp_dir / "test.txt"
        test_file.write_bytes(b"Test content" * 1000)

        quick_hash = engine.compute_quick_hash(test_file)
        assert quick_hash is not None
        assert len(quick_hash) == 32  # MD5 hash length

    def test_compute_full_hash(self, temp_dir, config):
        """Test full hash computation"""
        engine = DeduplicationEngine(config)

        test_file = temp_dir / "test.txt"
        test_file.write_bytes(b"Test content")

        md5_hash = engine.compute_full_hash(test_file, "md5")
        assert md5_hash is not None
        assert len(md5_hash) == 32

        sha256_hash = engine.compute_full_hash(test_file, "sha256")
        assert sha256_hash is not None
        assert len(sha256_hash) == 64

    def test_generate_signature(self, temp_dir, config):
        """Test file signature generation"""
        engine = DeduplicationEngine(config)

        test_file = temp_dir / "test.txt"
        test_content = b"Test content for signature"
        test_file.write_bytes(test_content)

        sig = engine.generate_signature(test_file)

        assert sig is not None
        assert sig.path == test_file
        assert sig.size == len(test_content)
        assert sig.quick_hash is not None
        assert sig.md5_hash is not None

    def test_find_duplicates_smart(self, sample_files, config):
        """Test smart duplicate detection"""
        engine = DeduplicationEngine(config)

        files = list(sample_files.glob("*.txt"))
        duplicates = engine.find_duplicates(files, strategy="smart")

        # Should find duplicate group
        assert len(duplicates) > 0

        # Find the group with 3 duplicates
        duplicate_group = None
        for hash_val, sigs in duplicates.items():
            if len(sigs) == 3:
                duplicate_group = sigs
                break

        assert duplicate_group is not None
        assert len(duplicate_group) == 3

    def test_find_duplicates_by_size(self, sample_files, config):
        """Test size-based duplicate detection"""
        engine = DeduplicationEngine(config)

        files = list(sample_files.glob("*.txt"))
        duplicates = engine.find_duplicates(files, strategy="size")

        # Should find groups with same size
        assert len(duplicates) > 0

    def test_find_duplicates_quick(self, sample_files, config):
        """Test quick hash duplicate detection"""
        engine = DeduplicationEngine(config)

        files = list(sample_files.glob("*.txt"))
        duplicates = engine.find_duplicates(files, strategy="quick")

        assert len(duplicates) > 0

    def test_find_duplicates_full(self, sample_files, config):
        """Test full hash duplicate detection"""
        engine = DeduplicationEngine(config)

        files = list(sample_files.glob("*.txt"))
        duplicates = engine.find_duplicates(files, strategy="full")

        assert len(duplicates) > 0

    def test_duplicate_stats(self, sample_files, config):
        """Test statistics generation"""
        engine = DeduplicationEngine(config)

        files = list(sample_files.glob("*.txt"))
        duplicates = engine.find_duplicates(files, strategy="smart")

        stats = engine.get_duplicate_stats(duplicates)

        assert "total_duplicate_files" in stats
        assert "unique_file_count" in stats
        assert "wasted_space_bytes" in stats
        assert "wasted_space_mb" in stats
        assert stats["total_duplicate_files"] > 0

    def test_export_duplicates_json(self, sample_files, config, temp_dir):
        """Test exporting duplicates to JSON"""
        engine = DeduplicationEngine(config)

        files = list(sample_files.glob("*.txt"))
        duplicates = engine.find_duplicates(files, strategy="smart")

        export_path = temp_dir / "duplicates.json"
        engine.export_duplicates(duplicates, export_path, "json")

        assert export_path.exists()

        import json

        with open(export_path) as f:
            data = json.load(f)

        assert len(data) > 0

    def test_export_duplicates_csv(self, sample_files, config, temp_dir):
        """Test exporting duplicates to CSV"""
        engine = DeduplicationEngine(config)

        files = list(sample_files.glob("*.txt"))
        duplicates = engine.find_duplicates(files, strategy="smart")

        export_path = temp_dir / "duplicates.csv"
        engine.export_duplicates(duplicates, export_path, "csv")

        assert export_path.exists()

    def test_export_duplicates_txt(self, sample_files, config, temp_dir):
        """Test exporting duplicates to text"""
        engine = DeduplicationEngine(config)

        files = list(sample_files.glob("*.txt"))
        duplicates = engine.find_duplicates(files, strategy="smart")

        export_path = temp_dir / "duplicates.txt"
        engine.export_duplicates(duplicates, export_path, "txt")

        assert export_path.exists()

    def test_cache_functionality(self, temp_dir, config):
        """Test hash caching"""
        engine = DeduplicationEngine(config)

        test_file = temp_dir / "test.txt"
        test_file.write_bytes(b"Test content")

        # First call should compute hash
        sig1 = engine.generate_signature(test_file)

        # Second call should use cache
        sig2 = engine.generate_signature(test_file)

        assert sig1.md5_hash == sig2.md5_hash
        assert len(engine.hash_cache) > 0

    def test_clear_cache(self, config):
        """Test cache clearing"""
        engine = DeduplicationEngine(config)

        # Add something to cache
        engine.hash_cache["test"] = FileSignature(path=Path("test"), size=100)
        assert len(engine.hash_cache) > 0

        # Clear cache
        engine.clear_cache()
        assert len(engine.hash_cache) == 0

    def test_min_file_size_filter(self, temp_dir):
        """Test minimum file size filtering"""
        config = {
            "dedup_chunk_size": 8192,
            "dedup_use_quick_hash": True,
            "dedup_use_full_hash": True,
            "dedup_use_sha256": False,
            "dedup_max_workers": 2,
            "dedup_min_size": 100,  # 100 bytes minimum
        }

        engine = DeduplicationEngine(config)

        # Create small file (should be skipped)
        small_file = temp_dir / "small.txt"
        small_file.write_bytes(b"tiny")

        sig = engine.generate_signature(small_file)
        assert sig is None  # Should be filtered out


class TestFindAndReport:

    def test_find_and_report_duplicates(self, sample_files, config):
        """Test convenience function"""
        result = find_and_report_duplicates(sample_files, config, strategy="smart")

        assert "duplicates" in result
        assert "stats" in result
        assert "engine" in result

        stats = result["stats"]
        assert stats["total_duplicate_files"] > 0
        assert stats["unique_file_count"] > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
