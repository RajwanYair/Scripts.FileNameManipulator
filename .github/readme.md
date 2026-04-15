# .github Directory

This directory contains GitHub-specific configuration and documentation following standard GitHub repository structure.

## 📁 Directory Structure

```
.github/
├── docs/                           # Development & technical documentation
│   ├── INDEX.md                   # Documentation index
│   ├── ARCHITECTURE.md            # System architecture
│   ├── ROADMAP.md                 # Development roadmap summary
│   ├── ROADMAP_DETAILED.md        # Detailed sprint plans
│   ├── SPRINTS.md                 # Current sprint details
│   └── ENHANCEMENT_REPORT.md      # Recent improvements
│
├── workflows/                      # GitHub Actions CI/CD
│   └── ci.yml                     # Main CI/CD pipeline
│
├── ISSUE_TEMPLATE/                # Issue templates
│   ├── bug_report.md              # Bug report template
│   └── feature_request.md         # Feature request template
│
├── PULL_REQUEST_TEMPLATE.md       # PR template
└── README.md                      # This file
```

## 📚 Documentation

### For Users

- Start with the main [README.md](../README.md)
- See [docs/QUICK_START.md](../docs/QUICK_START.md) for setup
- Check [docs/CONFIGURATION.md](../docs/CONFIGURATION.md) for options

### For Contributors

- Read [CONTRIBUTING.md](../CONTRIBUTING.md) first
- Review [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for design
- Check [docs/ROADMAP.md](docs/ROADMAP.md) for upcoming work

### For Maintainers

- Review [docs/SPRINTS.md](docs/SPRINTS.md) for current sprint
- See [docs/ENHANCEMENT_REPORT.md](docs/ENHANCEMENT_REPORT.md) for recent work
- Check CI/CD in [workflows/ci.yml](workflows/ci.yml)

## 🔧 GitHub Features

### Automated Workflows

The CI/CD pipeline (`.github/workflows/ci.yml`) automatically:

- ✅ Runs tests on push/PR
- ✅ Tests on multiple platforms (Windows, Linux, macOS)
- ✅ Tests with multiple Python versions (3.10-3.13)
- ✅ Runs linting and type checking
- ✅ Performs security scanning
- ✅ Generates code coverage reports
- ✅ Builds Docker images
- ✅ Runs performance benchmarks

### Issue Management

Use the templates in `.github/ISSUE_TEMPLATE/`:

- **Bug Reports**: For reporting bugs and issues
- **Feature Requests**: For suggesting new features

### Pull Requests

Use `.github/PULL_REQUEST_TEMPLATE.md` when creating PRs.

## 🎯 Standard GitHub Practices

This repository follows standard GitHub conventions:

1. **Documentation Organization**:
   - User docs in `docs/`
   - Developer docs in `.github/docs/`
   - Root-level files (CONTRIBUTING, SECURITY, etc.)

2. **Issue Templates**: Help users report bugs and request features consistently

3. **PR Templates**: Ensure all PRs have necessary information

4. **Automated CI/CD**: GitHub Actions for quality assurance

5. **Branch Protection**: Main branch requires reviews and passing tests

6. **Release Management**: Semantic versioning with changelogs

## 📝 Maintenance

### Updating Documentation

When updating documentation:

1. Keep user-facing docs in `docs/`
2. Keep technical/developer docs in `.github/docs/`
3. Update the documentation index in `.github/docs/INDEX.md`
4. Follow Markdown best practices

### Updating Workflows

When modifying CI/CD:

1. Test changes in a fork first
2. Update workflow documentation
3. Ensure backward compatibility
4. Document any new requirements

## 🔗 Related Files

- [CONTRIBUTING.md](../CONTRIBUTING.md) - Contribution guidelines
- [SECURITY.md](../SECURITY.md) - Security policy
- [LICENSE](../LICENSE) - Project license (if exists)
- [README.md](../README.md) - Main project README

---

**Standard Reference**: This structure follows [GitHub's documentation best practices](https://docs.github.com/en/communities)
