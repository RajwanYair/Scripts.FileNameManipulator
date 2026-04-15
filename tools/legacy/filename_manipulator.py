#!/usr/bin/env python3
"""
Legacy Filename Manipulator Wrapper
Simple wrapper that redirects to the main Universal Project while maintaining compatibility
"""

import sys
import subprocess
from pathlib import Path

def main():
    """Main wrapper function"""
    print("Legacy Filename Manipulator")
    print("=" * 40)
    print("This legacy script has been integrated into the Universal Project.")
    print("For full functionality, please use the main entry point:")
    print()
    print("  python filename_manipulator.py --help")
    print()
    print("Legacy command mapping:")
    print("  filename_manipulator.py --help     -> filename_manipulator.py --help")
    print("  filename_manipulator.py --version  -> filename_manipulator.py --version")
    print()
    
    # Get project root (two levels up from this script)
    project_root = Path(__file__).parent.parent.parent
    main_script = project_root / "filename_manipulator.py"
    
    if "--help" in sys.argv:
        print("Legacy Help - Redirecting to main application...")
        try:
            subprocess.run([sys.executable, str(main_script), "--help"])
        except Exception as e:
            print(f"Error running main application: {e}")
        return
    
    if "--version" in sys.argv:
        print("Legacy Version - Redirecting to main application...")
        try:
            subprocess.run([sys.executable, str(main_script), "--version"])
        except Exception as e:
            print(f"Error running main application: {e}")
        return
    
    print("For directory processing functionality, please use:")
    print("  python filename_manipulator.py info")
    print("  python filename_manipulator.py config show")
    print()
    print("The legacy standalone functionality has been replaced with")
    print("the enterprise-grade Universal Project Enhancement Framework.")

if __name__ == "__main__":
    main()
