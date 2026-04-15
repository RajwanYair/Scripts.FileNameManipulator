#!/usr/bin/env python3
"""
Test script for the web interface integration.
Validates that the API and web interface work together correctly.
"""
import sys
import json
import asyncio
from pathlib import Path

# Add the src directory to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "src"))

try:
    from src.integrations.api_interface import create_api, FASTAPI_AVAILABLE
    from src.integrations.web_interface import WEB_INTERFACE_AVAILABLE
    from src.core.config_loader import load_config
    from src.core.logging_framework import get_logger
    
    def test_web_interface_integration():
        """Test web interface integration with API."""
        logger = get_logger("test_web_interface")
        
        print("🔧 Testing Web Interface Integration")
        print("=" * 50)
        
        # Check dependencies
        print(f"FastAPI Available: {FASTAPI_AVAILABLE}")
        print(f"Web Interface Available: {WEB_INTERFACE_AVAILABLE}")
        
        if not FASTAPI_AVAILABLE:
            print("❌ FastAPI not available - install with: pip install fastapi uvicorn jinja2")
            return False
            
        if not WEB_INTERFACE_AVAILABLE:
            print("❌ Web Interface not available - check imports")
            return False
            
        try:
            # Load configuration
            config = load_config()
            print("✅ Configuration loaded successfully")
            
            # Create API with web interface
            api = create_api(config)
            print("✅ API created with web interface integration")
            
            # Verify web interface routes are registered
            app = api.app
            routes = [route.path for route in app.routes]
            
            expected_web_routes = ["/", "/config", "/tasks", "/logs"]
            expected_api_routes = ["/health", "/info", "/tasks", "/ws/progress"]
            
            print("\n📍 Registered Routes:")
            for route in sorted(routes):
                print(f"  {route}")
            
            # Check web routes
            missing_web_routes = [route for route in expected_web_routes if route not in routes]
            if missing_web_routes:
                print(f"❌ Missing web routes: {missing_web_routes}")
                return False
            else:
                print("✅ All web routes registered")
            
            # Check API routes
            missing_api_routes = [route for route in expected_api_routes if route not in routes]
            if missing_api_routes:
                print(f"❌ Missing API routes: {missing_api_routes}")
                return False
            else:
                print("✅ All API routes registered")
            
            # Check template directory creation
            web_dir = project_root / "web"
            templates_dir = web_dir / "templates"
            static_dir = web_dir / "static"
            
            print(f"\n📁 Directory Structure:")
            print(f"  Web directory: {web_dir.exists()} ({web_dir})")
            print(f"  Templates directory: {templates_dir.exists()} ({templates_dir})")
            print(f"  Static directory: {static_dir.exists()} ({static_dir})")
            
            if templates_dir.exists():
                templates = list(templates_dir.glob("*.html"))
                print(f"  Templates found: {len(templates)}")
                for template in templates:
                    print(f"    - {template.name}")
            
            if static_dir.exists():
                css_files = list((static_dir / "css").glob("*.css")) if (static_dir / "css").exists() else []
                js_files = list((static_dir / "js").glob("*.js")) if (static_dir / "js").exists() else []
                print(f"  CSS files: {len(css_files)}")
                print(f"  JS files: {len(js_files)}")
            
            print("\n🌐 Web Interface Integration Test Completed Successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Web interface integration test failed: {e}")
            print(f"❌ Error: {e}")
            return False
    
    def test_template_creation():
        """Test that templates are created properly."""
        print("\n🎨 Testing Template Creation")
        print("=" * 30)
        
        try:
            # Create API to trigger template creation
            config = load_config()
            api = create_api(config)
            
            # Templates should be created automatically
            templates_dir = project_root / "web" / "templates"
            
            expected_templates = [
                "base.html",
                "dashboard.html", 
                "tasks.html",
                "config.html",
                "logs.html"
            ]
            
            for template_name in expected_templates:
                template_path = templates_dir / template_name
                if template_path.exists():
                    print(f"✅ {template_name} created")
                else:
                    print(f"❌ {template_name} missing")
                    return False
            
            print("✅ All templates created successfully")
            return True
            
        except Exception as e:
            print(f"❌ Template creation failed: {e}")
            return False
    
    def run_tests():
        """Run all web interface tests."""
        print("🧪 Universal Project - Web Interface Tests")
        print("=" * 60)
        
        tests = [
            ("Web Interface Integration", test_web_interface_integration),
            ("Template Creation", test_template_creation)
        ]
        
        results = []
        for test_name, test_func in tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                result = test_func()
                results.append((test_name, result))
                status = "✅ PASSED" if result else "❌ FAILED"
                print(f"Result: {status}")
            except Exception as e:
                print(f"❌ FAILED with exception: {e}")
                results.append((test_name, False))
        
        print("\n" + "=" * 60)
        print("📊 Test Results Summary:")
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        for test_name, result in results:
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"  {test_name}: {status}")
        
        print(f"\nOverall: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed! Web interface is ready.")
            return True
        else:
            print("⚠️  Some tests failed. Check the output above.")
            return False

    if __name__ == "__main__":
        success = run_tests()
        sys.exit(0 if success else 1)
        
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure all dependencies are installed:")
    print("pip install fastapi uvicorn jinja2 python-multipart websockets")
    sys.exit(1)