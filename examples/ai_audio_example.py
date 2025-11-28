#!/usr/bin/env python3
"""
AI Audio example - Voice interaction
"""
import sys
import os

# Add parent directory to path to use local tuya_python module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


import time
from tuya_python import TuyaAIAudio, AudioWorkMode, AudioState, AudioEvent

def on_audio_event(event, data, length):
    """Handle audio events"""
    print(f"Audio Event: {event}, data length: {length}")
    if event == AudioEvent.HUMAN_ASR_TEXT:
        print(f"  Human said: {data}")
    elif event == AudioEvent.AI_REPLIES_TEXT_START:
        print("  AI is starting to reply...")
    elif event == AudioEvent.AI_REPLIES_TEXT_DATA:
        print(f"  AI reply chunk: {data}")
    elif event == AudioEvent.AI_REPLIES_TEXT_END:
        print("  AI finished replying")

def on_audio_state(state):
    """Handle audio state changes"""
    print(f"Audio State changed: {state}")

def main():
    # Initialize AI Audio
    audio = TuyaAIAudio(work_mode=AudioWorkMode.MANUAL_SINGLE_TALK)
    
    # Initialize with callbacks
    if not audio.init(event_callback=on_audio_event, state_callback=on_audio_state):
        print("Failed to initialize AI Audio")
        return
    
    print("AI Audio initialized")
    print(f"Current volume: {audio.get_volume()}")
    
    # Set volume
    audio.set_volume(50)
    
    # Open audio
    audio.set_open(True)
    
    print("\nCommands:")
    print("  'start' - Start manual talk")
    print("  'stop' - Stop talk")
    print("  'upload' - Start upload mode")
    print("  'interrupt' - Interrupt AI chat")
    print("  'quit' - Exit")
    
    try:
        while True:
            cmd = input("\n> ").strip().lower()
            
            if cmd == "start":
                if audio.start_talk():
                    print("Talk started")
                else:
                    print("Failed to start talk")
            
            elif cmd == "stop":
                if audio.stop_talk():
                    print("Talk stopped")
                else:
                    print("Failed to stop talk")
            
            elif cmd == "upload":
                if audio.start_upload(enable_vad=False):
                    print("Upload started. Send audio data...")
                    # In real usage, you would read from microphone here
                    # audio.upload_data(audio_chunk)
                    time.sleep(2)
                    audio.stop_upload()
                else:
                    print("Failed to start upload")
            
            elif cmd == "interrupt":
                if audio.interrupt_chat():
                    print("Chat interrupted")
                else:
                    print("Failed to interrupt")
            
            elif cmd == "quit":
                break
            
            else:
                print("Unknown command")
    
    except KeyboardInterrupt:
        print("\nStopping...")
    
    audio.set_open(False)
    print("Done")

if __name__ == "__main__":
    main()

