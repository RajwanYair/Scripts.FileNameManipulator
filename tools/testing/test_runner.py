#!/usr/bin/env python3
"""
Universal Project - Test Runner
Cross-platform test execution for the Universal Project Enhancement Framework
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

def get_project_root():
    """Get the project root directory"""
    current = Path(__file__).parent
    while current.parent != current:
        if (current / "filename_manipulator.py").exists():
            return current
        current = current.parent
    return Path.cwd()

def run_python_command(script_path, args=None, cwd=None):
    """Run a Python script with proper cross-platform handling"""
    if cwd is None:
        cwd = get_project_root()
    
    # Determine Python executable
    python_cmd = "python3" if os.name != "nt" else "python"
    
    # Build command
    cmd = [python_cmd, str(script_path)]
    if args:
        cmd.extend(args)
    
    print(f"Running: {' '.join(cmd)}")
    print(f"Working directory: {cwd}")
    print("-" * 50)
    
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=False, text=True)
        return result.returncode == 0
    except Exception as e:
        print(f"Error running {script_path}: {e}")
        return False

def test_main_functionality():
    """Test main entry point functionality"""
    project_root = get_project_root()
    main_script = project_root / "filename_manipulator.py"
    
    print("Testing Main Entry Point Functionality")
    print("=" * 60)
    
    tests = [
        (["--help"], "Help command"),
        (["info"], "System info"),
        (["config", "show"], "Configuration display"),
        (["monitoring", "status"], "Monitoring status"),
        (["performance", "stats"], "Performance stats"),
    ]
    
    results = []
    for test_args, description in tests:
        print(f"\nTesting: {description}")
        print(f"Command: {test_args}")
        success = run_python_command(main_script, test_args)
        results.append((description, success))
        print(f"Result: {'✓ PASS' if success else '✗ FAIL'}")
    
    return results

def test_cross_platform_compatibility():
    """Test cross-platform compatibility"""
    project_root = get_project_root()
    
    print("\nTesting Cross-Platform Compatibility")
    print("=" * 60)
    
    # Test platform detection
    import platform
    print(f"Platform: {platform.system()}")
    print(f"Python: {sys.version}")
    print(f"Architecture: {platform.machine()}")
    
    # Test path handling
    test_paths = [
        project_root / "src",
        project_root / "config",
        project_root / "tools"
    ]
    
    path_results = []
    for path in test_paths:
        exists = path.exists()
        print(f"Path {path}: {'✓ EXISTS' if exists else '✗ MISSING'}")
        path_results.append((str(path), exists))
    
    return path_results

def test_performance_optimization():
    """Test performance optimization features"""
    project_root = get_project_root()
    main_script = project_root / "filename_manipulator.py"
    
    print("\nTesting Performance Optimization")
    print("=" * 60)
    
    perf_tests = [
        (["performance", "cache", "stats"], "Cache statistics"),
        (["performance", "test", "--demo"], "Performance demo"),
    ]
    
    results = []
    for test_args, description in perf_tests:
        print(f"\nTesting: {description}")
        success = run_python_command(main_script, test_args)
        results.append((description, success))
        print(f"Result: {'✓ PASS' if success else '✗ FAIL'}")
    
    return results

def test_monitoring_system():
    """Test monitoring and analytics system"""
    project_root = get_project_root()
    main_script = project_root / "filename_manipulator.py"
    
    print("\nTesting Monitoring and Analytics")
    print("=" * 60)
    
    monitoring_tests = [
        (["monitoring", "status"], "Monitoring status"),
        (["monitoring", "alerts", "list"], "Alert rules"),
        (["monitoring", "dashboard", "--days", "1"], "Dashboard generation"),
    ]
    
    results = []
    for test_args, description in monitoring_tests:
        print(f"\nTesting: {description}")
        success = run_python_command(main_script, test_args)
        results.append((description, success))
        print(f"Result: {'✓ PASS' if success else '✗ FAIL'}")
    
    return results

def run_legacy_tests():
    """Run legacy functionality tests"""
    project_root = get_project_root()
    legacy_script = project_root / "tools" / "legacy" / "filename_manipulator.py"
    
    print("\nTesting Legacy Compatibility")
    print("=" * 60)
    
    if not legacy_script.exists():
        print("Legacy script not found, skipping legacy tests")
        return []
    
    legacy_tests = [
        (["--help"], "Legacy help"),
        (["--version"], "Legacy version"),
    ]
    
    results = []
    for test_args, description in legacy_tests:
        print(f"\nTesting: {description}")
        success = run_python_command(legacy_script, test_args)
        results.append((description, success))
        print(f"Result: {'✓ PASS' if success else '✗ FAIL'}")
    
    return results

def generate_report(all_results):
    """Generate test report"""
    print("\n" + "=" * 80)
    print("TEST EXECUTION SUMMARY")
    print("=" * 80)
    
    total_tests = 0
    passed_tests = 0
    
    for category, results in all_results.items():
        print(f"\n{category}:")
        print("-" * len(category))
        
        for description, success in results:
            status = "✓ PASS" if success else "✗ FAIL"
            print(f"  {description:<40} {status}")
            total_tests += 1
            if success:
                passed_tests += 1
    
    print(f"\nOVERALL RESULTS:")
    print(f"  Total Tests: {total_tests}")
    print(f"  Passed: {passed_tests}")
    print(f"  Failed: {total_tests - passed_tests}")
    print(f"  Success Rate: {(passed_tests/total_tests)*100:.1f}%" if total_tests > 0 else "N/A")
    
    return passed_tests == total_tests

def main():
    """Main test runner function"""
    parser = argparse.ArgumentParser(description="Universal Project Test Runner")
    parser.add_argument("--quick", action="store_true", help="Run quick tests only")
    parser.add_argument("--full", action="store_true", help="Run full test suite")
    parser.add_argument("--legacy", action="store_true", help="Include legacy tests")
    parser.add_argument("--category", choices=["main", "performance", "monitoring", "legacy"],
                       help="Run specific test category")
    
    args = parser.parse_args()
    
    print("Universal Project Enhancement Framework - Test Runner")
    print("=" * 80)
    print(f"Platform: {sys.platform}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Working Directory: {get_project_root()}")
    print("=" * 80)
    
    all_results = {}
    
    # Run tests based on arguments
    if args.category == "main" or args.quick or args.full or not any([args.quick, args.full, args.legacy, args.category]):
        all_results["Main Functionality"] = test_main_functionality()
        all_results["Cross-Platform"] = test_cross_platform_compatibility()
    
    if args.category == "performance" or args.full:
        all_results["Performance Optimization"] = test_performance_optimization()
    
    if args.category == "monitoring" or args.full:
        all_results["Monitoring & Analytics"] = test_monitoring_system()
    
    if args.category == "legacy" or args.legacy or args.full:
        all_results["Legacy Compatibility"] = run_legacy_tests()
    
    # Generate final report
    success = generate_report(all_results)
    
    print(f"\nTest execution {'COMPLETED SUCCESSFULLY' if success else 'FAILED'}")
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
