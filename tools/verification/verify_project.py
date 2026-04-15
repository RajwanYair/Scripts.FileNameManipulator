#!/usr/bin/env python3
"""
Enhanced Project Verification Script
Verifies all aspects of the production-ready filename manipulator
"""

import os
import sys
import importlib
import subprocess
from pathlib import Path
import tempfile

def check_dirs():
    """Check for required directory structure."""
    required = [
        "src", "src/output", "src/notifications", "src/utils",
        "config", "docs"
    ]
    missing = [d for d in required if not Path(d).exists()]
    if missing:
        print(f"❌ Missing directories: {missing}")
        return False
    print("✅ All required directories present")
    return True

def check_files():
    """Check for required files."""
    required = [
        "filename_manipulator.py",
        "requirements.txt", 
        "config/default_config.yaml",
        "config/default_config.json",
        "src/filename_manipulator.py",
        "src/config_manager.py",
        "src/output/formatter.py",
        "src/notifications/notify.py",
        "src/utils/portable.py",
        "docs/PRODUCTION_GUIDE.md",
        "docs/PROJECT_SPEC_PROMPT.md"
    ]
    missing = [f for f in required if not Path(f).exists()]
    if missing:
        print(f"❌ Missing files: {missing}")
        return False
    print("✅ All required files present")
    return True

def check_imports():
    """Check that all modules can be imported."""
    modules_to_test = [
        "src.config_manager",
        "src.filename_manipulator", 
        "src.output.formatter",
        "src.notifications.notify",
        "src.utils.portable"
    ]
    
    for module in modules_to_test:
        try:
            importlib.import_module(module)
            print(f"✅ Successfully imported {module}")
        except Exception as e:
            print(f"❌ Import error for {module}: {e}")
            return False
    
    print("✅ All modules import successfully")
    return True

def check_dependencies():
    """Check that required dependencies are available."""
    dependencies = ["yaml", "tqdm", "requests"]
    missing = []
    
    for dep in dependencies:
        try:
            importlib.import_module(dep)
        except ImportError:
            missing.append(dep)
    
    if missing:
        print(f"❌ Missing dependencies: {missing}")
        print("Run: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies available")
    return True

def test_configuration_loading():
    """Test configuration loading functionality."""
    try:
        from src.config_manager import ConfigManager
        
        # Test YAML loading
        config_manager = ConfigManager()
        config = config_manager.load_config("config/default_config.yaml")
        
        if not config:
            print("❌ Failed to load YAML configuration")
            return False
        
        # Test JSON loading
        json_config = config_manager.load_config("config/default_config.json")
        
        if not json_config:
            print("❌ Failed to load JSON configuration")
            return False
        
        print("✅ Configuration loading works")
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_filename_manipulator():
    """Test the core filename manipulator functionality."""
    try:
        from src.filename_manipulator import FilenameManipulator
        from src.config_manager import ConfigManager
        
        # Load configuration
        config_manager = ConfigManager()
        config = config_manager.load_config("config/default_config.yaml")
        
        # Initialize manipulator
        manipulator = FilenameManipulator(config)
        
        # Test filename sanitization
        test_filename = "test[file].txt"
        sanitized = manipulator.sanitize_filename(test_filename)
        
        if sanitized == test_filename:
            print("❌ Filename sanitization not working")
            return False
        
        print("✅ Filename manipulator works")
        return True
        
    except Exception as e:
        print(f"❌ Filename manipulator test failed: {e}")
        return False

def test_output_formatter():
    """Test the output formatter functionality."""
    try:
        from src.output.formatter import OutputFormatter
        
        formatter = OutputFormatter()
        test_data = {
            'stats': {'files_processed': 10, 'files_renamed': 5},
            'files': [{'original_path': 'test.txt', 'new_path': 'test_renamed.txt'}]
        }
        
        # Test JSON formatting
        json_output = formatter.format_output(test_data, 'json')
        if not json_output or 'files_processed' not in json_output:
            print("❌ JSON formatting failed")
            return False
        
        # Test summary formatting
        summary_output = formatter.format_output(test_data, 'summary')
        if not summary_output or 'Files Processed' not in summary_output:
            print("❌ Summary formatting failed")
            return False
        
        print("✅ Output formatter works")
        return True
        
    except Exception as e:
        print(f"❌ Output formatter test failed: {e}")
        return False

