"""
FilenameManipulator: Modular core logic for filename manipulation.
Refactored from filename_manipulator.py for production structure.
"""

import os
import re
import sys
import json
import time
import shutil
import logging
import hashlib
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Set, Any
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

# tqdm is optional for progress bar
try:
    from tqdm import tqdm
except ImportError:
    tqdm = None

# Import new modules for enhanced functionality
try:
    from .output.formatter import OutputFormatter, create_report
except ImportError:
    OutputFormatter = None
    create_report = None

try:
    from .notifications.notify import NotificationManager
except ImportError:
    NotificationManager = None

try:
    from .utils.portable import PortableManager
except ImportError:
    PortableManager = None

logger = logging.getLogger('filename_manipulator')

@dataclass
class ProcessingStats:
    files_processed: int = 0
    files_renamed: int = 0
    files_moved: int = 0
    files_backed_up: int = 0
    errors_encountered: int = 0
    start_time: float = 0.0
    end_time: float = 0.0
    def elapsed_time(self) -> float:
        return self.end_time - self.start_time if self.end_time else time.time() - self.start_time
    def files_per_second(self) -> float:
        elapsed = self.elapsed_time()
        return self.files_processed / elapsed if elapsed > 0 else 0.0

@dataclass
class FileInfo:
    original_path: Path
    new_path: Optional[Path] = None
    file_size: int = 0
    metadata: Dict[str, Any] = None
    series_info: Optional[Dict[str, str]] = None
    processing_notes: List[str] = None
    def __post_init__(self):
        if self.processing_notes is None:
            self.processing_notes = []
        if self.metadata is None:
            self.metadata = {}

