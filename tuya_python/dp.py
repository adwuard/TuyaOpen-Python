"""
Data Point (DP) handling utilities
"""

from enum import IntEnum

class DPType(IntEnum):
    """Data Point value types"""
    BOOLEAN = 1
    INTEGER = 2
    STRING = 3
    RAW = 4
    JSON = 5

class DataPoint:
    """Represents a Tuya data point"""
    
    def __init__(self, dpid: int, value, dp_type: DPType = None):
        """
        Create a data point
        
        Args:
            dpid: Data point ID
            value: Data point value
            dp_type: Optional type (auto-detected if None)
        """
        self.dpid = dpid
        self.value = value
        
        if dp_type is None:
            self.dp_type = self._detect_type(value)
        else:
            self.dp_type = dp_type
    
    def _detect_type(self, value) -> DPType:
        """Auto-detect DP type from value"""
        if isinstance(value, bool):
            return DPType.BOOLEAN
        elif isinstance(value, int):
            return DPType.INTEGER
        elif isinstance(value, str):
            return DPType.STRING
        elif isinstance(value, bytes):
            return DPType.RAW
        elif isinstance(value, dict):
            return DPType.JSON
        else:
            raise ValueError(f"Cannot detect type for value: {type(value)}")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'dpid': self.dpid,
            'value': self.value,
            'type': self.dp_type
        }

