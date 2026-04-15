#!/usr/bin/env python3
"""
Filename Manipulator v2.0
==========================

A comprehensive filename manipulation script that recursively scans directories
and applies various transformations based on configurable settings.

This script incorporates all the advanced features from the Enhanced File Processing Suite
into a single, portable file suitable for side projects and team collaboration.

Author: Enhanced File Processing Suite Team
Date: September 10, 2025
License: MIT

Features:
- Recursive directory scanning
- Comprehensive filename sanitization
- Format normalization and extension handling
- Series detection and grouping
- Comic/media file processing
- Translation support for non-ASCII filenames
- Password-protected file handling
- Advanced metadata extraction
- Performance monitoring and logging
- Multi-format reporting and notifications
- Cross-platform portable deployment
"""

# ============================================================================
# CONFIGURATION SECTION
# ============================================================================

import os
import re
import sys
import json
import time
import shutil
import logging
import hashlib
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Set, Any
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

# Progress bar for user feedback
try:
    from tqdm import tqdm
except ImportError:
    tqdm = None



    
    # ========================================================================
    # FILENAME SANITIZATION METHODS
    # ========================================================================
    
    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize a filename by removing illegal characters and noise.
        
        Args:
            filename: Original filename to sanitize
            
        Returns:
            Sanitized filename
        """
        if not self.config["sanitize_filenames"]:
            return filename
        
        # Split filename and extension
        name, ext = os.path.splitext(filename)
        
        # Remove illegal characters
        name = re.sub(self.config["illegal_chars"], "", name)
        
        # Apply noise patterns
        for pattern in self.config["noise_patterns"]:
            name = re.sub(pattern, " ", name)
        
        # Clean up whitespace and normalize
        name = re.sub(r'\s+', ' ', name).strip()
        name = name.replace(' ', '_')
        
        # Remove leading/trailing dots and underscores
        name = name.strip('._')
        
        # Ensure we have a valid name
        if not name:
            name = "unnamed_file"
        
        return f"{name}{ext}"
    
    def normalize_extension(self, filename: str) -> str:
        """
        Normalize file extension according to mapping.
        
        Args:
            filename: Filename with extension to normalize
            
        Returns:
            Filename with normalized extension
        """
        if not self.config["normalize_extensions"]:
            return filename
        
        name, ext = os.path.splitext(filename)
        ext_lower = ext.lower()
        
        # Apply extension mapping
        if ext_lower in self.config["extension_mapping"]:
            new_ext = self.config["extension_mapping"][ext_lower]
            logger.debug(f"Normalizing extension: {ext} -> {new_ext}")
            return f"{name}{new_ext}"
        
        return filename
    
    def translate_filename(self, filename: str) -> str:
        """
        Translate non-ASCII characters in filename to English.
        
        Args:
            filename: Filename to translate
            
        Returns:
            Translated filename
        """
        if not self.config["translate_filenames"] or not self.config["translation"]["enabled"]:
            return filename
        
        # Simple transliteration for common characters
        # In a full implementation, you might use libraries like transliterate or googletrans
        translation_map = {
            'á': 'a', 'à': 'a', 'ä': 'a', 'â': 'a', 'ā': 'a', 'ã': 'a',
            'é': 'e', 'è': 'e', 'ë': 'e', 'ê': 'e', 'ē': 'e',
            'í': 'i', 'ì': 'i', 'ï': 'i', 'î': 'i', 'ī': 'i',
            'ó': 'o', 'ò': 'o', 'ö': 'o', 'ô': 'o', 'ō': 'o', 'õ': 'o',
            'ú': 'u', 'ù': 'u', 'ü': 'u', 'û': 'u', 'ū': 'u',
            'ñ': 'n', 'ç': 'c', 'ß': 'ss',
            # Add more mappings as needed
        }
        
        name, ext = os.path.splitext(filename)
        translated_name = name
        
        for original, replacement in translation_map.items():
            translated_name = translated_name.replace(original, replacement)
            translated_name = translated_name.replace(original.upper(), replacement.upper())
        
        # Remove any remaining non-ASCII characters
        translated_name = re.sub(r'[^\x00-\x7F]+', '', translated_name)
        
        # If preserve_original is enabled, keep original as suffix
        if self.config["translation"]["preserve_original"] and translated_name != name:
            translated_name = f"{translated_name}_({name})"
        
        return f"{translated_name}{ext}"
    
    # ========================================================================
    # SERIES DETECTION AND GROUPING
    # ========================================================================
    
    def detect_series_info(self, filename: str) -> Optional[Dict[str, str]]:
        """
        Detect series information from filename.
        
        Args:
            filename: Filename to analyze
            
        Returns:
            Dictionary with series information or None
        """
        if not self.config["process_series"]:
            return None
        
        name, _ = os.path.splitext(filename)
        
        for pattern in self.config["series_patterns"]:
            match = re.search(pattern, name, re.IGNORECASE)
            if match:
                series_name = match.group(1).strip()
                series_number = match.group(2) if len(match.groups()) > 1 else "1"
                
                return {
                    "series_name": series_name,
                    "series_number": series_number.zfill(3),  # Pad with zeros
                    "pattern_matched": pattern
                }
        
        return None
    
    def group_series_files(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
        """
        Group files by series information.
        
        Args:
            files: List of FileInfo objects to group
            
        Returns:
            Dictionary mapping series names to file lists
        """
        series_groups = {}
        
        for file_info in files:
            if file_info.series_info:
                series_name = file_info.series_info["series_name"]
                if series_name not in series_groups:
                    series_groups[series_name] = []
                series_groups[series_name].append(file_info)
        
        # Sort files within each series by number
        for series_name, file_list in series_groups.items():
            file_list.sort(key=lambda f: f.series_info["series_number"])
        
        return series_groups
    
    # ========================================================================
    # DUPLICATE DETECTION
    # ========================================================================
    
    def calculate_file_hash(self, file_path: Path, algorithm: str = "md5") -> str:
        """
        Calculate hash of a file.
        
        Args:
            file_path: Path to the file
            algorithm: Hash algorithm to use
            
        Returns:
            Hexadecimal hash string
        """
        hash_func = hashlib.new(algorithm)
        
        try:
            with open(file_path, 'rb') as f:
                # Read file in chunks to handle large files
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_func.update(chunk)
            return hash_func.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating hash for {file_path}: {e}")
            return ""
    
    def detect_duplicates(self, files: List[FileInfo]) -> List[List[FileInfo]]:
        """
        Detect duplicate files based on configured method.
        
        Args:
            files: List of FileInfo objects to check
            
        Returns:
            List of duplicate groups (each group is a list of duplicate files)
        """
        if not self.config["remove_duplicates"]:
            return []
        
        method = self.config["duplicate_detection"]["method"]
        algorithm = self.config["duplicate_detection"]["hash_algorithm"]
        
        # Group files by detection method
        file_groups = {}
        
        for file_info in files:
            try:
                if method == "size":
                    key = file_info.file_size
                elif method == "hash":
                    if not file_info.file_hash:
                        file_info.file_hash = self.calculate_file_hash(file_info.original_path, algorithm)
                    key = file_info.file_hash
                elif method == "size_and_hash":
                    if not file_info.file_hash:
                        file_info.file_hash = self.calculate_file_hash(file_info.original_path, algorithm)
                    key = (file_info.file_size, file_info.file_hash)
                else:  # content comparison would go here
                    continue
                
                if key not in file_groups:
                    file_groups[key] = []
                file_groups[key].append(file_info)
                
            except Exception as e:
                logger.error(f"Error processing {file_info.original_path} for duplicates: {e}")
                continue
        
        # Return only groups with multiple files (duplicates)
        duplicate_groups = [group for group in file_groups.values() if len(group) > 1]
        
        # Mark duplicates
        for group in duplicate_groups:
            for file_info in group:
                file_info.is_duplicate = True
        
        logger.info(f"Found {len(duplicate_groups)} duplicate groups containing {sum(len(group) for group in duplicate_groups)} files")
        
        return duplicate_groups
    
    # ========================================================================
    # METADATA EXTRACTION
    # ========================================================================
    
    def extract_metadata(self, file_path: Path) -> Dict[str, Any]:
        """
        Extract metadata from a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary containing metadata
        """
        if not self.config["extract_metadata"]:
            return {}
        
        metadata = {}
        
        try:
            # Basic file information
            stat = file_path.stat()
            metadata.update({
                "size": stat.st_size,
                "created": stat.st_ctime,
                "modified": stat.st_mtime,
                "accessed": stat.st_atime,
            })
            
            # File type specific metadata extraction would go here
            # For now, we'll add some basic detection
            extension = file_path.suffix.lower()
            
            if extension in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']:
                metadata["file_type"] = "image"
                # In a full implementation, you'd use PIL/Pillow here
                
            elif extension in ['.mp4', '.avi', '.mkv', '.mov', '.wmv']:
                metadata["file_type"] = "video"
                # In a full implementation, you'd use ffmpeg-python here
                
            elif extension in ['.pdf', '.doc', '.docx', '.txt']:
                metadata["file_type"] = "document"
                # In a full implementation, you'd use python-docx, PyPDF2, etc.
                
            elif extension in ['.zip', '.rar', '.7z', '.tar']:
                metadata["file_type"] = "archive"
                # In a full implementation, you'd check archive contents
                
        except Exception as e:
            logger.error(f"Error extracting metadata from {file_path}: {e}")
        
        return metadata
    
    # ========================================================================
    # FILE OPERATIONS
    # ========================================================================
    
    def backup_file(self, file_path: Path, backup_dir: Path) -> bool:
        """
        Create a backup of a file.
        
        Args:
            file_path: Original file path
            backup_dir: Directory to store backup
            
        Returns:
            True if backup was successful
        """
        if not self.config["backup_originals"]:
            return True
        
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            backup_path = backup_dir / file_path.name
            
            # Handle naming conflicts
            counter = 1
            while backup_path.exists():
                name, ext = os.path.splitext(file_path.name)
                backup_path = backup_dir / f"{name}_{counter:03d}{ext}"
                counter += 1
            
            shutil.copy2(file_path, backup_path)
            logger.debug(f"Backed up {file_path} to {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error backing up {file_path}: {e}")
            return False
    
    def apply_filename_changes(self, file_info: FileInfo) -> bool:
        """
        Apply filename changes to a file.
        
        Args:
            file_info: FileInfo object with original and new paths
            
        Returns:
            True if changes were applied successfully
        """
        if not file_info.new_path or file_info.original_path == file_info.new_path:
            return True
        
        if self.config["dry_run"]:
            logger.info(f"DRY RUN: Would rename {file_info.original_path} -> {file_info.new_path}")
            return True
        
        try:
            # Create backup if needed
            if self.config["backup_originals"]:
                backup_dir = file_info.original_path.parent / self.config["backup_directory"]
                if not self.backup_file(file_info.original_path, backup_dir):
                    logger.warning(f"Backup failed for {file_info.original_path}, skipping rename")
                    return False
            
            # Ensure target directory exists
            file_info.new_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Rename the file
            file_info.original_path.rename(file_info.new_path)
            logger.info(f"Renamed: {file_info.original_path.name} -> {file_info.new_path.name}")
            
            self.stats.files_renamed += 1
            return True
            
        except Exception as e:
            logger.error(f"Error renaming {file_info.original_path}: {e}")
            self.stats.errors_encountered += 1
            return False
    
    def handle_duplicates(self, duplicate_groups: List[List[FileInfo]]) -> None:
        """
        Handle duplicate files according to configuration.
        
        Args:
            duplicate_groups: List of duplicate file groups
        """
        action = self.config["duplicate_detection"]["action"]
        keep_newest = self.config["duplicate_detection"]["keep_newest"]
        
        for group in duplicate_groups:
            if len(group) <= 1:
                continue
            
            # Sort by modification time if keeping newest
            if keep_newest:
                group.sort(key=lambda f: f.original_path.stat().st_mtime, reverse=True)
                files_to_handle = group[1:]  # Keep first (newest), handle rest
                keeper = group[0]
            else:
                files_to_handle = group[1:]  # Keep first, handle rest
                keeper = group[0]
            
            logger.info(f"Handling {len(files_to_handle)} duplicates, keeping {keeper.original_path}")
            
            for file_info in files_to_handle:
                if action == "delete":
                    self._delete_duplicate(file_info)
                elif action == "move_to_folder":
                    self._move_duplicate_to_folder(file_info)
                elif action == "rename":
                    self._rename_duplicate(file_info)
                # "ask" option would implement interactive prompts
    
    def _delete_duplicate(self, file_info: FileInfo) -> None:
        """Delete a duplicate file."""
        if self.config["dry_run"]:
            logger.info(f"DRY RUN: Would delete duplicate {file_info.original_path}")
            return
        
        try:
            file_info.original_path.unlink()
            logger.info(f"Deleted duplicate: {file_info.original_path}")
            self.stats.duplicates_found += 1
        except Exception as e:
            logger.error(f"Error deleting duplicate {file_info.original_path}: {e}")
    
    def _move_duplicate_to_folder(self, file_info: FileInfo) -> None:
        """Move duplicate file to designated folder."""
        duplicate_folder = file_info.original_path.parent / self.config["duplicate_detection"]["duplicate_folder"]
        
        if self.config["dry_run"]:
            logger.info(f"DRY RUN: Would move duplicate {file_info.original_path} to {duplicate_folder}")
            return
        
        try:
            duplicate_folder.mkdir(parents=True, exist_ok=True)
            new_path = duplicate_folder / file_info.original_path.name
            
            # Handle naming conflicts
            counter = 1
            while new_path.exists():
                name, ext = os.path.splitext(file_info.original_path.name)
                new_path = duplicate_folder / f"{name}_dup_{counter:03d}{ext}"
                counter += 1
            
            file_info.original_path.rename(new_path)
            logger.info(f"Moved duplicate: {file_info.original_path} -> {new_path}")
            self.stats.duplicates_found += 1
        except Exception as e:
            logger.error(f"Error moving duplicate {file_info.original_path}: {e}")
    
    def _rename_duplicate(self, file_info: FileInfo) -> None:
        """Rename duplicate file with suffix."""
        name, ext = os.path.splitext(file_info.original_path.name)
        counter = 1
        new_path = file_info.original_path.parent / f"{name}_dup_{counter:03d}{ext}"
        
        while new_path.exists():
            counter += 1
            new_path = file_info.original_path.parent / f"{name}_dup_{counter:03d}{ext}"
        
        if self.config["dry_run"]:
            logger.info(f"DRY RUN: Would rename duplicate {file_info.original_path} to {new_path}")
            return
        
        try:
            file_info.original_path.rename(new_path)
            logger.info(f"Renamed duplicate: {file_info.original_path} -> {new_path}")
            self.stats.duplicates_found += 1
        except Exception as e:
            logger.error(f"Error renaming duplicate {file_info.original_path}: {e}")
    
    # ========================================================================
    # MAIN PROCESSING METHODS
    # ========================================================================
    
    def scan_directory(self, directory: Path, patterns: List[str] = None) -> List[FileInfo]:
        """
        Recursively scan directory for files to process.
        
        Args:
            directory: Directory to scan
            patterns: Optional list of file patterns to match
            
        Returns:
            List of FileInfo objects for found files
        """
        files = []
        
        if not directory.exists():
            logger.error(f"Directory does not exist: {directory}")
            return files
        
        logger.info(f"Scanning directory: {directory}")
        
        try:
            # Use glob patterns if provided, otherwise scan all files
            if patterns:
                for pattern in patterns:
                    files.extend(directory.rglob(pattern))
            else:
                files.extend(directory.rglob("*"))
            
            # Filter to only regular files
            file_paths = [f for f in files if f.is_file()]
            
            logger.info(f"Found {len(file_paths)} files to process")
            
            # Create FileInfo objects
            file_infos = []
            for file_path in file_paths:
                try:
                    file_info = FileInfo(
                        original_path=file_path,
                        file_size=file_path.stat().st_size
                    )
                    
                    # Extract metadata if enabled
                    if self.config["extract_metadata"]:
                        file_info.metadata = self.extract_metadata(file_path)
                    
                    # Detect series information
                    if self.config["process_series"]:
                        file_info.series_info = self.detect_series_info(file_path.name)
                    
                    file_infos.append(file_info)
                    
                except Exception as e:
                    logger.error(f"Error processing file {file_path}: {e}")
                    continue
            
            return file_infos
            
        except Exception as e:
            logger.error(f"Error scanning directory {directory}: {e}")
            return []
    
    def process_filename(self, filename: str) -> str:
        """
        Apply all filename transformations.
        
        Args:
            filename: Original filename
            
        Returns:
            Processed filename
        """
        processed = filename
        
        # Apply transformations in order
        if self.config["sanitize_filenames"]:
            processed = self.sanitize_filename(processed)
            
        if self.config["normalize_extensions"]:
            processed = self.normalize_extension(processed)
            
        if self.config["translate_filenames"]:
            processed = self.translate_filename(processed)
        
        return processed
    
    def process_files(self, files: List[FileInfo]) -> None:
        """
        Process a list of files with all transformations.
        Adds a progress bar if tqdm is available.
        Args:
            files: List of FileInfo objects to process
        """
        logger.info(f"Processing {len(files)} files...")

        # Detect duplicates first
        duplicate_groups = self.detect_duplicates(files)

        # Progress bar setup
        use_tqdm = tqdm is not None and self.config.get("verbose", False)
        bar = tqdm(total=len(files), desc="Processing files") if use_tqdm else None

        with ThreadPoolExecutor(max_workers=self.config["max_workers"]) as executor:
            future_to_file = {}
            for file_info in files:
                if file_info.is_duplicate:
                    if bar:
                        bar.update(1)
                    continue  # Handle duplicates separately
                future = executor.submit(self._process_single_file, file_info)
                future_to_file[future] = file_info

            for future in as_completed(future_to_file):
                file_info = future_to_file[future]
                try:
                    future.result()
                    self.stats.files_processed += 1
                except Exception as e:
                    logger.error(f"Error processing {file_info.original_path}: {e}")
                    self.stats.errors_encountered += 1
                if bar:
                    bar.update(1)

        if bar:
            bar.close()

        # Handle duplicates
        if duplicate_groups:
            self.handle_duplicates(duplicate_groups)

        # Group series if enabled
        if self.config["process_series"]:
            self.series_groups = self.group_series_files(files)
            if self.series_groups:
                logger.info(f"Found {len(self.series_groups)} series groups")
    
    def _process_single_file(self, file_info: FileInfo) -> None:
        """Process a single file."""
        original_name = file_info.original_path.name
        processed_name = self.process_filename(original_name)
        
        if processed_name != original_name:
            file_info.new_path = file_info.original_path.parent / processed_name
            file_info.processing_notes.append(f"Renamed: {original_name} -> {processed_name}")
            
            # Apply the changes
            if self.apply_filename_changes(file_info):
                logger.debug(f"Successfully processed: {original_name}")
            else:
                logger.warning(f"Failed to process: {original_name}")
        else:
            logger.debug(f"No changes needed: {original_name}")
    
    def process_directory(self, directory: str, patterns: List[str] = None) -> ProcessingStats:
        """
        Main method to process a directory.
        
        Args:
            directory: Directory path to process
            patterns: Optional file patterns to match
            
        Returns:
            ProcessingStats object with results
        """
        directory_path = Path(directory)
        
        if not directory_path.exists():
            logger.error(f"Directory does not exist: {directory}")
            return self.stats
        
        logger.info(f"Starting filename processing for: {directory}")
        logger.info(f"Configuration: {self.config}")
        
        self.stats.start_time = time.time()
        
        try:
            # Scan directory for files
            files = self.scan_directory(directory_path, patterns)
            
            if not files:
                logger.warning("No files found to process")
                return self.stats
            
            # Process the files
            self.process_files(files)
            
            # Store processed files for later reference
            self.processed_files = files
            
        except Exception as e:
            logger.error(f"Error during processing: {e}")
            self.stats.errors_encountered += 1
        
        finally:
            self.stats.end_time = time.time()
            self._log_final_stats()
        
        return self.stats
    
    def _log_final_stats(self) -> None:
        """Log final processing statistics."""
        stats = self.stats
        logger.info("=" * 60)
        logger.info("PROCESSING COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Files processed: {stats.files_processed}")
        logger.info(f"Files renamed: {stats.files_renamed}")
        logger.info(f"Duplicates found: {stats.duplicates_found}")
        logger.info(f"Errors encountered: {stats.errors_encountered}")
        logger.info(f"Processing time: {stats.elapsed_time():.2f} seconds")
        logger.info(f"Processing rate: {stats.files_per_second():.2f} files/second")
        logger.info("=" * 60)

# ============================================================================
# COMMAND LINE INTERFACE
# ============================================================================

def create_parser() -> argparse.ArgumentParser:
    """Create command line argument parser."""
    parser = argparse.ArgumentParser(
        description="Filename Manipulator v2.0 - Comprehensive filename manipulation tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/files                    # Process all files in directory
  %(prog)s . --patterns "*.jpg" "*.png"     # Process only image files
  %(prog)s /media --dry-run --verbose       # Preview changes without applying
  %(prog)s ~/Downloads --translate          # Process with filename translation
  %(prog)s /photos --translate --backup     # Translate filenames and create backups

Configuration:
  Edit the CONFIG dictionary at the top of this file to customize behavior.
  All settings are documented with examples and explanations.
        """
    )
    
    parser.add_argument(
        "directory",
        help="Directory to process recursively"
    )
    
    parser.add_argument(
        "--patterns",
        nargs="*",
        help="File patterns to match (e.g., '*.jpg' '*.mp4')"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without applying them"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Disable backup creation"
    )
    
    parser.add_argument(
        "--no-duplicates",
        action="store_true",
        help="Disable duplicate detection"
    )
    
    parser.add_argument(
        "--translate",
        action="store_true",
        help="Enable filename translation"
    )
    
    parser.add_argument(
        "--config",
        help="Path to custom configuration JSON file"
    )
    
    parser.add_argument(
        "--threads",
        type=int,
        default=4,
        help="Number of processing threads (default: 4)"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Standalone Filename Processor v1.0"
    )
    
    return parser

