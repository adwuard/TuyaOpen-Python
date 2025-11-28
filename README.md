# TuyaOpen Python Wrapper

A CPython extension wrapper for the [TuyaOpen SDK](https://github.com/tuya/tuya-open-sdk), providing Python bindings for Tuya IoT and AI Audio capabilities.

## ⚠️ Experimental Project

**This is an experimental project and is not production-ready.** The API may change, and there may be bugs or incomplete features.

## Platform Support

**Currently only supports Linux x64.** This wrapper uses Linux-specific APIs and the TuyaOpen Ubuntu platform adapter. Windows and macOS are not supported at this time.

## Features

- **Tuya IoT Client**: Connect to Tuya cloud, handle data points, and manage device state
- **AI Audio**: Voice recognition and audio processing capabilities
- **Device Pairing**: QR code generation for easy device pairing
- **Event Handling**: Callback-based event system for IoT events

## Requirements

- Linux x64 system
- Python 3.6 or higher
- GCC compiler with C99 support
- Build tools: `make`, `cmake` (for TuyaOpen SDK)
- Required system libraries: `pthread`, `rt`, `dl`, `m`

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd TuyaOpen-Python
```

### 2. Initialize TuyaOpen Submodule

The project uses TuyaOpen SDK as a submodule. Make sure it's initialized:

```bash
git submodule update --init --recursive
```

### 3. Build TuyaOpen SDK

First, you need to build the TuyaOpen SDK. Navigate to the TuyaOpen directory and build it according to the TuyaOpen documentation. The build process will generate the necessary libraries and headers.

**Note:** This step will be automated in a future version with dynamic dependency building, eliminating the need for manual SDK compilation.

### 4. Generate File Lists

The build system needs to discover all TuyaOpen source files:

```bash
python3 scripts/discover_tuyaopen_files.py
```

This generates `tuyaopen_files.py` and `tuyaopen_files.json` with all necessary source files, headers, and libraries.

**Note:** This step will be integrated into the build process in a future version, making it automatic and transparent to users.

### 5. Build the Python Extension

Build the CPython extension:

```bash
python3 setup.py build_ext --inplace
```

This will compile the C extension and create `tuya_python/_tuya_python.so`.

**Note:** Use `build_ext --inplace` instead of `install` to avoid path resolution issues with setuptools.

## Usage

### Basic IoT Example

```python
from tuya_python import TuyaIoT, DPType

# Create IoT client
iot = TuyaIoT(
    product_key="your_product_key",
    uuid="your_device_uuid",
    authkey="your_auth_key",
    software_ver="1.0.0"
)

# Set up event handlers
def on_dp_received(dpid, value, dp_type):
    print(f"Received DP: id={dpid}, value={value}, type={dp_type}")

def on_event(event_id, event_data):
    print(f"IoT Event: {event_id}, data={event_data}")

iot.set_dp_handler(on_dp_received)
iot.set_event_handler(on_event)

# Initialize and start
iot.init()
iot.start()

# Show QR code for device pairing
iot.show_qrcode()

# Main loop
try:
    while True:
        iot.yield_loop()
        time.sleep(0.1)
except KeyboardInterrupt:
    iot.stop()
```

### AI Audio Example

```python
from tuya_python import TuyaAIAudio, AudioWorkMode, AudioState

# Create AI Audio client
audio = TuyaAIAudio(
    product_key="your_product_key",
    uuid="your_device_uuid",
    authkey="your_auth_key"
)

# Set up event handlers
def on_audio_event(event, data):
    print(f"Audio Event: {event}, data={data}")

audio.set_event_handler(on_audio_event)

# Initialize and start
audio.init()
audio.start()

# Main loop
try:
    while True:
        audio.yield_loop()
        time.sleep(0.1)
except KeyboardInterrupt:
    audio.stop()
```

## Examples

The `examples/` directory contains working examples:

- **`simple_iot.py`**: Basic IoT client with data point handling
- **`ai_audio_example.py`**: AI Audio client example
- **`chatbot_example.py`**: Chatbot integration example

Run an example:

```bash
python3 examples/simple_iot.py
```

## API Reference

### TuyaIoT

Main class for IoT device management.

- `TuyaIoT(product_key, uuid, authkey, software_ver)` - Create IoT client
- `init()` - Initialize the client
- `start()` - Start the client and connect to Tuya cloud
- `stop()` - Stop the client
- `yield_loop()` - Process events (call in main loop)
- `set_dp_handler(handler)` - Set data point receive handler
- `set_event_handler(handler)` - Set IoT event handler
- `report_dp(dpid, value, dp_type)` - Report a data point
- `show_qrcode()` - Display QR code for device pairing

### TuyaAIAudio

Main class for AI Audio capabilities.

- `TuyaAIAudio(product_key, uuid, authkey)` - Create AI Audio client
- `init()` - Initialize the client
- `start()` - Start the client
- `stop()` - Stop the client
- `yield_loop()` - Process events (call in main loop)
- `set_event_handler(handler)` - Set audio event handler

## Debugging

### Live GDB Debugging

For debugging segmentation faults or other runtime issues:

```bash
./debug_with_gdb_live.sh examples/simple_iot.py
```

This runs the Python script under GDB with useful breakpoints pre-configured.

## Project Structure

```
TuyaOpen-Python/
├── tuya_python/          # Main Python package
│   ├── _tuya_python.c    # CPython extension (C code)
│   ├── iot.py            # IoT client Python wrapper
│   ├── ai_audio.py       # AI Audio Python wrapper
│   └── ...
├── examples/             # Example scripts
├── scripts/              # Build helper scripts
│   └── discover_tuyaopen_files.py  # Auto-discover TuyaOpen files
├── TuyaOpen/             # TuyaOpen SDK (submodule)
├── setup.py              # Build configuration
└── tuyaopen_files.py     # Generated file lists (auto-generated)
```

## Troubleshooting

### Import Errors

If you get `ImportError` or `undefined symbol` errors:

1. Make sure you've built the extension: `python3 setup.py build_ext --inplace`
2. Check that `tuya_python/_tuya_python.so` exists
3. Ensure TuyaOpen SDK is built and libraries are available

### Segmentation Faults

If the program crashes with a segmentation fault:

1. Use GDB to debug: `./debug_with_gdb_live.sh examples/simple_iot.py`
2. Check that all TuyaOpen services are initialized before `tuya_iot_init`
3. Clear the LittleFS database if corrupted: `rm -rf tuyadb/`

### Build Errors

If the build fails:

1. Run `python3 scripts/discover_tuyaopen_files.py` to regenerate file lists
2. Ensure TuyaOpen SDK is built first
3. Check that all required system libraries are installed

## Limitations

- **Linux x64 only**: No Windows or macOS support
- **Experimental**: API may change, not production-ready
- **Limited platform support**: Only Ubuntu platform adapter is supported
- **Network**: Currently configured for wired network interface (`eth1`)

## License

See the `LICENSE` file for details.

## Contributing

This is an experimental project. Contributions and feedback are welcome, but please note that this is not an official Tuya product.

## Related Projects

- [TuyaOpen SDK](https://github.com/tuya/tuya-open-sdk) - The underlying C SDK