class FilenameManipulator:

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.stats = ProcessingStats()
        self.processed_files: List[FileInfo] = []
        self.series_groups: Dict[str, List[FileInfo]] = {}
        logger.info(f"FilenameManipulator initialized with config: {len(self.config)} settings")

    def sanitize_filename(self, filename: str) -> str:
        if not self.config["sanitize_filenames"]:
            return filename
        name, ext = os.path.splitext(filename)
        name = re.sub(self.config["illegal_chars"], "", name)
        for pattern in self.config["noise_patterns"]:
            name = re.sub(pattern, " ", name)
        name = re.sub(r'\s+', ' ', name).strip()
        name = name.replace(' ', '_')
        name = name.strip('._')
        if not name:
            name = "unnamed_file"
        return f"{name}{ext}"

    def normalize_extension(self, filename: str) -> str:
        if not self.config["normalize_extensions"]:
            return filename
        name, ext = os.path.splitext(filename)
        ext_lower = ext.lower()
        if ext_lower in self.config["extension_mapping"]:
            new_ext = self.config["extension_mapping"][ext_lower]
            logger.debug(f"Normalizing extension: {ext} -> {new_ext}")
            return f"{name}{new_ext}"
        return filename

    def translate_filename(self, filename: str) -> str:
        if not self.config["translate_filenames"] or not self.config["translation"]["enabled"]:
            return filename
        translation_map = {
            'á': 'a', 'à': 'a', 'ä': 'a', 'â': 'a', 'ā': 'a', 'ã': 'a',
            'é': 'e', 'è': 'e', 'ë': 'e', 'ê': 'e', 'ē': 'e',
            'í': 'i', 'ì': 'i', 'ï': 'i', 'î': 'i', 'ī': 'i',
            'ó': 'o', 'ò': 'o', 'ö': 'o', 'ô': 'o', 'ō': 'o', 'õ': 'o',
            'ú': 'u', 'ù': 'u', 'ü': 'u', 'û': 'u', 'ū': 'u',
            'ñ': 'n', 'ç': 'c', 'ß': 'ss',
        }
        name, ext = os.path.splitext(filename)
        translated_name = name
        for original, replacement in translation_map.items():
            translated_name = translated_name.replace(original, replacement)
            translated_name = translated_name.replace(original.upper(), replacement.upper())
        translated_name = re.sub(r'[^\x00-\x7F]+', '', translated_name)
        if self.config["translation"]["preserve_original"] and translated_name != name:
            translated_name = f"{translated_name}_({name})"
        return f"{translated_name}{ext}"

    def detect_series_info(self, filename: str) -> Optional[Dict[str, str]]:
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
                    "series_number": series_number.zfill(3),
                    "pattern_matched": pattern
                }
        return None

    def group_series_files(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
        series_groups = {}
        for file_info in files:
            if file_info.series_info:
                series_name = file_info.series_info["series_name"]
                if series_name not in series_groups:
                    series_groups[series_name] = []
                series_groups[series_name].append(file_info)
        for series_name, file_list in series_groups.items():
            file_list.sort(key=lambda f: f.series_info["series_number"])
        return series_groups

    def extract_metadata(self, file_path: Path) -> Dict[str, Any]:
        if not self.config["extract_metadata"]:
            return {}
        metadata = {}
        try:
            stat = file_path.stat()
            metadata.update({
                "size": stat.st_size,
                "created": stat.st_ctime,
                "modified": stat.st_mtime,
                "accessed": stat.st_atime,
            })
            extension = file_path.suffix.lower()
            if extension in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']:
                metadata["file_type"] = "image"
            elif extension in ['.mp4', '.avi', '.mkv', '.mov', '.wmv']:
                metadata["file_type"] = "video"
            elif extension in ['.pdf', '.doc', '.docx', '.txt']:
                metadata["file_type"] = "document"
            elif extension in ['.zip', '.rar', '.7z', '.tar']:
                metadata["file_type"] = "archive"
        except Exception as e:
            logger.error(f"Error extracting metadata from {file_path}: {e}")
        return metadata

    def backup_file(self, file_path: Path, backup_dir: Path) -> bool:
        if not self.config["backup_originals"]:
            return True
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            backup_path = backup_dir / file_path.name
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
        if not file_info.new_path or file_info.original_path == file_info.new_path:
            return True
        if self.config["dry_run"]:
            logger.info(f"DRY RUN: Would rename {file_info.original_path} -> {file_info.new_path}")
            return True
        try:
            if self.config["backup_originals"]:
                backup_dir = file_info.original_path.parent / self.config["backup_directory"]
                if not self.backup_file(file_info.original_path, backup_dir):
                    logger.warning(f"Backup failed for {file_info.original_path}, skipping rename")
                    return False
            file_info.new_path.parent.mkdir(parents=True, exist_ok=True)
            file_info.original_path.rename(file_info.new_path)
            logger.info(f"Renamed: {file_info.original_path.name} -> {file_info.new_path.name}")
            self.stats.files_renamed += 1
            return True
        except Exception as e:
            logger.error(f"Error renaming {file_info.original_path}: {e}")
            self.stats.errors_encountered += 1
            return False

    def scan_directory(self, directory: Path, patterns: List[str] = None) -> List[FileInfo]:
        files = []
        if not directory.exists():
            logger.error(f"Directory does not exist: {directory}")
            return files
        logger.info(f"Scanning directory: {directory}")
        try:
            if patterns:
                for pattern in patterns:
                    files.extend(directory.rglob(pattern))
            else:
                files.extend(directory.rglob("*"))
            file_paths = [f for f in files if f.is_file()]
            logger.info(f"Found {len(file_paths)} files to process")
            file_infos = []
            for file_path in file_paths:
                try:
                    file_info = FileInfo(
                        original_path=file_path,
                        file_size=file_path.stat().st_size
                    )
                    if self.config["extract_metadata"]:
                        file_info.metadata = self.extract_metadata(file_path)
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
        processed = filename
        if self.config["sanitize_filenames"]:
            processed = self.sanitize_filename(processed)
        if self.config["normalize_extensions"]:
            processed = self.normalize_extension(processed)
        if self.config["translate_filenames"]:
            processed = self.translate_filename(processed)
        return processed

    def process_files(self, files: List[FileInfo]) -> None:
        logger.info(f"Processing {len(files)} files...")
        use_tqdm = tqdm is not None and self.config.get("verbose", False)
        bar = tqdm(total=len(files), desc="Processing files") if use_tqdm else None
        with ThreadPoolExecutor(max_workers=self.config["max_workers"]) as executor:
            future_to_file = {}
            for file_info in files:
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
        if self.config["process_series"]:
            self.series_groups = self.group_series_files(files)
            if self.series_groups:
                logger.info(f"Found {len(self.series_groups)} series groups")

    def _process_single_file(self, file_info: FileInfo) -> None:
        original_name = file_info.original_path.name
        processed_name = self.process_filename(original_name)
        if processed_name != original_name:
            file_info.new_path = file_info.original_path.parent / processed_name
            file_info.processing_notes.append(f"Renamed: {original_name} -> {processed_name}")
            if self.apply_filename_changes(file_info):
                logger.debug(f"Successfully processed: {original_name}")
            else:
                logger.warning(f"Failed to process: {original_name}")
        else:
            logger.debug(f"No changes needed: {original_name}")

    def process_directory(self, directory: str, patterns: List[str] = None) -> ProcessingStats:
        directory_path = Path(directory)
        if not directory_path.exists():
            logger.error(f"Directory does not exist: {directory}")
            return self.stats
        
        # Initialize portable manager if available
        portable_manager = None
        if PortableManager:
            portable_manager = PortableManager()
            portable_manager.get_temp_directory()  # Ensure temp directory exists
        
        # Initialize notification manager if available
        notification_manager = None
        if NotificationManager:
            notification_manager = NotificationManager(self.config)
            notification_manager.notify_start(str(directory_path), self.config)
        
        logger.info(f"Starting filename processing for: {directory}")
        logger.info(f"Configuration: {self.config}")
        self.stats.start_time = time.time()
        
        try:
            files = self.scan_directory(directory_path, patterns)
            if not files:
                logger.warning("No files found to process")
                return self.stats
            
            self.process_files(files)
            self.processed_files = files
            
            # Generate reports if OutputFormatter is available
            if OutputFormatter:
                self._generate_reports(files)
            
            # Send completion notification
            if notification_manager:
                notification_manager.notify_completion(self._get_stats_dict(), self.config)
            
        except Exception as e:
            logger.error(f"Error during processing: {e}")
            self.stats.errors_encountered += 1
            
            # Send error notification
            if notification_manager:
                notification_manager.notify_error(str(e), self.config)
        
        finally:
            self.stats.end_time = time.time()
            self._log_final_stats()
            
            # Cleanup portable manager
            if portable_manager:
                portable_manager.cleanup()
        
        return self.stats
    
    def _generate_reports(self, files: List[FileInfo]) -> None:
        """Generate output reports in multiple formats."""
        try:
            output_config = self.config.get('output', {})
            formats = output_config.get('formats', ['json'])
            output_dir = Path(output_config.get('directory', 'reports'))
            output_dir.mkdir(exist_ok=True)
            
            # Prepare report data
            report_data = {
                'stats': self._get_stats_dict(),
                'files': [self._file_info_to_dict(file_info) for file_info in files],
                'config': self.config,
                'timestamp': time.time()
            }
            
            # Create reports
            if create_report:
                reports = create_report(report_data, formats, output_dir)
                for format_type, report_path in reports.items():
                    logger.info(f"Generated {format_type.upper()} report: {report_path}")
            
        except Exception as e:
            logger.error(f"Failed to generate reports: {e}")
    
    def _get_stats_dict(self) -> Dict[str, Any]:
        """Convert stats to dictionary format."""
        return {
            'files_processed': self.stats.files_processed,
            'files_renamed': self.stats.files_renamed,
            'files_moved': self.stats.files_moved,
            'files_backed_up': self.stats.files_backed_up,
            'errors_encountered': self.stats.errors_encountered,
            'elapsed_time': self.stats.elapsed_time(),
            'files_per_second': self.stats.files_per_second()
        }
    
    def _file_info_to_dict(self, file_info: FileInfo) -> Dict[str, Any]:
        """Convert FileInfo to dictionary format."""
        return {
            'original_path': str(file_info.original_path),
            'new_path': str(file_info.new_path) if file_info.new_path else str(file_info.original_path),
            'file_size': file_info.file_size,
            'processing_notes': file_info.processing_notes,
            'metadata': file_info.metadata,
            'series_info': file_info.series_info
        }

    def _log_final_stats(self) -> None:
        stats = self.stats
        logger.info("=" * 60)
        logger.info("PROCESSING COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Files processed: {stats.files_processed}")
        logger.info(f"Files renamed: {stats.files_renamed}")
        logger.info(f"Errors encountered: {stats.errors_encountered}")
        logger.info(f"Processing time: {stats.elapsed_time():.2f} seconds")
        logger.info(f"Processing rate: {stats.files_per_second():.2f} files/second")
        logger.info("=" * 60)