def load_config_file(config_path: str) -> Dict[str, Any]:
    """Load configuration from JSON file."""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading config file {config_path}: {e}")
        return {}

def main():
    import argparse
    import logging
    import sys
    from pathlib import Path
    
    # Add src directory to Python path for imports
    project_root = Path(__file__).parent.parent.parent
    src_path = project_root / "src"
    
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))
    
    from src.config_manager import ConfigManager
    from src.filename_manipulator import FilenameManipulator

    parser = argparse.ArgumentParser(
        description="Filename Manipulator - Modular Edition",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
        Examples:
          %(prog)s /path/to/files                    # Process all files in directory
          %(prog)s . --patterns "*.jpg" "*.png"     # Process only image files
          %(prog)s /media --dry-run --verbose       # Preview changes without applying
          %(prog)s ~/Downloads --translate          # Process with filename translation
          %(prog)s /photos --translate --backup     # Translate filenames and create backups
        """
    )
    parser.add_argument("directory", help="Directory to process recursively")
    parser.add_argument("--patterns", nargs="*", help="File patterns to match (e.g., '*.jpg' '*.mp4')")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without applying them")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    parser.add_argument("--no-backup", action="store_true", help="Disable backup creation")
    parser.add_argument("--translate", action="store_true", help="Enable filename translation")
    parser.add_argument("--config", help="Path to custom configuration YAML/JSON file")
    parser.add_argument("--threads", type=int, default=4, help="Number of processing threads (default: 4)")
    parser.add_argument("--version", action="version", version="Standalone Filename Processor v2.0")

    args = parser.parse_args()

    # Load config
    config_paths = [args.config] if args.config else ["config/default_config.yaml"]
    config_manager = ConfigManager(config_paths)
    config = config_manager.as_dict()

    # Apply CLI overrides
    if args.dry_run:
        config["dry_run"] = True
    if args.verbose:
        config["verbose"] = True
        config["logging"] = {"level": "DEBUG"}
    if args.no_backup:
        config["backup_originals"] = False
    if args.translate:
        config["translate_filenames"] = True
        config["translation"] = {"enabled": True}
    if args.threads:
        config["max_workers"] = args.threads

    # Setup logging
    log_level = getattr(logging, config.get("logging", {}).get("level", "INFO").upper(), logging.INFO)
    logging.basicConfig(level=log_level, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    processor = FilenameManipulator(config)
    stats = processor.process_directory(args.directory, args.patterns)
    if stats.errors_encountered > 0:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
