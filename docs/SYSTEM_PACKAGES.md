# System Dependencies Installation Guide

This file documents which packages should be installed via system package managers (apt, yum, brew) versus pip.

## Philosophy

**Prefer system packages over pip when possible** because:
- Better integration with system updates
- Reduced security vulnerabilities through OS security patches
- Faster installation (pre-compiled binaries)
- Smaller virtual environments
- Better OS integration
- Centralized dependency management

## System Package Installation

### Debian/Ubuntu (apt)

```bash
#!/bin/bash
# Install system dependencies first
sudo apt-get update
sudo apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    python3-yaml \
    python3-requests \
    python3-jinja2 \
    python3-cryptography \
    python3-psutil \
    python3-matplotlib \
    python3-pandas \
    python3-numpy \
    python3-pytest \
    python3-flask
```

### RHEL/CentOS/Fedora (yum/dnf)

```bash
#!/bin/bash
sudo yum install -y \
    python3 \
    python3-pip \
    python3-virtualenv \
    python3-pyyaml \
    python3-requests \
    python3-jinja2 \
    python3-cryptography \
    python3-psutil \
    python3-pytest
```

### macOS (brew)

```bash
#!/bin/bash
brew install python3
# Most Python packages on macOS need to be installed via pip
```

### Windows

Use Python installer from python.org, then install packages via pip.

## pip Package Installation (requirements.txt)

Only install via pip when:
1. Package not available in system repositories
2. Specific version required (newer than system package)
3. Python-specific package with no system equivalent

```txt
# ============================================================================
# FILENAME MANIPULATOR - Python Dependencies
# ============================================================================
# 
# INSTALLATION PHILOSOPHY:
# - Use system packages (apt) for stable, core dependencies
# - Use pip only for packages not available via apt or requiring specific versions
#
# RECOMMENDED INSTALLATION ORDER:
# 1. Install system packages first (see docs/SYSTEM_PACKAGES.md)
# 2. Then install pip packages: pip3 install -r requirements.txt --user
#
# ============================================================================

# ----------------------------------------------------------------------------
# Core Application Dependencies
# ----------------------------------------------------------------------------

# Progress bars and CLI utilities
tqdm>=4.65.0
# Note: Not available via apt, must use pip

# ----------------------------------------------------------------------------
# Configuration Management
# ----------------------------------------------------------------------------

# YAML configuration support
# PREFER: sudo apt install python3-yaml
# pyyaml>=6.0  # Commented out - use system package instead

# INI configuration support
# PREFER: Built-in to Python3
# configparser>=5.3.0  # Commented out - built-in module

# Secure credential storage
# NOTE: May need system package python3-keyring on some systems
keyring>=24.0.0

# ----------------------------------------------------------------------------
# Performance and Monitoring
# ----------------------------------------------------------------------------

# System monitoring and resource usage
# PREFER: sudo apt install python3-psutil
# psutil>=5.9.0  # Commented out - use system package instead

# Data visualization
# PREFER: sudo apt install python3-matplotlib
# matplotlib>=3.6.0  # Commented out - use system package instead

# Data analysis
# PREFER: sudo apt install python3-pandas
# pandas>=1.5.0  # Commented out - use system package instead

# Numerical computing
# PREFER: sudo apt install python3-numpy
# numpy>=1.24.0  # Commented out - use system package instead

# ----------------------------------------------------------------------------
# Web and API Framework
# ----------------------------------------------------------------------------

# Modern FastAPI framework (not in apt repos, use pip)
fastapi>=0.100.0
uvicorn[standard]>=0.22.0

# Template engine
# PREFER: sudo apt install python3-jinja2
# jinja2>=3.1.0  # Commented out - use system package instead

# HTTP client
# PREFER: sudo apt install python3-requests
# requests>=2.31.0  # Commented out - use system package instead

# Async file operations
aiofiles>=23.0.0

# ----------------------------------------------------------------------------
# Security and Authentication
# ----------------------------------------------------------------------------

# Cryptography (prefer system package when possible)
# PREFER: sudo apt install python3-cryptography
# cryptography>=41.0.0  # Commented out - use system package instead

# JWT tokens
python-jose[cryptography]>=3.3.0

# Password hashing
passlib[bcrypt]>=1.7.4

# ----------------------------------------------------------------------------
# Notifications (Optional)
# ----------------------------------------------------------------------------

# Email notifications (built-in smtplib is sufficient)
# No additional packages needed for basic email

# ----------------------------------------------------------------------------
# Testing and Quality Assurance
# ----------------------------------------------------------------------------

# Testing framework
# PREFER: sudo apt install python3-pytest
# pytest>=7.4.0  # Commented out - use system package instead

# Test coverage
coverage>=7.2.0
pytest-asyncio>=0.21.0

# Code formatting
black>=23.0.0

# Code linting
flake8>=6.0.0

# Security scanning
bandit>=1.7.0

# ----------------------------------------------------------------------------
# Export and Reporting
# ----------------------------------------------------------------------------

# Excel file support
openpyxl>=3.1.0

# PDF generation
reportlab>=4.0.0

# Interactive charts
plotly>=5.15.0

# ----------------------------------------------------------------------------
# Development and Build Tools
# ----------------------------------------------------------------------------

# Package building
setuptools>=68.0.0
wheel>=0.40.0
build>=0.10.0

# ============================================================================
# END OF REQUIREMENTS
# ============================================================================
```

