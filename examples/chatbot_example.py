#!/usr/bin/env python3
"""
Complete chatbot example - Combining IoT and AI Audio
"""
import sys
import os

# Add parent directory to path to use local tuya_python module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


import time
import threading
from tuya_python import TuyaIoT, TuyaAIAudio, AudioWorkMode, AudioEvent, DPType

# Global instances
iot = None
audio = None
running = True

def on_dp_received(dpid, value, dp_type):
    """Handle received data points"""
    print(f"[DP] Received: id={dpid}, value={value}, type={dp_type}")
    
    # Example: Handle volume control
    if dpid == 3:  # Volume DP
        if audio:
            audio.set_volume(value)

def on_iot_event(event_id, event_data):
    """Handle IoT events"""
    print(f"[IoT Event] {event_id}: {event_data}")
    
    if event_id == "TUYA_EVENT_MQTT_CONNECTED":
        print("Connected to Tuya cloud!")
    elif event_id == "TUYA_EVENT_MQTT_DISCONNECT":
        print("Disconnected from Tuya cloud")

def on_audio_event(event, data, length):
    """Handle audio events"""
    if event == AudioEvent.HUMAN_ASR_TEXT:
        print(f"[Audio] Human: {data}")
    elif event == AudioEvent.AI_REPLIES_TEXT_START:
        print("[Audio] AI is replying...")
    elif event == AudioEvent.AI_REPLIES_TEXT_DATA:
        print(f"[Audio] AI: {data}")
    elif event == AudioEvent.AI_REPLIES_TEXT_END:
        print("[Audio] AI finished")

def on_audio_state(state):
    """Handle audio state changes"""
    print(f"[Audio State] {state}")

def iot_loop():
    """IoT event loop in separate thread"""
    global running
    while running:
        if iot:
            iot.yield_loop()
        time.sleep(0.1)

def main():
    global iot, audio, running
    
    # Initialize IoT
    iot = TuyaIoT(
        product_key="your_product_key",
        uuid="your_uuid",
        authkey="your_authkey",
        software_ver="1.0.0"
    )
    
    iot.set_dp_handler(on_dp_received)
    iot.set_event_handler(on_iot_event)
    
    if not iot.init():
        print("Failed to initialize IoT")
        return
    
    if not iot.start():
        print("Failed to start IoT")
        return
    
    # Initialize AI Audio
    audio = TuyaAIAudio(work_mode=AudioWorkMode.MANUAL_SINGLE_TALK)
    
    if not audio.init(event_callback=on_audio_event, state_callback=on_audio_state):
        print("Failed to initialize AI Audio")
        return
    
    audio.set_volume(50)
    audio.set_open(True)
    
    print("Chatbot initialized!")
    print("Starting IoT loop in background thread...")
    
    # Start IoT loop in background
    iot_thread = threading.Thread(target=iot_loop, daemon=True)
    iot_thread.start()
    
    print("\nCommands:")
    print("  'talk' - Start manual talk session")
    print("  'stop' - Stop talk session")
    print("  'volume <0-100>' - Set volume")
    print("  'report <dpid> <value>' - Report data point")
    print("  'quit' - Exit")
    
    try:
        while True:
            cmd = input("\n> ").strip().lower().split()
            
            if not cmd:
                continue
            
            if cmd[0] == "talk":
                if audio.start_talk():
                    print("Talk session started")
                else:
                    print("Failed to start talk")
            
            elif cmd[0] == "stop":
                if audio.stop_talk():
                    print("Talk session stopped")
                else:
                    print("Failed to stop talk")
            
            elif cmd[0] == "volume" and len(cmd) > 1:
                vol = int(cmd[1])
                if audio.set_volume(vol):
                    print(f"Volume set to {vol}")
                else:
                    print("Failed to set volume")
            
            elif cmd[0] == "report" and len(cmd) > 2:
                dpid = int(cmd[1])
                value = int(cmd[2])
                if iot.report_dp(dpid, value):
                    print(f"Reported DP {dpid} = {value}")
                else:
                    print("Failed to report DP")
            
            elif cmd[0] == "quit":
                break
            
            else:
                print("Unknown command")
    
    except KeyboardInterrupt:
        print("\nStopping...")
    
    running = False
    audio.set_open(False)
    iot.stop()
    print("Done")

if __name__ == "__main__":
    main()

