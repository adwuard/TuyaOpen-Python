"""
Tuya AI Audio Python API
Simplified interface for AI audio agent capabilities
"""

try:
    from . import _tuya_python as _tuya
except ImportError:
    # Fallback for development
    import _tuya_python as _tuya

from enum import IntEnum

class AudioWorkMode(IntEnum):
    """Audio work modes"""
    MANUAL_SINGLE_TALK = 1
    VAD_FREE_TALK = 2
    ASR_WAKEUP_SINGLE_TALK = 3
    ASR_WAKEUP_FREE_TALK = 4

class AudioState(IntEnum):
    """Audio states"""
    STANDBY = 0
    LISTEN = 1
    UPLOAD = 2
    AI_SPEAK = 3

class AudioEvent(IntEnum):
    """Audio events"""
    NONE = 0
    HUMAN_ASR_TEXT = 1
    AI_REPLIES_TEXT_START = 2
    AI_REPLIES_TEXT_DATA = 3
    AI_REPLIES_TEXT_END = 4
    AI_REPLIES_TEXT_INTERRUPT = 5
    AI_REPLIES_EMO = 6
    ASR_WAKEUP = 7
    AGENT_MSG = 100
    AGENT_EVENT = 101

class AudioConfig:
    """Audio configuration"""
    def __init__(self, work_mode, event_callback=None, state_callback=None):
        self.work_mode = work_mode
        self.event_callback = event_callback
        self.state_callback = state_callback

class TuyaAIAudio:
    """AI Audio agent for voice interaction"""
    
    def __init__(self, work_mode: AudioWorkMode = AudioWorkMode.MANUAL_SINGLE_TALK):
        """
        Initialize AI Audio agent
        
        Args:
            work_mode: Audio work mode (manual, VAD free talk, wakeup, etc.)
        """
        self._config = AudioConfig(work_mode=work_mode.value if isinstance(work_mode, AudioWorkMode) else work_mode)
        self._initialized = False
        self._agent_initialized = False
        self._event_handler = None
        self._state_handler = None
    
    def init(self, event_callback=None, state_callback=None) -> bool:
        """
        Initialize the audio module
        
        Args:
            event_callback: Optional callback for audio events (event, data, len)
            state_callback: Optional callback for state changes (state)
        """
        self._event_handler = event_callback
        self._state_handler = state_callback
        
        self._config.event_callback = event_callback
        self._config.state_callback = state_callback
        
        ret = _tuya.ai_audio_init(self._config.work_mode)
        self._initialized = (ret == 0)
        
        if self._initialized:
            # Initialize agent with callbacks
            ret = _tuya.ai_audio_agent_init()
            self._agent_initialized = (ret == 0)
        
        return self._initialized and self._agent_initialized
    
    def _on_agent_msg(self, msg):
        """Internal callback for agent messages"""
        if self._event_handler:
            self._event_handler(AudioEvent.AGENT_MSG, msg, len(msg) if msg else 0)
    
    def _on_agent_event(self, event_type, event_id):
        """Internal callback for agent events"""
        if self._event_handler:
            self._event_handler(AudioEvent.AGENT_EVENT, {'type': event_type, 'id': event_id}, 0)
    
    def start_upload(self, enable_vad: bool = False) -> bool:
        """
        Start uploading audio data to AI service
        
        Args:
            enable_vad: Enable cloud VAD (Voice Activity Detection)
        """
        if not self._agent_initialized:
            return False
        return _tuya.ai_audio_agent_upload_start(1 if enable_vad else 0) == 0
    
    def upload_data(self, data: bytes) -> bool:
        """
        Upload audio data chunk
        
        Args:
            data: Audio data bytes
        """
        if not self._agent_initialized:
            return False
        return _tuya.ai_audio_agent_upload_data(data) == 0
    
    def stop_upload(self) -> bool:
        """Stop uploading audio data"""
        if not self._agent_initialized:
            return False
        return _tuya.ai_audio_agent_upload_stop() == 0
    
    def interrupt_chat(self) -> bool:
        """Interrupt current AI chat"""
        if not self._agent_initialized:
            return False
        return _tuya.ai_audio_agent_chat_interrupt() == 0
    
    def set_volume(self, volume: int) -> bool:
        """
        Set audio volume (0-100)
        
        Args:
            volume: Volume level 0-100
        """
        if not self._initialized:
            return False
        return _tuya.ai_audio_set_volume(volume) == 0
    
    def get_volume(self) -> int:
        """Get current audio volume (0-100)"""
        if not self._initialized:
            return 0
        return _tuya.ai_audio_get_volume()
    
    def set_open(self, is_open: bool) -> bool:
        """
        Open or close audio module
        
        Args:
            is_open: True to open, False to close
        """
        if not self._initialized:
            return False
        return _tuya.ai_audio_set_open(1 if is_open else 0) == 0
    
    def start_talk(self) -> bool:
        """Manually start a single talk session"""
        if not self._initialized:
            return False
        return _tuya.ai_audio_manual_start_talk() == 0
    
    def stop_talk(self) -> bool:
        """Manually stop current talk session"""
        if not self._initialized:
            return False
        return _tuya.ai_audio_manual_stop_talk() == 0
    
    def set_wakeup(self) -> bool:
        """Set wakeup state for wakeup-based modes"""
        if not self._initialized:
            return False
        return _tuya.ai_audio_set_wakeup() == 0
    
    def get_state(self) -> AudioState:
        """Get current audio state"""
        if not self._initialized:
            return AudioState.STANDBY
        state = _tuya.ai_audio_get_state()
        return AudioState(state)

