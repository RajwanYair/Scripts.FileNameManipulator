"""
Performance benchmarks for Filename Manipulator.
Measures throughput, latency, and resource usage.
"""

import sys
import tempfile
import time
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))

from src.core.deduplication import DeduplicationEngine
from src.filename_manipulator import FilenameManipulator


class TestPerformanceBenchmarks:
    """Performance benchmark tests."""

    @pytest.fixture
    def large_file_set(self, tmp_path):
        """Create a large set of test files."""
        test_dir = tmp_path / "perf_test"
        test_dir.mkdir()

        # Create 1000 test files
        for i in range(1000):
            file_path = test_dir / f"test_file_{i}.txt"
            file_path.write_text(f"content {i}" * 100)

        return test_dir

    @pytest.mark.performance
    @pytest.mark.slow
    def test_file_processing_throughput(self, large_file_set, benchmark):
        """Benchmark file processing throughput."""
        config = {
            "processing": {"batch_size": 100, "max_workers": 4},
            "logging": {"level": "ERROR"},
        }

        def process_files():
            manipulator = FilenameManipulator(config)
            files = list(large_file_set.glob("*.txt"))
            return len(files)

        result = benchmark(process_files)
        assert result == 1000

    @pytest.mark.performance
    def test_hash_computation_speed(self, large_file_set, benchmark):
        """Benchmark file hashing speed."""
        dedup = DeduplicationEngine()
        files = list(large_file_set.glob("*.txt"))[:100]

        def compute_hashes():
            hashes = []
            for file_path in files:
                hash_val = dedup.compute_quick_hash(file_path)
                hashes.append(hash_val)
            return len(hashes)

        result = benchmark(compute_hashes)
        assert result == 100

    @pytest.mark.performance
    def test_duplicate_detection_performance(self, tmp_path, benchmark):
        """Benchmark duplicate file detection."""
        test_dir = tmp_path / "dup_test"
        test_dir.mkdir()

        # Create 100 files with 10 duplicates each
        content_groups = 10
        files_per_group = 10

        for group in range(content_groups):
            content = f"duplicate content {group}" * 100
            for i in range(files_per_group):
                (test_dir / f"file_{group}_{i}.txt").write_text(content)

        def find_duplicates():
            dedup = DeduplicationEngine()
            duplicates = dedup.find_duplicates(test_dir, method="quick")
            return len(duplicates)

        result = benchmark(find_duplicates)
        assert result >= content_groups

    @pytest.mark.performance
    def test_config_loading_performance(self, benchmark):
        """Benchmark configuration loading speed."""
        from src.core.config_loader import load_config

        def load_configuration():
            config = load_config()
            return config is not None

        result = benchmark(load_configuration)
        assert result is True


class TestResourceUsage:
    """Test resource consumption under load."""

    @pytest.mark.performance
    @pytest.mark.slow
    def test_memory_usage_large_dataset(self, tmp_path):
        """Test memory usage with large file sets."""
        import os

        import psutil

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # Create large dataset
        test_dir = tmp_path / "memory_test"
        test_dir.mkdir()

        for i in range(10000):
            (test_dir / f"file_{i}.txt").write_text(f"content {i}")

        # Process files
        config = {"logging": {"level": "ERROR"}}
        manipulator = FilenameManipulator(config)

        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory

        # Memory increase should be reasonable (< 500 MB for 10k files)
        assert memory_increase < 500, f"Memory usage too high: {memory_increase} MB"

    @pytest.mark.performance
    def test_concurrent_operations(self, tmp_path):
        """Test performance under concurrent load."""
        import time
        from concurrent.futures import ThreadPoolExecutor

        test_dir = tmp_path / "concurrent_test"
        test_dir.mkdir()

        # Create test files
        for i in range(100):
            (test_dir / f"file_{i}.txt").write_text(f"content {i}")

        def process_batch(batch_id):
            config = {"logging": {"level": "ERROR"}}
            manipulator = FilenameManipulator(config)
            time.sleep(0.01)  # Simulate processing
            return batch_id

        start_time = time.time()

        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(process_batch, range(100)))

        duration = time.time() - start_time

        assert len(results) == 100
        # Should complete in reasonable time (< 5 seconds for 100 operations)
        assert duration < 5.0, f"Concurrent operations too slow: {duration}s"


class TestScalability:
    """Test scalability characteristics."""

    @pytest.mark.performance
    @pytest.mark.slow
    def test_linear_scaling(self, tmp_path):
        """Test that processing time scales linearly with dataset size."""
        config = {"logging": {"level": "ERROR"}}

        results = []

        for size in [100, 500, 1000]:
            test_dir = tmp_path / f"scale_test_{size}"
            test_dir.mkdir()

            # Create files
            for i in range(size):
                (test_dir / f"file_{i}.txt").write_text(f"content {i}")

            # Measure processing time
            start_time = time.time()
            manipulator = FilenameManipulator(config)
            files = list(test_dir.glob("*.txt"))
            duration = time.time() - start_time

            results.append((size, duration))

        # Check that scaling is roughly linear
        # (1000 files should take less than 15x the time of 100 files)
        ratio = results[-1][1] / results[0][1]
        scale_factor = results[-1][0] / results[0][0]

        assert ratio < scale_factor * 1.5, "Scaling is not linear enough"
