"""
Setup script for TuyaOpen Python wrapper
"""

from setuptools import setup, Extension
from setuptools.command.build_ext import build_ext
from setuptools.command.install import install
from setuptools.command.build_py import build_py
import os
import sys
import subprocess
import platform

# Get Python include and library paths
def get_python_info():
    import sysconfig
    include_dir = sysconfig.get_path('include')
    lib_dir = sysconfig.get_config_var('LIBDIR')
    return include_dir, lib_dir

# Import the auto-generated file list (must be before using it)
SETUP_DIR = os.path.dirname(os.path.abspath(__file__))
try:
    import tuyaopen_files
except ImportError:
    print("Error: tuyaopen_files.py not found!")
    print("Please run: python3 scripts/discover_tuyaopen_files.py")
    sys.exit(1)

# TuyaOpen paths (relative to setup.py directory)
TUYAOPEN_ROOT = tuyaopen_files.TUYAOPEN_ROOT
TUYAOPEN_SRC = os.path.join(TUYAOPEN_ROOT, 'src')

# Use build artifacts from the discovered location
if tuyaopen_files.BUILD_ARTIFACTS:
    TUYAOPEN_BUILD = os.path.join(TUYAOPEN_ROOT, tuyaopen_files.BUILD_ARTIFACTS['build_dir'])
    TUYAOPEN_BUILD_INCLUDE = os.path.join(TUYAOPEN_ROOT, tuyaopen_files.BUILD_ARTIFACTS['include_dir'])
    TUYAOPEN_BUILD_LIB = os.path.join(TUYAOPEN_ROOT, tuyaopen_files.BUILD_ARTIFACTS['lib_dir'])
else:
    # Fallback if build artifacts not found
    TUYAOPEN_BUILD = os.path.join(TUYAOPEN_ROOT, 'apps', 'tuya.ai', 'your_chat_bot', '.build')
    TUYAOPEN_BUILD_INCLUDE = os.path.join(TUYAOPEN_BUILD, 'include')
    TUYAOPEN_BUILD_LIB = os.path.join(TUYAOPEN_BUILD, 'lib')

# Helper function to convert absolute paths to relative paths
def make_relative(path):
    """Convert absolute path to relative path from setup.py directory"""
    if os.path.isabs(path):
        return os.path.relpath(path, SETUP_DIR)
    return path

# Include directories - use auto-generated list from tuyaopen_files
include_dirs = [get_python_info()[0]]  # Python include dir first
include_dirs.extend(tuyaopen_files.get_include_dirs(TUYAOPEN_ROOT, TUYAOPEN_BUILD))

# Library directories
library_dirs = [
    get_python_info()[1],
    TUYAOPEN_BUILD_LIB,
]

# Get adapter sources from auto-generated list
def get_adapter_sources():
    """Get all platform adapter source files as relative paths"""
    # Use the generated list, ensuring paths are relative to setup.py directory
    sources = tuyaopen_files.ADAPTER_SOURCES
    # Convert to paths relative to setup.py (they're already relative to TuyaOpen root)
    return [os.path.join(TUYAOPEN_ROOT, src) if not src.startswith(TUYAOPEN_ROOT) else src for src in sources]

# Get adapter sources (all relative paths)
adapter_sources = get_adapter_sources()

