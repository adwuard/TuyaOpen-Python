"""
Initialization helper for TuyaOpen Python wrapper
Handles common setup tasks like networking initialization
"""

import sys
import os

def init_tuya_runtime():
    """
    Initialize TuyaOpen runtime components
    
    This function should be called before using IoT or AI Audio features.
    It initializes:
    - Networking (WiFi/Wired)
    - Audio interfaces
    - Basic system services
    
    Note: This is a placeholder for now. Actual initialization will be done
    in the C extension when IoT/Audio modules are initialized.
    """
    # Runtime initialization is handled in C extension
    # This is a placeholder for future Python-level initialization
    pass

def check_requirements():
    """
    Check if system requirements are met
    
    Returns:
        tuple: (success: bool, message: str)
    """
    # Check Python version
    if sys.version_info < (3, 6):
        return False, "Python 3.6+ required"
    
    # Check if extension module can be imported
    try:
        import _tuya_python
    except ImportError as e:
        return False, f"Extension module not found: {e}. Please build the extension first."
    
    return True, "All requirements met"

def get_platform_info():
    """
    Get platform information
    
    Returns:
        dict: Platform information
    """
    import platform
    
    return {
        'system': platform.system(),
        'machine': platform.machine(),
        'processor': platform.processor(),
        'python_version': platform.python_version(),
        'architecture': platform.architecture()[0],
    }