def test_portable_manager():
    """Test the portable manager functionality."""
    try:
        from src.utils.portable import PortableManager
        
        manager = PortableManager()
        
        # Test temp directory creation
        temp_dir = manager.get_temp_directory()
        if not temp_dir or not Path(temp_dir).exists():
            print("❌ Temp directory creation failed")
            return False
        
        # Test cache directory
        cache_dir = manager.get_cache_directory()
        if not cache_dir:
            print("❌ Cache directory detection failed")
            return False
        
        print("✅ Portable manager works")
        return True
        
    except Exception as e:
        print(f"❌ Portable manager test failed: {e}")
        return False

def test_notifications():
    """Test notification system (basic functionality)."""
    try:
        from src.notifications.notify import NotificationManager
        
        # Test with empty config (should not fail)
        manager = NotificationManager({})
        
        # This should not raise an exception
        result = manager.send_notification("Test", "Test message")
        
        print("✅ Notification system works")
        return True
        
    except Exception as e:
        print(f"❌ Notification system test failed: {e}")
        return False

def test_integration():
    """Test full integration with a temporary directory."""
    try:
        from src.filename_manipulator import FilenameManipulator
        from src.config_manager import ConfigManager
        
        # Create temporary test directory
        with tempfile.TemporaryDirectory() as temp_dir:
            test_dir = Path(temp_dir) / "test_files"
            test_dir.mkdir()
            
            # Create test files
            test_files = [
                "test[file].txt",
                "another_file.jpeg",
                "document file.pdf"
            ]
            
            for filename in test_files:
                (test_dir / filename).write_text("test content")
            
            # Load configuration and set dry run
            config_manager = ConfigManager()
            config = config_manager.load_config("config/default_config.yaml")
            config['dry_run'] = True  # Don't actually rename files
            
            # Process directory
            manipulator = FilenameManipulator(config)
            stats = manipulator.process_directory(str(test_dir))
            
            if stats.files_processed == 0:
                print("❌ Integration test failed - no files processed")
                return False
            
            print("✅ Integration test passed")
            return True
            
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False

def check_docs():
    """Check documentation files."""
    required = [
        "PRODUCTION_GUIDE.md", 
        "PROJECT_SPEC_PROMPT.md"
    ]
    docs_path = Path("docs")
    missing = [f for f in required if not (docs_path / f).exists()]
    
    if missing:
        print(f"❌ Missing documentation: {missing}")
        return False
    
    print("✅ All required documentation present")
    return True

def main():
    """Run all verification checks."""
    print("🔍 FILENAME MANIPULATOR PROJECT VERIFICATION")
    print("=" * 50)
    
    checks = [
        ("Directory structure", check_dirs),
        ("Required files", check_files),
        ("Dependencies", check_dependencies),
        ("Module imports", check_imports),
        ("Configuration loading", test_configuration_loading),
        ("Filename manipulator", test_filename_manipulator),
        ("Output formatter", test_output_formatter),
        ("Portable manager", test_portable_manager),
        ("Notification system", test_notifications),
        ("Integration test", test_integration),
        ("Documentation", check_docs),
    ]
    
    passed = 0
    total = len(checks)
    
    for check_name, check_func in checks:
        print(f"\n🔸 {check_name}...")
        try:
            if check_func():
                passed += 1
            else:
                print(f"   Failed: {check_name}")
        except Exception as e:
            print(f"   Error in {check_name}: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 VERIFICATION SUMMARY")
    print(f"   Passed: {passed}/{total}")
    print(f"   Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("🎉 ALL CHECKS PASSED! Project is production-ready.")
        return True
    else:
        print("⚠️  Some checks failed. Review the issues above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