# Extension module
# Note: setuptools' 'install' command may fail with absolute path errors due to
# internal path resolution. Use 'build_ext --inplace' instead, which works correctly.
ext_modules = [
    Extension(
        'tuya_python._tuya_python',
        sources=['tuya_python/_tuya_python.c'] + adapter_sources,
        include_dirs=include_dirs + [
            # Platform adapter includes (order matters - utilities must come first for SIZE_T)
            os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/include/utilities/include'),  # Must be first for SIZE_T
            # QR code includes
            os.path.join(TUYAOPEN_ROOT, 'src/common/qrcode'),
            # Add all adapter include subdirectories (matching CMakeLists.txt behavior)
        ] + [
            # Recursively add all include subdirectories
            os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/include', d)
            for d in ['', 'adc', 'bluetooth', 'flash', 'gpio', 'hci', 'init', 'init/include', 
                     'network', 'pinmux', 'pwm', 'rtc', 'security', 'system', 'timer', 
                     'uart', 'utilities/include', 'watchdog', 'wifi', 'wired']
            if os.path.isdir(os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/include', d))
        ] + [
            # WiFi specific includes
            os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/src/tkl_wifi/iwlib'),
            os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/src/tkl_wifi/wpa_s'),
            os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/src/tkl_wifi/wpa_cli'),
            os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/src/tkl_wifi/log'),
            # Bluetooth includes
            os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/include/bluetooth'),
            os.path.join(TUYAOPEN_ROOT, 'platform/Ubuntu/tuyaos_adapter/src/tkl_bt/include'),
        ],
        library_dirs=library_dirs,
        libraries=[
            'm', 'pthread', 'rt', 'dl',  # System libraries
            # TuyaOpen prebuilt libraries from auto-generated list
        ] + tuyaopen_files.get_static_libraries(),
        extra_compile_args=['-fPIC', '-Wall', '-Wextra', 
                            # Workaround: Define SIZE_T if not already defined
                            '-DSIZE_T=size_t'],
        # Workaround for -fPIC issue: Try using linker flags to work around relocation issues
        # Note: This may not work for all cases, but worth trying
        extra_link_args=[
            '-Wl,--no-as-needed',  # Don't remove unused libraries
            '-Wl,--allow-multiple-definition',  # Allow multiple definitions
            '-Wl,-z,muldefs',  # Allow multiple symbol definitions
        ],
        define_macros=[
            # Note: OPERATING_SYSTEM is defined in tuya_kconfig.h, so we don't redefine it here
            # ('OPERATING_SYSTEM', 'SYSTEM_LINUX'),  # Defined in tuya_kconfig.h
            # ENABLE_WIFI and ENABLE_WIRED are also in tuya_kconfig.h
            ('WLAN_DEV', '"wlan0"'),  # WiFi device name
            ('WLAN_AP', '"wlan1"'),    # WiFi AP device name
        ],
    ),
]

class CustomBuildExt(build_ext):
    """Custom build extension to handle TuyaOpen dependencies"""
    
    def initialize_options(self):
        """Initialize options and ensure all paths are relative"""
        super().initialize_options()
        # Normalize all source paths to be relative before any processing
        if self.extensions:
            for ext in self.extensions:
                if hasattr(ext, 'sources'):
                    rel_sources = []
                    for src in ext.sources:
                        if os.path.isabs(src):
                            # Convert absolute path to relative
                            rel_src = os.path.relpath(src, SETUP_DIR)
                            rel_sources.append(rel_src)
                        else:
                            # Ensure it's normalized but still relative
                            rel_src = os.path.normpath(src)
                            if os.path.isabs(rel_src):
                                rel_src = os.path.relpath(rel_src, SETUP_DIR)
                            rel_sources.append(rel_src)
                    ext.sources = rel_sources
    
    def finalize_options(self):
        """Finalize options and double-check paths are relative"""
        # Ensure all source paths are relative before setuptools processes them
        if self.extensions:
            for ext in self.extensions:
                if hasattr(ext, 'sources'):
                    rel_sources = []
                    for src in ext.sources:
                        if os.path.isabs(src):
                            # Convert absolute path to relative
                            rel_src = os.path.relpath(src, SETUP_DIR)
                            rel_sources.append(rel_src)
                        else:
                            rel_sources.append(src)
                    ext.sources = rel_sources
        super().finalize_options()
    
    def run(self):
        # Check if TuyaOpen is built
        build_path = os.path.join(SETUP_DIR, TUYAOPEN_BUILD) if not os.path.isabs(TUYAOPEN_BUILD) else TUYAOPEN_BUILD
        if not os.path.exists(build_path):
            print(f"Warning: TuyaOpen build directory not found at {TUYAOPEN_BUILD}")
            print("You may need to build TuyaOpen first.")
        else:
            print(f"Using prebuilt TuyaOpen from: {TUYAOPEN_BUILD}")
            include_path = os.path.join(SETUP_DIR, TUYAOPEN_BUILD_INCLUDE) if not os.path.isabs(TUYAOPEN_BUILD_INCLUDE) else TUYAOPEN_BUILD_INCLUDE
            if os.path.exists(include_path):
                print(f"  Include directory: {TUYAOPEN_BUILD_INCLUDE}")
            lib_path = os.path.join(SETUP_DIR, TUYAOPEN_BUILD_LIB) if not os.path.isabs(TUYAOPEN_BUILD_LIB) else TUYAOPEN_BUILD_LIB
            if os.path.exists(lib_path):
                lib_count = len([f for f in os.listdir(lib_path) if f.endswith('.a')])
                print(f"  Libraries found: {lib_count}")
        
        super().run()

class CustomBuildPy(build_py):
    """Custom build_py to ensure extension paths are relative before validation"""
    
    def initialize_options(self):
        """Fix extension paths before build_py validation"""
        # Fix paths in extensions before parent validates
        if hasattr(self, 'distribution') and self.distribution:
            ext_modules = getattr(self.distribution, 'ext_modules', None)
            if ext_modules:
                for ext in ext_modules:
                    if hasattr(ext, 'sources'):
                        rel_sources = []
                        for src in ext.sources:
                            # Convert any absolute paths to relative
                            if os.path.isabs(src):
                                rel_src = os.path.relpath(src, SETUP_DIR)
                                rel_sources.append(rel_src)
                            else:
                                # Ensure it's a relative path string
                                rel_sources.append(str(src))
                        ext.sources = rel_sources
        super().initialize_options()

class CustomInstall(install):
    """Custom install to ensure paths are relative"""
    
    def run(self):
        """Override run to fix paths before any validation"""
        # Fix paths in extensions before running install
        if hasattr(self, 'distribution') and self.distribution:
            ext_modules = getattr(self.distribution, 'ext_modules', None)
            if ext_modules:
                for ext in ext_modules:
                    if hasattr(ext, 'sources'):
                        rel_sources = []
                        for src in ext.sources:
                            # Convert any absolute paths to relative
                            if os.path.isabs(src):
                                rel_src = os.path.relpath(src, SETUP_DIR)
                                rel_sources.append(rel_src)
                            else:
                                # Ensure it's a relative path string
                                rel_sources.append(str(src))
                        ext.sources = rel_sources
        super().run()

setup(
    name='tuya-python',
    version='0.1.0',
    description='CPython wrapper for TuyaOpen IoT and AI Audio',
    author='TuyaOpen Python Wrapper',
    packages=['tuya_python'],
    ext_modules=ext_modules,
    cmdclass={'build_ext': CustomBuildExt, 'build_py': CustomBuildPy, 'install': CustomInstall},
    python_requires='>=3.6',
    install_requires=[],
    zip_safe=False,
)

