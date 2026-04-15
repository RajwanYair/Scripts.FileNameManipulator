"""
Universal Project - Main Entry Point
Single unified entry point with performance optimization and enterprise features.
"""
import sys
import os
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from src.cli import cli_entry


def main():
    """Main entry point with performance optimization and monitoring."""
    try:
        # Initialize performance optimization and monitoring
        from src.core.performance import get_performance_optimizer
        from src.core.monitoring import get_monitoring_system
        from src.core.logging_framework import get_logger
        
        optimizer = get_performance_optimizer()
        monitoring = get_monitoring_system()
        logger = get_logger("filename_manipulator")
        
        logger.info("Universal Project starting with performance optimization and monitoring")
        
        # Start monitoring
        monitoring.start()
        
        # Run CLI
        exit_code = cli_entry.run()
        
        # Cleanup
        monitoring.stop()
        optimizer.cleanup()
        logger.info("Universal Project shutdown complete")
        
        sys.exit(exit_code)
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Fatal error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
