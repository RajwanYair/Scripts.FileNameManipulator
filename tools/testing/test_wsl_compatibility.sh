#!/bin/bash
#
# WSL/Linux Compatibility Test Script
# Tests the Universal Project on WSL/Linux environments
#

echo "Universal Project - WSL/Linux Compatibility Test"
echo "================================================"

# Check if we're in WSL
if grep -qi "microsoft" /proc/version 2>/dev/null; then
    echo "Environment: WSL (Windows Subsystem for Linux)"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "Environment: Native Linux"
else
    echo "Environment: Unix-like system"
fi

echo "Python version:"
python3 --version

echo ""
echo "Testing main functionality..."

# Test main entry point
echo "1. Testing help command:"
python3 main_entry_point.py --help > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "   ✓ Help command works"
else
    echo "   ✗ Help command failed"
fi

echo "2. Testing info command:"
python3 main_entry_point.py info > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "   ✓ Info command works"
else
    echo "   ✗ Info command failed"
fi

echo "3. Testing configuration:"
python3 main_entry_point.py config show > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "   ✓ Config command works"
else
    echo "   ✗ Config command failed"
fi

echo "4. Testing monitoring:"
python3 main_entry_point.py monitoring status > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "   ✓ Monitoring command works"
else
    echo "   ✗ Monitoring command failed"
fi

echo "5. Testing performance:"
python3 main_entry_point.py performance stats > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "   ✓ Performance command works"
else
    echo "   ✗ Performance command failed"
fi

echo ""
echo "Testing legacy compatibility..."
python3 tools/legacy/filename_manipulator.py --help > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "   ✓ Legacy wrapper works"
else
    echo "   ✗ Legacy wrapper failed"
fi

echo ""
echo "WSL/Linux compatibility test completed!"
echo "For full testing, run: python3 tools/testing/test_runner.py --full"