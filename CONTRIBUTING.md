# Contributing to This Project

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to this project.

## 📋 Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [How to Contribute](#how-to-contribute)
- [Pull Request Process](#pull-request-process)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Documentation](#documentation)

## 📜 Code of Conduct

This project adheres to a Code of Conduct that all contributors are expected to follow. Please be respectful and professional in all interactions.

## 🚀 Getting Started

1. **Fork the repository**
2. **Clone your fork**:

   ```bash
   git clone https://github.com/YOUR-USERNAME/PROJECT-NAME.git
   cd PROJECT-NAME
   ```

3. **Set up development environment** (see below)

## 💻 Development Setup

### Prerequisites

- Python 3.10 or higher
- Git
- Virtual environment tool (venv, conda, etc.)

### Installation

1. Create a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

2. Install dependencies:

   ```bash
   pip install -r deployment/requirements.txt
   pip install -r requirements-dev.txt  # Development dependencies
   ```

3. Install pre-commit hooks:

   ```bash
   pip install pre-commit
   pre-commit install
   ```

4. Run tests to verify setup:

   ```bash
   pytest tools/testing/unit/ -v
   ```

## 🤝 How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](../../issues)
2. If not, create a new issue with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details (OS, Python version, etc.)
   - Error messages or logs

### Suggesting Enhancements

1. Check if the enhancement has been suggested in [Issues](../../issues)
2. Create a new issue with:
   - Clear title and description
   - Use case and benefits
   - Proposed implementation (if applicable)

### Contributing Code

1. **Create a branch**:

   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/bug-description
   ```

2. **Make your changes**:
   - Follow coding standards (see below)
   - Add tests for new functionality
   - Update documentation as needed

3. **Test your changes**:

   ```bash
   # Run unit tests
   pytest tools/testing/unit/ -v
   
   # Run integration tests
   pytest tools/testing/integration/ -v
   
   # Check code coverage
   pytest --cov=src --cov-report=term-missing
   
   # Run linting
   flake8 src/ tools/
   black --check src/ tools/
   mypy src/
   ```

4. **Commit your changes**:

   ```bash
   git add .
   git commit -m "feat: add new feature" # or "fix: resolve bug"
   ```

   Use [Conventional Commits](https://www.conventionalcommits.org/):
   - `feat:` - New feature
   - `fix:` - Bug fix
   - `docs:` - Documentation changes
   - `test:` - Test additions/changes
   - `refactor:` - Code refactoring
   - `perf:` - Performance improvements
   - `chore:` - Maintenance tasks

5. **Push to your fork**:

   ```bash
   git push origin feature/your-feature-name
   ```

6. **Create a Pull Request** (see below)

## 🔄 Pull Request Process

1. **Before submitting**:
   - ✅ All tests pass
   - ✅ Code follows style guidelines
   - ✅ New tests added for new functionality
   - ✅ Documentation updated
   - ✅ No merge conflicts with main branch

2. **PR Description should include**:
   - Summary of changes
   - Related issue number (if applicable)
   - Type of change (feature, bugfix, etc.)
   - Testing performed
   - Screenshots (if UI changes)

3. **After submitting**:
   - Respond to review comments
   - Make requested changes
   - Ensure CI/CD checks pass

4. **Merging**:
   - Requires approval from at least one maintainer
   - All CI checks must pass
   - No unresolved conversations

## 🎨 Coding Standards

### Python Style Guide

- Follow [PEP 8](https://pep8.org/)
- Use [Black](https://black.readthedocs.io/) for formatting (line length: 100)
- Use [isort](https://pycqa.github.io/isort/) for import sorting
- Use type hints where applicable

### Code Organization

```python
"""Module docstring describing purpose."""

# Standard library imports
import os
import sys

# Third-party imports
import pytest
import yaml

# Local imports
from src.core import config_loader
from src.utils import helpers


class MyClass:
    """Class docstring."""
    
    def __init__(self, param: str):
        """Initialize with parameter."""
        self.param = param
    
    def method(self) -> str:
        """Method docstring with return type."""
        return f"Result: {self.param}"
```

### Documentation

- Use Google-style docstrings
- Document all public functions, classes, and methods
- Include examples for complex functionality
- Keep comments up-to-date with code changes

## 🧪 Testing Guidelines

### Test Structure

```
tools/testing/
├── unit/           # Unit tests (fast, isolated)
├── integration/    # Integration tests (slower, multiple components)
└── performance/    # Performance benchmarks
```

### Writing Tests

- **One test, one assertion** (when possible)
- Use descriptive test names: `test_should_return_true_when_input_is_valid`
- Use fixtures for common setup
- Mock external dependencies
- Aim for 95%+ code coverage

### Test Example

```python
import pytest
from src.module import function_to_test


class TestFunctionName:
    """Test suite for function_to_test."""
    
    @pytest.fixture
    def sample_data(self):
        """Provide sample test data."""
        return {"key": "value"}
    
    def test_should_process_valid_input(self, sample_data):
        """Test that function handles valid input correctly."""
        result = function_to_test(sample_data)
        assert result is not None
        assert result["key"] == "processed_value"
    
    def test_should_raise_error_on_invalid_input(self):
        """Test that function raises appropriate error."""
        with pytest.raises(ValueError):
            function_to_test(None)
```

## 📚 Documentation

### Updating Documentation

When making changes, update:

- Code docstrings
- README.md (if user-facing changes)
- `.github/docs/` (if developer documentation needed)
- CHANGELOG.md (following [Keep a Changelog](https://keepachangelog.com/))

### Documentation Standards

- Use Markdown for all documentation
- Include code examples
- Keep language clear and concise
- Add diagrams for complex workflows (use Mermaid or PlantUML)

## 🏆 Recognition

Contributors will be recognized in:

- CONTRIBUTORS.md file
- Release notes
- Project README

## 📞 Getting Help

- **Questions**: Open a [Discussion](../../discussions)
- **Bugs**: Open an [Issue](../../issues)
- **Security**: See [SECURITY.md](SECURITY.md)

## 📄 License

By contributing, you agree that your contributions will be licensed under the same license as the project.

---

Thank you for contributing! 🎉
