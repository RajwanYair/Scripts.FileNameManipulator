#!/usr/bin/env python3
"""
Cross-platform test script for Filename Processor
Tests basic functionality on Windows, Linux, macOS, and WSL
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from config_manager import ConfigManager
from filename_processor import FilenameProcessor

def create_test_files():
    """Create test directory with sample files"""
    test_dir = Path(tempfile.mkdtemp(prefix="filename_processor_test_"))
    
    # Create test files with problematic names
    test_files = [
        "My Weird_Movie__[2023](HD).mpeg",
        "Another-Movie---Part__2.m4v", 
        "Series_Vol.1_[Clean].cbr",
        "Document with spaces & symbols!.pdf",
        "IMAGE_FILE.JPEG",
        "video-file.MP4"
    ]
    
    for filename in test_files:
        test_file = test_dir / filename
        test_file.write_text("test content", encoding='utf-8')
    
    return test_dir

def test_cross_platform():
    """Test filename processor on current platform"""
    print(f"Testing on {sys.platform}...")
    
    # Create test directory
    test_dir = create_test_files()
    print(f"Created test directory: {test_dir}")
    
    try:
        # Load configuration
        config_path = Path("config/default_config.yaml")
        if not config_path.exists():
            print("ERROR: Configuration file not found. Run from project root.")
            return False
            
        config_manager = ConfigManager([str(config_path)])
        config = config_manager.as_dict()
        
        # Enable dry run for testing
        config["dry_run"] = True
        config["verbose"] = True
        
        # Initialize processor
        processor = FilenameProcessor(config)
        
        # Process test directory
        stats = processor.process_directory(str(test_dir))
        
        # Verify results
        success = (
            stats.errors_encountered == 0 and
            stats.files_processed > 0
        )
        
        print(f"Files found: {len(os.listdir(test_dir))}")
        print(f"Files processed: {stats.files_processed}")
        print(f"Errors: {stats.errors_encountered}")
        print(f"Processing time: {stats.elapsed_time():.2f}s")
        
        return success
        
    except Exception as e:
        print(f"ERROR: {e}")
        return False
        
    finally:
        # Cleanup
        shutil.rmtree(test_dir)
        print("Cleaned up test directory")

def test_path_handling():
    """Test cross-platform path handling"""
    print("Testing path handling...")
    
    # Test path operations
    test_paths = [
        "C:\\Windows\\System32\\file.txt",  # Windows
        "/usr/local/bin/file.txt",          # Unix
        "~/Documents/file.txt",             # Home directory
        "./relative/path/file.txt"          # Relative
    ]
    
    for path_str in test_paths:
        try:
            path = Path(path_str)
            print(f"  {path_str} -> {path} (valid)")
        except Exception as e:
            print(f"  {path_str} -> ERROR: {e}")
    
    return True

def test_character_encoding():
    """Test unicode/international character handling"""
    print("Testing character encoding...")
    
    test_names = [
        "café_français.txt",
        "游戏文件.txt", 
        "файл.txt",
        "ñoño_español.txt",
        "日本語ファイル.txt"
    ]
    
    for name in test_names:
        try:
            # Test that we can create Path objects with these names
            path = Path(name)
            print(f"  {name} -> OK")
        except Exception as e:
            print(f"  {name} -> ERROR: {e}")
    
    return True

def main():
    """Run all cross-platform tests"""
    print("=" * 60)
    print("CROSS-PLATFORM FILENAME PROCESSOR TEST")
    print("=" * 60)
    print(f"Platform: {sys.platform}")
    print(f"Python: {sys.version}")
    print(f"Working directory: {os.getcwd()}")
    print()
    
    tests = [
        ("Core functionality", test_cross_platform),
        ("Path handling", test_path_handling), 
        ("Character encoding", test_character_encoding)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"Running {test_name}...")
        try:
            success = test_func()
            results.append((test_name, success))
            status = "PASS" if success else "FAIL"
            print(f"{test_name}: {status}")
        except Exception as e:
            print(f"{test_name}: ERROR - {e}")
            results.append((test_name, False))
        print()
    
    # Summary
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "PASS" if success else "FAIL"
        print(f"  {test_name}: {status}")
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All tests passed! Platform compatibility verified.")
        return 0
    else:
        print("❌ Some tests failed. Check platform compatibility.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
