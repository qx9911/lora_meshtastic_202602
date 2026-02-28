import json
import time
import meshtastic
import meshtastic.serial_interface
import sys
from pubsub import pub

def onReceive(packet, interface):
    try:
        # print("Raw packet:", packet)
        if 'decoded' in packet:
            decoded = packet['decoded']
            if decoded.get('portnum') == 'TEXT_MESSAGE_APP' and 'text' in decoded:
                sender_id = packet.get('fromId', 'Unknown')
                message = decoded['text']
                print(f"\n=> [DEVICE B] Received new message! From [{sender_id}]: {message}", flush=True)
                # Terminate after receiving the message successfully
                # sys.exit(0)
    except Exception as e:
        print(f"Error parsing packet: {e}", flush=True)

def main(com_port):
    print(f"[DEVICE B] Starting receive script on port {com_port}...", flush=True)
    pub.subscribe(onReceive, "meshtastic.receive")
    
    interface = None
    try:
        interface = meshtastic.serial_interface.SerialInterface(devPath=com_port)
        print(f"[DEVICE B] Successfully connected to {com_port}! Listening for messages...", flush=True)
        # We will keep it running here so we can see incoming messages
        while True:
            time.sleep(1)
    except Exception as e:
        print(f"Error: {e}", flush=True)
    finally:
        if interface:
            interface.close()
            print("[DEVICE B] Connection closed.", flush=True)

if __name__ == "__main__":
    com_port = sys.argv[1] if len(sys.argv) > 1 else 'COM13'
    main(com_port)
