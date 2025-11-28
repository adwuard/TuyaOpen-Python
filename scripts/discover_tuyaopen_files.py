#!/usr/bin/env python3
"""
Discover and export all TuyaOpen files needed for CPython extension.

This script scans the TuyaOpen directory structure and generates a list of:
- Platform adapter C source files
- Header include directories
- Static library files
- Other necessary build artifacts

Run this script whenever TuyaOpen source changes to regenerate the file list.
"""

import os
import json
from pathlib import Path

def discover_adapter_sources(tuyaopen_root, platform='Ubuntu'):
    """Discover all platform adapter C source files"""
    sources = []
    
    # Main adapter source files
    adapter_src_dir = os.path.join(tuyaopen_root, 'platform', platform, 'tuyaos_adapter', 'src')
    if os.path.exists(adapter_src_dir):
        for f in sorted(os.listdir(adapter_src_dir)):
            if f.endswith('.c') and os.path.isfile(os.path.join(adapter_src_dir, f)):
                rel_path = os.path.join('platform', platform, 'tuyaos_adapter', 'src', f)
                sources.append(rel_path)
    
    # Utilities source files (recursive)
    utilities_dir = os.path.join(tuyaopen_root, 'platform', platform, 'tuyaos_adapter', 'include', 'utilities')
    if os.path.exists(utilities_dir):
        for root, dirs, files in os.walk(utilities_dir):
            for f in files:
                if f.endswith('.c'):
                    rel_root = os.path.relpath(root, tuyaopen_root)
                    rel_path = os.path.join(rel_root, f)
                    sources.append(rel_path.replace('\\', '/'))  # Normalize path separators
    
    # Init source files (matching CMakeLists.txt)
    init_files = [
        os.path.join('platform', platform, 'tuyaos_adapter', 'include', 'init', 'src', 'tkl_init_common.c'),
        os.path.join('platform', platform, 'tuyaos_adapter', 'include', 'init', 'src', 'tkl_init_wired.c'),
        os.path.join('platform', platform, 'tuyaos_adapter', 'include', 'init', 'src', 'tkl_init_wifi.c'),
    ]
    for init_file in init_files:
        full_path = os.path.join(tuyaopen_root, init_file)
        if os.path.exists(full_path):
            sources.append(init_file)
    
    # WiFi source files (recursive)
    wifi_dir = os.path.join(tuyaopen_root, 'platform', platform, 'tuyaos_adapter', 'src', 'tkl_wifi')
    if os.path.exists(wifi_dir):
        for root, dirs, files in os.walk(wifi_dir):
            for f in files:
                if f.endswith('.c'):
                    rel_root = os.path.relpath(root, tuyaopen_root)
                    rel_path = os.path.join(rel_root, f)
                    sources.append(rel_path.replace('\\', '/'))
    
    return sorted(set(sources))  # Remove duplicates and sort

