#!/bin/bash
# Debug Python extension with GDB in live/interactive mode
# This script runs the Python script under GDB for interactive debugging

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="${1:-examples/simple_iot.py}"

if [ ! -f "$PYTHON_SCRIPT" ] && [ ! -f "$SCRIPT_DIR/$PYTHON_SCRIPT" ]; then
    echo "Error: Python script not found: $PYTHON_SCRIPT"
    echo "Usage: $0 [python_script.py]"
    echo "Example: $0 examples/simple_iot.py"
    exit 1
fi

# Resolve full path to script
if [ -f "$PYTHON_SCRIPT" ]; then
    PYTHON_SCRIPT="$(cd "$(dirname "$PYTHON_SCRIPT")" && pwd)/$(basename "$PYTHON_SCRIPT")"
else
    PYTHON_SCRIPT="$SCRIPT_DIR/$PYTHON_SCRIPT"
fi

echo "=========================================="
echo "GDB Live Debug Session"
echo "=========================================="
echo "Python script: $PYTHON_SCRIPT"
echo ""
echo "Useful GDB commands:"
echo "  (gdb) break tuya_iot_init     - Set breakpoint at IoT init"
echo "  (gdb) break py_iot_init       - Set breakpoint at Python wrapper init"
echo "  (gdb) run                      - Start the program"
echo "  (gdb) continue                 - Continue execution"
echo "  (gdb) backtrace                - Show call stack"
echo "  (gdb) print variable           - Print variable value"
echo "  (gdb) info locals              - Show local variables"
echo "  (gdb) info registers           - Show CPU registers"
echo "  (gdb) quit                     - Exit GDB"
echo ""
echo "=========================================="
echo ""

# Find Python executable
PYTHON=$(which python3)
if [ -z "$PYTHON" ]; then
    PYTHON=$(which python)
fi

if [ -z "$PYTHON" ]; then
    echo "Error: Python not found"
    exit 1
fi

# Find Python's actual binary (not the wrapper script)
PYTHON_BIN=$(readlink -f "$PYTHON" 2>/dev/null || echo "$PYTHON")
if [ ! -x "$PYTHON_BIN" ]; then
    PYTHON_BIN="$PYTHON"
fi

# Check if GDB is available
if ! command -v gdb &> /dev/null; then
    echo "Error: GDB not found. Please install it:"
    echo "  sudo apt-get install gdb"
    exit 1
fi

# Create a GDB command file with useful breakpoints
GDB_INIT=$(mktemp)
cat > "$GDB_INIT" << 'EOF'
# GDB initialization commands
set confirm off
set print pretty on
set print elements 0
set print null-stop on

# Set breakpoints on common crash points
break tuya_iot_init
break py_iot_init
break PyInit__tuya_python

# Show source code
set listsize 20

echo \n=== GDB Ready ===\n
echo Type 'run' to start the program\n
EOF

# Run GDB
cd "$SCRIPT_DIR"
gdb -x "$GDB_INIT" --args "$PYTHON_BIN" "$PYTHON_SCRIPT"

# Cleanup
rm -f "$GDB_INIT"

