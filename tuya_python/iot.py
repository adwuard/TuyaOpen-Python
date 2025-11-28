"""
Tuya IoT Python API
Simplified interface for IoT initialization and management
"""

try:
    from . import _tuya_python as _tuya
except ImportError:
    # Fallback for development
    import _tuya_python as _tuya

from enum import IntEnum

class IotStatus(IntEnum):
    """IoT connection status"""
    UNINITIALIZED = 0
    UNACTIVE = 1
    NETCFG_IDLE = 2
    UNCONNECT_ROUTER = 3
    WIFI_CONNECTED = 4
    MQTT_CONNECTED = 5

class IotConfig:
    """IoT configuration"""
    def __init__(self, product_key, uuid, authkey, software_ver):
        self.product_key = product_key
        self.uuid = uuid
        self.authkey = authkey
        self.software_ver = software_ver

class TuyaIoT:
    """Main IoT client class for Tuya device management"""
    
    def __init__(self, product_key: str, uuid: str, authkey: str, 
                 software_ver: str = "1.0.0"):
        """
        Initialize Tuya IoT client
        
        Args:
            product_key: Tuya product key
            uuid: Device UUID
            authkey: Device auth key
            software_ver: Software version string
        """
        self._client = None
        self._config = IotConfig(
            product_key=product_key,
            uuid=uuid,
            authkey=authkey,
            software_ver=software_ver
        )
        self._dp_handler = None
        self._event_handler = None
    
    def init(self) -> bool:
        """Initialize the IoT client"""
        self._client = _tuya.iot_init(
            self._config.product_key,
            self._config.uuid,
            self._config.authkey,
            self._config.software_ver
        )
        return self._client is not None
    
    def start(self) -> bool:
        """Start the IoT client"""
        if self._client is None:
            return False
        return _tuya.iot_start(self._client)
    
    def stop(self) -> bool:
        """Stop the IoT client"""
        if self._client is None:
            return False
        return _tuya.iot_stop(self._client)
    
    def yield_loop(self):
        """Process IoT events (call in main loop)"""
        if self._client is None:
            return
        _tuya.iot_yield(self._client)
    
    def show_qrcode(self):
        """
        Display QR code for Tuya app pairing
        
        Returns:
            str: The pairing URL, or None on error
        """
        if self._client is None:
            return None
        try:
            url = _tuya.iot_get_qrcode(self._client)
            return url
        except Exception as e:
            print(f"Error displaying QR code: {e}")
            return None
    
    def report_dp(self, dpid: int, value, dp_type: int = None) -> bool:
        """
        Report a data point to the cloud
        
        Args:
            dpid: Data point ID
            value: Data point value (int, bool, str, or bytes)
            dp_type: Optional data point type (auto-detected if None)
        """
        if self._client is None:
            return False
        return _tuya.iot_dp_report(self._client, dpid, value, dp_type)
    
    def set_dp_handler(self, handler):
        """
        Set callback for received data points
        
        Args:
            handler: Callable that receives (dpid, value, dp_type)
        """
        self._dp_handler = handler
        # TODO: Implement callback registration
    
    def set_event_handler(self, handler):
        """
        Set callback for IoT events
        
        Args:
            handler: Callable that receives (event_id, event_data)
        """
        self._event_handler = handler
        # TODO: Implement callback registration
    
    @property
    def status(self) -> IotStatus:
        """Get current IoT connection status"""
        if self._client is None:
            return IotStatus.UNINITIALIZED
        # TODO: Implement status getter
        return IotStatus.UNINITIALIZED