def discover_include_dirs(tuyaopen_root, build_dir=None):
    """Discover all necessary header include directories"""
    include_dirs = []
    
    # Base directories
    include_dirs.append('')  # Root
    include_dirs.append('src')
    
    # Build artifacts (if available)
    if build_dir and os.path.exists(build_dir):
        build_include = os.path.join(build_dir, 'include')
        if os.path.exists(build_include):
            include_dirs.append(os.path.relpath(build_include, tuyaopen_root))
    
    # Platform headers
    include_dirs.extend([
        'platform/linux/include',
        'platform/Ubuntu/tuyaos_adapter/include',
        'platform/Ubuntu/tuyaos_adapter/include/security',
        'boards/Ubuntu',
    ])
    
    # Porting adapter headers
    include_dirs.extend([
        'tools/porting/adapter/security',
        'tools/porting/adapter/utilities/include',
    ])
    
    # Common headers
    include_dirs.extend([
        'src/common/include',
        'src/common/backoffAlgorithm/source/include',
    ])
    
    # Component include directories
    include_dirs.extend([
        'src/tal_system/include',
        'src/tal_network/include',
        'src/tal_wifi/include',
        'src/tal_wired/include',
        'src/tal_kv/include',
        'src/tal_kv/littlefs',
        'src/tal_cli/include',
        'src/tal_security/include',
        'src/tal_driver/include',
    ])
    
    # Tuya cloud service headers
    include_dirs.extend([
        'src/tuya_cloud_service/cloud',
        'src/tuya_cloud_service/schema',
        'src/tuya_cloud_service/netmgr',
        'src/tuya_cloud_service/authorize',
        'src/tuya_cloud_service/protocol',
        'src/tuya_cloud_service/tls',
    ])
    
    # Library headers
    include_dirs.extend([
        'src/libcjson/cJSON',
        'src/libhttp/include',
        'src/libmqtt/include',
        'src/libtls/include',
        'src/libtls/mbedtls-3.1.0/include',
        'src/libtls/port',
    ])
    
    # AI headers
    include_dirs.extend([
        'src/tuya_ai_basic/include',
        'apps/tuya.ai/ai_components/ai_audio/include',
        'apps/tuya.ai/your_chat_bot/include',
    ])
    
    # Platform adapter includes (all subdirectories)
    adapter_include_base = 'platform/Ubuntu/tuyaos_adapter/include'
    adapter_subdirs = [
        '',  # Base
        'utilities/include',  # Must be first for SIZE_T
        'adc', 'bluetooth', 'flash', 'gpio', 'hci', 'init', 'init/include',
        'network', 'pinmux', 'pwm', 'rtc', 'security', 'system', 'timer',
        'uart', 'utilities/include', 'watchdog', 'wifi', 'wired',
    ]
    for subdir in adapter_subdirs:
        if subdir:
            include_dirs.append(os.path.join(adapter_include_base, subdir))
        else:
            include_dirs.append(adapter_include_base)
    
    # WiFi specific includes
    include_dirs.extend([
        'platform/Ubuntu/tuyaos_adapter/src/tkl_wifi/iwlib',
        'platform/Ubuntu/tuyaos_adapter/src/tkl_wifi/wpa_s',
        'platform/Ubuntu/tuyaos_adapter/src/tkl_wifi/wpa_cli',
        'platform/Ubuntu/tuyaos_adapter/src/tkl_wifi/log',
    ])
    
    # Bluetooth includes
    include_dirs.extend([
        'platform/Ubuntu/tuyaos_adapter/include/bluetooth',
        'platform/Ubuntu/tuyaos_adapter/src/tkl_bt/include',
    ])
    
    # Filter out non-existent directories and normalize paths
    valid_dirs = []
    for inc_dir in include_dirs:
        full_path = os.path.join(tuyaopen_root, inc_dir) if inc_dir else tuyaopen_root
        if os.path.isdir(full_path):
            valid_dirs.append(inc_dir.replace('\\', '/'))
    
    return sorted(set(valid_dirs))

def discover_static_libraries(build_lib_dir):
    """Discover all static library files"""
    libraries = []
    
    if not build_lib_dir or not os.path.exists(build_lib_dir):
        return libraries
    
    # Expected library names (in linking order)
    expected_libs = [
        'tuyaapp',
        'tuyaos',
        'tuya_cloud_service',
        'tuya_ai_basic',
        'tal_system',
        'tal_network',
        'tal_wired',
        'tal_kv',
        'tal_cli',
        'tal_security',
        'tal_driver',
        'audio_codecs',
        'libmqtt',
        'libhttp',
        'libtls',
        'libcjson',
        'common',
        'Ubuntu',
    ]
    
    # Check which libraries actually exist
    for lib_name in expected_libs:
        lib_file = os.path.join(build_lib_dir, f'lib{lib_name}.a')
        if os.path.exists(lib_file):
            libraries.append(lib_name)
    
    return libraries

def discover_build_artifacts(tuyaopen_root):
    """Discover build artifact directories"""
    # Look for common build directory patterns
    build_patterns = [
        'apps/tuya.ai/your_chat_bot/.build',
        'build',
        '.build',
    ]
    
    for pattern in build_patterns:
        build_dir = os.path.join(tuyaopen_root, pattern)
        if os.path.exists(build_dir):
            build_include = os.path.join(build_dir, 'include')
            build_lib = os.path.join(build_dir, 'lib')
            if os.path.exists(build_include) and os.path.exists(build_lib):
                return {
                    'build_dir': pattern,
                    'include_dir': os.path.join(pattern, 'include'),
                    'lib_dir': os.path.join(pattern, 'lib'),
                }
    
    return None

