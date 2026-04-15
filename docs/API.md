# API Documentation

## ConfigManager Class

Handles loading, validation, and merging of configuration from YAML/JSON files.

### Methods

#### `__init__(config_paths=None)`
Initialize ConfigManager with optional config file paths.

#### `load_config(path: str) -> None`
Load configuration from YAML or JSON file.
- Supports environment variable substitution: `${ENV_VAR}`
- Validates file format and content
- Merges with existing configuration

#### `merge_config(override: Dict[str, Any]) -> None`
Merge another configuration dictionary.
- Recursively merges nested dictionaries
- Override values take precedence

#### `get(key, default=None)`
Get configuration value by key.
- Returns default if key not found
- Supports dot notation for nested keys

#### `as_dict() -> Dict[str, Any]`
Return complete configuration as dictionary.

### Example Usage
```python
from src.config_manager import ConfigManager

# Load default config
config_manager = ConfigManager(["config/default_config.yaml"])

# Override specific values
config_manager.merge_config({"dry_run": True, "verbose": True})

# Get final config
config = config_manager.as_dict()
```

## FilenameProcessor Class

Core filename processing logic.

### Methods

#### `__init__(config: Dict[str, Any])`
Initialize processor with configuration dictionary.

#### `sanitize_filename(filename: str) -> str`
Remove illegal characters and noise patterns from filename.
- Applies configurable regex patterns
- Handles platform-specific illegal characters
- Preserves file extensions

#### `normalize_extension(filename: str) -> str`
Standardize file extensions using mapping table.
- Maps common variants (.jpeg → .jpg)
- Case-insensitive matching
- Preserves original if no mapping exists

#### `translate_filename(filename: str) -> str`
Convert non-ASCII characters to English equivalents.
- Simple transliteration for common accented characters
- Removes untranslatable characters
- Optional preservation of original name

#### `detect_series_info(filename: str) -> Optional[Dict[str, str]]`
Extract series information from filename.
- Returns series name and number
- Supports multiple patterns (Volume, Season, Part, etc.)
- Zero-padded numbering for consistent sorting

#### `extract_metadata(file_path: Path) -> Dict[str, Any]`
Extract file metadata for processing decisions.
- Basic file statistics (size, dates)
- File type detection
- Extensible for format-specific metadata

#### `process_directory(directory: str, patterns: List[str] = None) -> ProcessingStats`
Main processing method for entire directories.
- Recursive file scanning
- Pattern-based filtering
- Multi-threaded processing
- Progress tracking and statistics

### Data Classes

#### `ProcessingStats`
Statistics tracking for processing operations.
```python
@dataclass
class ProcessingStats:
    files_processed: int = 0
    files_renamed: int = 0
    files_moved: int = 0
    files_backed_up: int = 0
    errors_encountered: int = 0
    start_time: float = 0.0
    end_time: float = 0.0
```

#### `FileInfo`
Information about files being processed.
```python
@dataclass
class FileInfo:
    original_path: Path
    new_path: Optional[Path] = None
    file_size: int = 0
    metadata: Dict[str, Any] = None
    series_info: Optional[Dict[str, str]] = None
    processing_notes: List[str] = None
```

## Command Line Interface

### Main Entry Point
`filename_manipulator.py` provides the CLI interface.

### Arguments
- `directory`: Target directory for processing
- `--patterns`: File patterns to match
- `--dry-run`: Preview mode
- `--verbose`: Detailed logging
- `--no-backup`: Disable backup creation
- `--translate`: Enable translation
- `--config`: Custom configuration file
- `--threads`: Thread count override

### Example Usage
```python
from src.config_manager import ConfigManager
from src.filename_processor import FilenameProcessor

# Programmatic usage
config_manager = ConfigManager(["config/default_config.yaml"])
config = config_manager.as_dict()

processor = FilenameProcessor(config)
stats = processor.process_directory("/path/to/files")

print(f"Processed {stats.files_processed} files")
print(f"Renamed {stats.files_renamed} files")
print(f"Processing took {stats.elapsed_time():.2f} seconds")
```

## Error Handling

All methods include comprehensive error handling:
- Configuration validation errors
- File system permission errors
- Invalid regex pattern errors
- Thread pool execution errors

Errors are logged with appropriate severity levels and include suggested remediation steps.
