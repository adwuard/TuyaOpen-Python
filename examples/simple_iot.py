#!/usr/bin/env python3
"""
Simple IoT example - Basic data point handling
"""
import sys
import os

# Add parent directory to path to use local tuya_python module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from tuya_python import TuyaIoT, DPType

def on_dp_received(dpid, value, dp_type):
    print(f"Received DP: id={dpid}, value={value}, type={dp_type}")

def on_event(event_id, event_data):
    print(f"IoT Event: {event_id}, data={event_data}")

def main():
    
    iot = TuyaIoT(
        product_key="qhivvyqawogv04e4",
        uuid="uuid5647b249207c0982",
        authkey="pkeUy8EmOQVlPVtrlTpcl9zEOFj9wFMZ",
        software_ver="1.0.0"
    )
    
    iot.set_dp_handler(on_dp_received)
    iot.set_event_handler(on_event)
    iot.init()
    iot.start()
    iot.show_qrcode()
    
    try:
        while True:
            iot.yield_loop()
    except KeyboardInterrupt:
        print("\nExiting...")
        iot.stop()

if __name__ == "__main__":
    main()

