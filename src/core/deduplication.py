"""
Advanced Deduplication Engine
Content-based duplicate detection with multiple algorithms
"""

import hashlib
import json
import logging
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger("deduplication")


@dataclass
class FileSignature:
    """Comprehensive file signature for duplicate detection"""

    path: Path
    size: int
    md5_hash: Optional[str] = None
    sha256_hash: Optional[str] = None
    quick_hash: Optional[str] = None  # First and last 8KB
    modified_time: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "path": str(self.path),
            "size": self.size,
            "md5_hash": self.md5_hash,
            "sha256_hash": self.sha256_hash,
            "quick_hash": self.quick_hash,
            "modified_time": self.modified_time,
            "metadata": self.metadata,
        }


class DeduplicationEngine:
    """
    Advanced deduplication engine with multiple detection strategies:
    1. Quick hash (first/last 8KB) - Fast preliminary check
    2. Full MD5 hash - Standard duplicate detection
    3. SHA-256 hash - Cryptographic verification
    4. Fuzzy matching - Similar filenames
    5. Content-based matching - For images/videos (future)
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.chunk_size = config.get("dedup_chunk_size", 8192)  # 8KB chunks
        self.use_quick_hash = config.get("dedup_use_quick_hash", True)
        self.use_full_hash = config.get("dedup_use_full_hash", True)
        self.use_sha256 = config.get("dedup_use_sha256", False)
        self.max_workers = config.get("dedup_max_workers", 4)
        self.min_file_size = config.get("dedup_min_size", 0)  # Minimum size to check

        # Cache for computed hashes
        self.hash_cache: Dict[str, FileSignature] = {}

        logger.info(f"DeduplicationEngine initialized with {self.max_workers} workers")

    def compute_quick_hash(self, file_path: Path) -> Optional[str]:
        """
        Compute quick hash from first and last 8KB of file.
        Much faster than full hash for large files.
        """
        try:
            file_size = file_path.stat().st_size

            if file_size == 0:
                return None

            hasher = hashlib.md5()

            with open(file_path, "rb") as f:
                # Read first 8KB
                chunk = f.read(self.chunk_size)
                hasher.update(chunk)

                # If file is larger than 8KB, read last 8KB
                if file_size > self.chunk_size:
                    f.seek(-self.chunk_size, os.SEEK_END)
                    chunk = f.read(self.chunk_size)
                    hasher.update(chunk)

                # Add file size to hash to differentiate files with same start/end
                hasher.update(str(file_size).encode())

            return hasher.hexdigest()

        except Exception as e:
            logger.error(f"Error computing quick hash for {file_path}: {e}")
            return None

    def compute_full_hash(
        self, file_path: Path, algorithm: str = "md5"
    ) -> Optional[str]:
        """
        Compute full file hash.
        Supports: md5, sha1, sha256
        """
        try:
            if algorithm == "md5":
                hasher = hashlib.md5()
            elif algorithm == "sha1":
                hasher = hashlib.sha1()
            elif algorithm == "sha256":
                hasher = hashlib.sha256()
            else:
                raise ValueError(f"Unsupported hash algorithm: {algorithm}")

            with open(file_path, "rb") as f:
                while chunk := f.read(self.chunk_size * 128):  # Read in 1MB chunks
                    hasher.update(chunk)

            return hasher.hexdigest()

        except Exception as e:
            logger.error(f"Error computing {algorithm} hash for {file_path}: {e}")
            return None

    def generate_signature(self, file_path: Path) -> Optional[FileSignature]:
        """Generate comprehensive file signature"""
        try:
            if not file_path.exists() or not file_path.is_file():
                return None

            stats = file_path.stat()
            file_size = stats.st_size

            # Skip files smaller than minimum size
            if file_size < self.min_file_size:
                return None

            # Check cache first
            cache_key = f"{file_path}:{stats.st_mtime}"
            if cache_key in self.hash_cache:
                return self.hash_cache[cache_key]

            signature = FileSignature(
                path=file_path, size=file_size, modified_time=stats.st_mtime
            )

            # Compute quick hash if enabled
            if self.use_quick_hash:
                signature.quick_hash = self.compute_quick_hash(file_path)

            # Compute full MD5 hash if enabled
            if self.use_full_hash:
                signature.md5_hash = self.compute_full_hash(file_path, "md5")

            # Compute SHA-256 if enabled (slower but more secure)
            if self.use_sha256:
                signature.sha256_hash = self.compute_full_hash(file_path, "sha256")

            # Cache the signature
            self.hash_cache[cache_key] = signature

            return signature

        except Exception as e:
            logger.error(f"Error generating signature for {file_path}: {e}")
            return None

    def find_duplicates(
        self, file_paths: List[Path], strategy: str = "smart"
    ) -> Dict[str, List[FileSignature]]:
        """
        Find duplicate files using specified strategy.

        Strategies:
        - 'smart': Quick hash first, then full hash for matches
        - 'quick': Only quick hash (fast but less accurate)
        - 'full': Full hash only (slower but most accurate)
        - 'size': Size-based grouping only (fastest)
        """
        logger.info(
            f"Finding duplicates for {len(file_paths)} files using '{strategy}' strategy"
        )

        duplicates: Dict[str, List[FileSignature]] = defaultdict(list)

        if strategy == "size":
            return self._find_by_size(file_paths)
        elif strategy == "quick":
            return self._find_by_quick_hash(file_paths)
        elif strategy == "full":
            return self._find_by_full_hash(file_paths)
        else:  # smart
            return self._find_smart(file_paths)

    def _find_by_size(self, file_paths: List[Path]) -> Dict[str, List[FileSignature]]:
        """Group files by size (fastest, least accurate)"""
        size_groups: Dict[int, List[FileSignature]] = defaultdict(list)

        for path in file_paths:
            try:
                size = path.stat().st_size
                if size >= self.min_file_size:
                    sig = FileSignature(path=path, size=size)
                    size_groups[size].append(sig)
            except Exception as e:
                logger.error(f"Error processing {path}: {e}")

        # Filter groups with duplicates
        return {
            f"size_{size}": sigs for size, sigs in size_groups.items() if len(sigs) > 1
        }

    def _find_by_quick_hash(
        self, file_paths: List[Path]
    ) -> Dict[str, List[FileSignature]]:
        """Find duplicates using quick hash"""
        hash_groups: Dict[str, List[FileSignature]] = defaultdict(list)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_path = {
                executor.submit(self.generate_signature, path): path
                for path in file_paths
            }

            for future in as_completed(future_to_path):
                sig = future.result()
                if sig and sig.quick_hash:
                    hash_groups[sig.quick_hash].append(sig)

        return {
            hash_val: sigs for hash_val, sigs in hash_groups.items() if len(sigs) > 1
        }

    def _find_by_full_hash(
        self, file_paths: List[Path]
    ) -> Dict[str, List[FileSignature]]:
        """Find duplicates using full MD5 hash"""
        hash_groups: Dict[str, List[FileSignature]] = defaultdict(list)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_path = {
                executor.submit(self.generate_signature, path): path
                for path in file_paths
            }

            for future in as_completed(future_to_path):
                sig = future.result()
                if sig and sig.md5_hash:
                    hash_groups[sig.md5_hash].append(sig)

        return {
            hash_val: sigs for hash_val, sigs in hash_groups.items() if len(sigs) > 1
        }

    def _find_smart(self, file_paths: List[Path]) -> Dict[str, List[FileSignature]]:
        """
        Smart strategy:
        1. Group by size first (instant)
        2. Use quick hash for same-size files
        3. Use full hash only for quick-hash matches
        """
        # Step 1: Group by size
        size_groups: Dict[int, List[Path]] = defaultdict(list)
        for path in file_paths:
            try:
                size = path.stat().st_size
                if size >= self.min_file_size:
                    size_groups[size].append(path)
            except Exception as e:
                logger.error(f"Error processing {path}: {e}")

        # Step 2: Process only groups with multiple files
        potential_duplicates = [
            paths for paths in size_groups.values() if len(paths) > 1
        ]

        if not potential_duplicates:
            logger.info("No potential duplicates found (size check)")
            return {}

        total_to_check = sum(len(paths) for paths in potential_duplicates)
        logger.info(
            f"Found {total_to_check} files with matching sizes, checking hashes..."
        )

        # Step 3: Quick hash check
        quick_hash_groups: Dict[str, List[Path]] = defaultdict(list)

        for paths in potential_duplicates:
            for path in paths:
                quick_hash = self.compute_quick_hash(path)
                if quick_hash:
                    quick_hash_groups[quick_hash].append(path)

        # Step 4: Full hash only for quick-hash matches
        final_duplicates: Dict[str, List[FileSignature]] = defaultdict(list)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            for quick_hash, paths in quick_hash_groups.items():
                if len(paths) > 1:
                    # Multiple files with same quick hash - need full verification
                    future_to_path = {
                        executor.submit(self.generate_signature, path): path
                        for path in paths
                    }

                    for future in as_completed(future_to_path):
                        sig = future.result()
                        if sig and sig.md5_hash:
                            final_duplicates[sig.md5_hash].append(sig)

        # Filter to only groups with actual duplicates
        result = {
            hash_val: sigs
            for hash_val, sigs in final_duplicates.items()
            if len(sigs) > 1
        }

        logger.info(f"Found {len(result)} groups of duplicates")
        return result

    def get_duplicate_stats(
        self, duplicates: Dict[str, List[FileSignature]]
    ) -> Dict[str, Any]:
        """Generate statistics about found duplicates"""
        total_files = sum(len(sigs) for sigs in duplicates.values())
        total_groups = len(duplicates)

        # Calculate wasted space (keep 1 file per group, others are waste)
        wasted_space = 0
        for sigs in duplicates.values():
            if sigs:
                file_size = sigs[0].size
                wasted_space += file_size * (len(sigs) - 1)

        return {
            "total_duplicate_files": total_files,
            "unique_file_count": total_groups,
            "duplicate_groups": total_groups,
            "wasted_space_bytes": wasted_space,
            "wasted_space_mb": round(wasted_space / (1024 * 1024), 2),
            "wasted_space_gb": round(wasted_space / (1024 * 1024 * 1024), 2),
        }

    def export_duplicates(
        self,
        duplicates: Dict[str, List[FileSignature]],
        output_path: Path,
        format: str = "json",
    ):
        """Export duplicate findings to file"""
        if format == "json":
            data = {
                hash_val: [sig.to_dict() for sig in sigs]
                for hash_val, sigs in duplicates.items()
            }
            with open(output_path, "w") as f:
                json.dump(data, f, indent=2)

        elif format == "csv":
            import csv

            with open(output_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Hash", "File Path", "Size (bytes)", "Modified Time"])

                for hash_val, sigs in duplicates.items():
                    for sig in sigs:
                        writer.writerow(
                            [hash_val, str(sig.path), sig.size, sig.modified_time]
                        )

        elif format == "txt":
            with open(output_path, "w") as f:
                for i, (hash_val, sigs) in enumerate(duplicates.items(), 1):
                    f.write(f"\n=== Duplicate Group {i} (Hash: {hash_val}) ===\n")
                    f.write(f"Size: {sigs[0].size} bytes\n")
                    f.write(f"Files ({len(sigs)}):\n")
                    for sig in sigs:
                        f.write(f"  - {sig.path}\n")

        logger.info(f"Exported duplicates to {output_path}")

    def clear_cache(self):
        """Clear the hash cache"""
        self.hash_cache.clear()
        logger.info("Hash cache cleared")


def find_and_report_duplicates(
    directory: Path, config: Dict[str, Any], strategy: str = "smart"
) -> Dict[str, Any]:
    """
    Convenience function to find duplicates and generate report.
    """
    engine = DeduplicationEngine(config)

    # Collect all files
    logger.info(f"Scanning directory: {directory}")
    file_paths = [p for p in directory.rglob("*") if p.is_file()]
    logger.info(f"Found {len(file_paths)} files to analyze")

    # Find duplicates
    duplicates = engine.find_duplicates(file_paths, strategy=strategy)

    # Generate stats
    stats = engine.get_duplicate_stats(duplicates)

    return {"duplicates": duplicates, "stats": stats, "engine": engine}
