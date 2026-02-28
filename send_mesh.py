import sys
import meshtastic
import meshtastic.serial_interface

def send_message(com_port):
    try:
        print(f"[DEVICE A] Connecting to Heltec V3 via USB on {com_port}...", flush=True)
        interface = meshtastic.serial_interface.SerialInterface(devPath=com_port)
        print("[DEVICE A] Successfully connected!", flush=True)

        message = "Hi Device B! Did you get this message from Device A?"
        print(f"[DEVICE A] Sending message: {message}", flush=True)
        interface.sendText(message)
        print("[DEVICE A] Message sent successfully!", flush=True)

    except Exception as e:
        print(f"Error: {e}", flush=True)
        sys.exit(1)
    finally:
        if 'interface' in locals():
            interface.close()
            print("[DEVICE A] Connection closed.", flush=True)

if __name__ == "__main__":
    com_port = sys.argv[1] if len(sys.argv) > 1 else 'COM3'
    send_message(com_port)