## Package Mapping Reference

| Functionality | System Package (apt) | pip Package | Preference |
|--------------|---------------------|-------------|------------|
| YAML Support | python3-yaml | PyYAML | System |
| HTTP Client | python3-requests | requests | System |
| Templates | python3-jinja2 | Jinja2 | System |
| Cryptography | python3-cryptography | cryptography | System |
| System Monitoring | python3-psutil | psutil | System |
| Data Visualization | python3-matplotlib | matplotlib | System |
| Data Analysis | python3-pandas | pandas | System |
| Numerical Computing | python3-numpy | numpy | System |
| Testing | python3-pytest | pytest | System |
| Web Framework | python3-flask | Flask | System |
| FastAPI | N/A | fastapi | pip only |
| Progress Bars | N/A | tqdm | pip only |
| JWT Tokens | N/A | python-jose | pip only |
| Password Hashing | N/A | passlib | pip only |
| Async Files | N/A | aiofiles | pip only |
| Code Formatting | N/A | black | pip only |
| Code Linting | N/A | flake8 | pip only |
| Security Scanning | N/A | bandit | pip only |

## Installation Script

Create this as `tools/scripts/install_dependencies.sh`:

```bash
#!/bin/bash
set -e

echo "=================================="
echo "Filename Manipulator - Dependency Installation"
echo "=================================="

# Detect OS
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$ID
else
    echo "Cannot detect OS"
    exit 1
fi

echo "Detected OS: $OS"

# Install system packages
case $OS in
    ubuntu|debian)
        echo "Installing system dependencies via apt..."
        sudo apt-get update
        sudo apt-get install -y \
            python3 python3-pip python3-venv \
            python3-yaml python3-requests python3-jinja2 \
            python3-cryptography python3-psutil \
            python3-matplotlib python3-pandas python3-numpy \
            python3-pytest python3-flask
        ;;
    
    fedora|rhel|centos)
        echo "Installing system dependencies via yum/dnf..."
        sudo yum install -y \
            python3 python3-pip python3-virtualenv \
            python3-pyyaml python3-requests python3-jinja2 \
            python3-cryptography python3-psutil python3-pytest
        ;;
    
    *)
        echo "Unsupported OS: $OS"
        echo "Please install Python 3 manually"
        ;;
esac

# Install pip packages
echo ""
echo "Installing Python-specific packages via pip..."
pip3 install -r deployment/requirements.txt --user

echo ""
echo "=================================="
echo "Installation complete!"
echo "=================================="
```

## Verification

To verify which packages are installed via system vs pip:

```bash
# Check system packages
dpkg -l | grep python3-

# Check pip packages
pip3 list

# Check where a package is installed from
python3 -c "import yaml; print(yaml.__file__)"
# If path contains /usr/lib/python3 -> system package
# If path contains .local/lib/python3 -> pip package
```

## Best Practices

1. **Always install system packages first** before pip packages
2. **Use virtual environments** for development to isolate pip packages
3. **Document system dependencies** in README.md
4. **Keep requirements.txt minimal** - only packages not in system repos
5. **Test on clean systems** to verify installation works
6. **Update security patches** regularly for system packages

## For Developers

When adding new dependencies:

1. Check if available via `apt search python3-<package>`
2. If available, add to system package list
3. If not available, add to requirements.txt with comment explaining why
4. Update this document with the mapping
5. Test installation on clean system

## Migration from pip-only to System Packages

If you currently have packages installed via pip that should be system packages:

```bash
# 1. Note your currently installed pip packages
pip3 freeze > old_requirements.txt

# 2. Remove pip-installed packages that have system equivalents
pip3 uninstall pyyaml requests jinja2 cryptography psutil matplotlib pandas numpy pytest

# 3. Install system packages
sudo apt-get install python3-yaml python3-requests python3-jinja2 python3-cryptography python3-psutil python3-matplotlib python3-pandas python3-numpy python3-pytest

# 4. Install remaining pip packages
pip3 install -r deployment/requirements.txt --user
```

## Troubleshooting

### Package not found in system repos

Some systems have older package repositories. Solutions:
1. Use pip for that package (add to requirements.txt)
2. Enable additional repositories (universe, backports)
3. Use a newer OS version

### Version conflicts

If system package is too old:
1. Check if backports repository has newer version
2. Use pip to install specific version
3. Document the requirement in requirements.txt

### Virtual environments

To use system packages in virtual environments:

```bash
# Create venv with access to system packages
python3 -m venv --system-site-packages venv

# Activate
source venv/bin/activate

# Verify system packages are available
python -c "import yaml; print(yaml.__version__)"
```