def main():
    """Main discovery function"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)  # scripts/ -> project root
    tuyaopen_root = os.path.join(project_root, 'TuyaOpen')
    
    if not os.path.exists(tuyaopen_root):
        print(f"Error: TuyaOpen directory not found at {tuyaopen_root}")
        return 1
    
    print(f"Discovering TuyaOpen files from: {tuyaopen_root}")
    
    # Discover build artifacts
    build_artifacts = discover_build_artifacts(tuyaopen_root)
    build_lib_dir = None
    if build_artifacts:
        build_lib_dir = os.path.join(tuyaopen_root, build_artifacts['lib_dir'])
        print(f"Found build directory: {build_artifacts['build_dir']}")
    
    # Discover all files
    adapter_sources = discover_adapter_sources(tuyaopen_root)
    include_dirs = discover_include_dirs(tuyaopen_root, 
                                        build_artifacts['build_dir'] if build_artifacts else None)
    static_libs = discover_static_libraries(build_lib_dir)
    
    # Create output structure
    output = {
        'tuyaopen_root': 'TuyaOpen',
        'build_artifacts': build_artifacts,
        'adapter_sources': adapter_sources,
        'include_dirs': include_dirs,
        'static_libraries': static_libs,
        'defines': {
            'WLAN_DEV': '"wlan0"',
            'WLAN_AP': '"wlan1"',
        },
    }
    
    # Write JSON file
    output_file = os.path.join(project_root, 'tuyaopen_files.json')
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2, sort_keys=True)
    
    print(f"\n✅ Discovered files:")
    print(f"  - Adapter sources: {len(adapter_sources)}")
    print(f"  - Include directories: {len(include_dirs)}")
    print(f"  - Static libraries: {len(static_libs)}")
    print(f"\n✅ Exported to: {output_file}")
    
    # Also create a Python module for easy import
    python_module = os.path.join(project_root, 'tuyaopen_files.py')
    with open(python_module, 'w') as f:
        f.write('"""\n')
        f.write('Auto-generated TuyaOpen file list for CPython extension.\n')
        f.write('Generated by scripts/discover_tuyaopen_files.py\n')
        f.write('DO NOT EDIT MANUALLY - Regenerate by running: python3 scripts/discover_tuyaopen_files.py\n')
        f.write('"""\n\n')
        f.write('import os\n\n')
        f.write(f'TUYAOPEN_ROOT = {repr(output["tuyaopen_root"])}\n\n')
        f.write(f'BUILD_ARTIFACTS = {repr(output["build_artifacts"])}\n\n')
        f.write(f'ADAPTER_SOURCES = {repr(output["adapter_sources"])}\n\n')
        f.write(f'INCLUDE_DIRS = {repr(output["include_dirs"])}\n\n')
        f.write(f'STATIC_LIBRARIES = {repr(output["static_libraries"])}\n\n')
        f.write(f'DEFINES = {repr(output["defines"])}\n\n')
        f.write('def get_adapter_sources(tuyaopen_root):\n')
        f.write('    """Get all adapter source files as relative paths from tuyaopen_root"""\n')
        f.write('    return [os.path.join(tuyaopen_root, src) for src in ADAPTER_SOURCES]\n\n')
        f.write('def get_include_dirs(tuyaopen_root, build_dir=None):\n')
        f.write('    """Get all include directories as relative paths from tuyaopen_root"""\n')
        f.write('    dirs = [os.path.join(tuyaopen_root, d) if d else tuyaopen_root for d in INCLUDE_DIRS]\n')
        f.write('    if build_dir and BUILD_ARTIFACTS:\n')
        f.write('        build_include = os.path.join(tuyaopen_root, BUILD_ARTIFACTS["include_dir"])\n')
        f.write('        if build_include not in dirs:\n')
        f.write('            dirs.insert(0, build_include)  # Build includes should come first\n')
        f.write('    return dirs\n\n')
        f.write('def get_static_libraries():\n')
        f.write('    """Get list of static library names (without lib prefix and .a suffix)"""\n')
        f.write('    return STATIC_LIBRARIES\n\n')
    
    print(f"✅ Python module created: {python_module}")
    
    return 0

if __name__ == '__main__':
    exit(main())

