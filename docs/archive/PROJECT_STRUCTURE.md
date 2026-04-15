# Universal Project Enhancement Framework v9.0.0

## Project Structure

This document describes the clean, organized structure of the Universal Project Enhancement Framework.

## Root Directory Structure

```text
📁 Universal Project Root/
├── 📄 main_entry_point.py          # 🎯 MAIN EXECUTABLE - Single entry point
├── 📄 README.md                    # Primary documentation
├── 📄 requirements.txt             # Python dependencies
├── 📄 setup.py                     # Package installation
├── 📄 PRODUCTION_SUMMARY.md        # Production deployment guide
│
├── 📁 src/                          # Core application source code
│   ├── 📁 cli/                     # Command-line interface
│   ├── 📁 core/                    # Core functionality modules
│   ├── 📁 integrations/            # API and web interfaces
│   ├── 📁 notifications/           # Notification systems
│   ├── 📁 output/                  # Output formatting and templates
│   └── 📁 utils/                   # Utility modules
│
├── 📁 config/                       # Configuration files
│   ├── 📄 default_config.json      # Default JSON configuration
│   └── 📄 default_config.yaml      # Default YAML configuration
│
├── 📁 docs/                         # Comprehensive documentation
│   ├── 📄 API.md                   # API documentation
│   ├── 📄 CHANGELOG.md             # Version history
│   ├── 📄 CONFIGURATION.md         # Configuration guide
│   ├── 📄 PRODUCTION_GUIDE.md      # Production deployment
│   └── 📄 README.md                # Documentation index
│
├── 📁 examples/                     # Usage examples and demos
│   └── 📄 basic_usage.py           # Basic usage demonstration
│
├── 📁 tools/                        # Development and utility tools
│   ├── 📁 legacy/                  # Legacy compatibility scripts
│   │   ├── 📄 filename_manipulator.py  # Legacy standalone version
│   │   └── 📄 pre_post_hooks.py       # Legacy hooks system
│   ├── 📁 testing/                 # Test suites and runners
│   │   ├── 📄 test_runner.py           # Cross-platform test runner
│   │   ├── 📄 test_monitoring.py       # Monitoring system tests
│   │   ├── 📄 test_performance.py      # Performance tests
│   │   └── 📄 test_*.py               # Additional test files
│   └── 📁 verification/            # Project verification
│       └── 📄 verify_project.py        # Project integrity checker
│
├── 📁 deployment/                   # Deployment and distribution
│   ├── 📁 docker/                  # Docker containerization
│   ├── 📁 installers/              # Cross-platform installers
│   └── 📁 ci-cd/                   # CI/CD pipeline configuration
│
├── 📁 scripts/                      # Installation and setup scripts
│   ├── 📄 install.bat              # Windows installation
│   └── 📄 install.sh               # Unix/Linux installation
│
├── 📁 web/                          # Web interface components
│   └── 📄 dashboard.html           # Web dashboard template
│
├── 📁 reports/                      # Generated reports and logs
│   └── 📄 *.json                   # Runtime reports
│
└── 📁 .github/                     # GitHub automation
    └── 📁 workflows/               # CI/CD workflows
```

## Key Design Principles

### 🎯 Single Entry Point
- **`main_entry_point.py`** is the ONLY executable in the root directory
- All functionality accessible through unified CLI interface
- No script clutter in root directory

### 📁 Logical Organization
- **`src/`** - All source code, organized by functional area
- **`tools/`** - Development utilities, testing, and legacy compatibility
- **`config/`** - Configuration files and templates
- **`docs/`** - Comprehensive documentation
- **`deployment/`** - Production deployment resources

### 🔄 Cross-Platform Compatibility
- All scripts designed for Windows and WSL/Linux compatibility
- Platform-specific handling in core utilities
- Unified test runner for cross-platform validation

### 🧹 Clean Structure
- No duplicate files or redundant scripts
- Legacy functionality preserved in `tools/legacy/`
- Clear separation of concerns across directories

## Usage

### Main Application
```bash
# All functionality through single entry point
python main_entry_point.py --help
python main_entry_point.py info
python main_entry_point.py monitoring status
python main_entry_point.py performance stats
```

### Development and Testing
```bash
# Cross-platform test runner
python tools/testing/test_runner.py --quick
python tools/testing/test_runner.py --full

# Legacy compatibility
python tools/legacy/filename_manipulator.py --help

# Project verification
python tools/verification/verify_project.py
```

### Configuration
```bash
# Configuration management
python main_entry_point.py config show
python main_entry_point.py config validate
```

## Cross-Platform Notes

- **Windows**: Use `python` command
- **WSL/Linux**: Use `python3` command  
- **Paths**: All internal paths use `pathlib.Path` for cross-platform compatibility
- **Scripts**: Shell scripts (.sh) for Unix, batch files (.bat) for Windows

## Dependencies

See `requirements.txt` for complete dependency list. Core dependencies:
- `pyyaml` - Configuration file handling
- `psutil` - System monitoring
- `fastapi` - API framework
- `matplotlib` - Performance visualization

## Development Workflow

1. **Main Development**: Work in `src/` directory
2. **Testing**: Use `tools/testing/test_runner.py`
3. **Documentation**: Update `docs/` as needed
4. **Deployment**: Use resources in `deployment/`
5. **Verification**: Run `tools/verification/verify_project.py`

This structure ensures maintainability, clarity, and cross-platform compatibility while eliminating clutter and duplication.