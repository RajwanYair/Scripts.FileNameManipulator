# Changelog

## v2.0.0 (Production Release) - September 10, 2025

### Major Changes
- **Removed duplicate detection** - Focused on filename manipulation only
- **Production-ready architecture** - Modular design with clean separation
- **Cross-platform support** - Tested on Windows, Linux, macOS, WSL
- **External configuration** - YAML/JSON configs with environment variables

### New Features
- Modular project structure (`src/`, `config/`, `docs/`, etc.)
- ConfigManager with environment variable substitution
- Platform-specific installation scripts (`scripts/install.bat`, `scripts/install.sh`)
- Comprehensive documentation and API reference
- Project verification script (`verify_project.py`)
- Progress tracking with tqdm integration
- Production-grade error handling and logging

### Improvements
- **Performance**: Multi-threaded processing with configurable workers
- **Safety**: Dry-run mode and automatic backup creation
- **Usability**: Clear CLI interface with helpful error messages
- **Maintainability**: Clean code structure with type hints
- **Documentation**: Complete docs for configuration and API

### Configuration Changes
- Removed `remove_duplicates`, `handle_password_files` options
- Removed `duplicate_detection` section entirely
- Simplified config structure for core filename operations
- Added support for YAML and JSON formats
- Environment variable substitution with `${VAR}` syntax

### API Changes
- Removed all duplicate-related methods and classes
- Simplified `ProcessingStats` and `FileInfo` data classes
- Updated `FilenameProcessor` constructor to require config dict
- Added `ConfigManager` for configuration handling

### Platform Support
- **Windows**: PowerShell and Command Prompt support
- **Linux**: Full compatibility with standard distributions
- **macOS**: Native support with proper path handling
- **WSL**: Windows Subsystem for Linux compatibility

### Dependencies
- Added `pyyaml` for YAML configuration support
- Optional `tqdm` for progress bar display
- Maintained minimal dependency footprint

### Breaking Changes
- Configuration file format changed (removed duplicate settings)
- API methods related to duplicates removed
- CLI options `--no-duplicates` removed
- Some internal class structures simplified

## v1.0.0 (Initial Release)
- Monolithic script with all features
- Built-in configuration dictionary
- Basic filename processing capabilities
- Duplicate detection and handling
- Series detection and organization
