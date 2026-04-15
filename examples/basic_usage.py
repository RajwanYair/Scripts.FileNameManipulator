"""
Basic usage examples for the Universal Project Framework enhanced filename manipulator.

This script demonstrates how to use the new framework features programmatically.
"""
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.core.config_loader import load_config, get_config_value
from src.core.logging_framework import setup_logging_from_config
from src.utils.cross_platform import get_platform_info, get_app_dirs

# Legacy example (maintained for compatibility)
def legacy_example():
    """Example using the legacy interface."""
    print("📜 Legacy Interface Example")
    print("-" * 40)
    
    try:
        from src.config_manager import ConfigManager
        from src.filename_processor import FilenameProcessor
        
        # Load config (YAML or JSON)
        config = ConfigManager(["config/default_config.yaml"]).as_dict()
        
        # Initialize processor
        processor = FilenameProcessor(config)
        
        print("✅ Legacy interface still works")
        print("   Use 'python filename_manipulator.py' for full legacy functionality")
        
    except ImportError as e:
        print(f"⚠️  Legacy interface components not found: {e}")


def main():
    """Demonstrate basic usage of the enhanced framework."""
    print("🚀 Universal Project Framework - Basic Usage Example")
    print("=" * 60)
    
    # 1. Load configuration
    print("\n📋 Loading Configuration...")
    try:
        config = load_config(environment="development")
        print(f"✅ Configuration loaded successfully")
        print(f"   App Name: {get_config_value(config, 'application.name')}")
        print(f"   Version: {get_config_value(config, 'application.version')}")
        print(f"   Environment: {get_config_value(config, 'application.environment')}")
    except Exception as e:
        print(f"❌ Configuration failed: {e}")
        return 1
    
    # 2. Setup logging
    print("\n📝 Setting up Logging...")
    try:
        logger = setup_logging_from_config(config)
        logger.info("Logging system initialized")
        print("✅ Logging configured successfully")
        print(f"   Level: {get_config_value(config, 'logging.level')}")
    except Exception as e:
        print(f"❌ Logging setup failed: {e}")
        return 1
    
    # 3. Get platform information
    print("\n💻 Platform Information...")
    try:
        platform_info = get_platform_info()
        print(f"✅ Platform detected: {platform_info.system}")
        print(f"   Architecture: {platform_info.machine} ({platform_info.architecture})")
        print(f"   Python: {platform_info.python_version}")
        if platform_info.is_wsl:
            print("   🐧 Running in WSL")
        if platform_info.is_docker:
            print("   🐳 Running in Docker")
    except Exception as e:
        print(f"❌ Platform detection failed: {e}")
        return 1
    
    # 4. Get application directories
    print("\n📁 Application Directories...")
    try:
        data_dir, config_dir, cache_dir = get_app_dirs("filename-manipulator")
        print(f"✅ Directories configured:")
        print(f"   Data: {data_dir}")
        print(f"   Config: {config_dir}")
        print(f"   Cache: {cache_dir}")
    except Exception as e:
        print(f"❌ Directory setup failed: {e}")
        return 1
    
    # 5. Demonstrate configuration access
    print("\n⚙️  Configuration Access Examples...")
    try:
        # Access nested configuration
        timeout = get_config_value(config, "network.timeout", 30)
        log_level = get_config_value(config, "logging.level", "INFO")
        
        print(f"✅ Configuration values:")
        print(f"   Network timeout: {timeout} seconds")
        print(f"   Logging level: {log_level}")
        
        # Try to access non-existent key with default
        custom_value = get_config_value(config, "custom.nonexistent", "default_value")
        print(f"   Custom value (with default): {custom_value}")
        
    except Exception as e:
        print(f"❌ Configuration access failed: {e}")
        return 1
    
    # 6. Logging examples
    print("\n📊 Logging Examples...")
    try:
        logger.info("This is an info message")
        logger.warning("This is a warning message", 
                      suggestions=["Check your configuration", "Review documentation"])
        logger.debug("This is a debug message", context="example_function", user_id="test")
        
        # Show error summary
        if logger.has_errors():
            print(f"📈 Error Summary: {logger.get_error_summary()}")
        else:
            print("✅ No errors collected")
            
    except Exception as e:
        print(f"❌ Logging example failed: {e}")
        return 1
    
    # 7. Legacy compatibility
    print("\n")
    legacy_example()
    
    print("\n🎉 Basic usage example completed successfully!")
    print("\nNext steps:")
    print("- Try: python filename_manipulator.py info")
    print("- Try: python filename_manipulator.py config show")
    print("- Try: python filename_manipulator.py --help  (legacy interface)")
    print("- Read: docs/QUICK_START.md")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
