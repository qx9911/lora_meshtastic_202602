# Meshtastic Heltec V3 Setup & Testing Summary

This document summarizes the process of setting up two Heltec V3 devices (A and B) to communicate via the Meshtastic LoRa network using Python.

## 1. Upgrading Firmware (When Web Flasher Fails)

If the official web flasher (flasher.meshtastic.org) fails to connect or write to the device, we used the command-line approach with `esptool`.

### Steps:
1. **Download Firmware:** Downloaded the latest stable release for Heltec V3 from the official Meshtastic GitHub repository (e.g., `firmware-heltec-v3-2.7.15.567b8ea.bin`).
2. **Setup Environment:** Extracted the firmware archive and located the `device-install.bat` flash script.
3. **Identify Port:** Verified the COM port the device was connected to (e.g., COM13) using PowerShell (`[System.IO.Ports.SerialPort]::GetPortNames()`).
4. **Flash Command:** Ran the installation script via Command Prompt/PowerShell, specifying the target firmware and the COM port:
   ```powershell
   .\device-install.bat -f firmware-heltec-v3-2.7.15.567b8ea.bin -p COM13
   ```
5. **Wait for Completion:** `esptool` erases the flash and writes the new firmware. The device restarts automatically upon completion.

## 2. Setting Up Heltec V3 for Communication

For two devices to talk to each other, their core radio configurations must match exactly. We encountered issues where devices were on different "wavelengths" despite having the same firmware.

### Key Configurations Verified/Aligned:
*   **Region:** Both devices must be set to the same region (e.g., `TW` for Taiwan) to use the correct legal frequency bands.
*   **Modem Preset:** Both must use the same modulation settings (e.g., `LONG_FAST`). If one is on `LONG_FAST` and the other on `SHORT_TURBO`, they cannot hear each other.
*   **Encryption Key (PSK):** The channel pre-shared key must match. We reset both to the public default key (`AQ==`).
*   **Bluetooth Configuration:** Ensured Bluetooth was enabled (`bluetooth.enabled = true`) and set to a specific mode (e.g., `FIXED_PIN` with PIN `123456`) to allow reliable connection via the mobile Meshtastic App for testing "off-grid" scenarios.

### Using Python CLI for Quick Config:
We used the `meshtastic` Python module directly from the terminal to apply these settings without the phone app:
```powershell
python -m meshtastic --port COM3 --set lora.region TW
python -m meshtastic --port COM3 --set bluetooth.enabled true
python -m meshtastic --port COM3 --ch-set psk default --ch-index 0
```

## 3. Python Code for Control (Sending & Receiving)

We created two separate Python scripts to act as a send/receive interface via PC.

### Receiving (`receive_mesh.py`):
Listens to a specific COM port and prints incoming messages using `pubsub`.

```python
import meshtastic
import meshtastic.serial_interface
from pubsub import pub
import time
import sys

def onReceive(packet, interface):
    try:
         if 'decoded' in packet and 'text' in packet['decoded']:
            text = packet['decoded']['text']
            sender = packet.get('fromId', 'Unknown')
            print(f"\n=> [DEVICE] Received new message! From [{sender}]: {text}")
    except Exception as e:
        print(f"Error parsing packet: {e}")

def main(com_port):
    print(f"[DEVICE] Starting receive script on port {com_port}...")
    try:
        # Connect to the radio
        interface = meshtastic.serial_interface.SerialInterface(devPath=com_port)
        pub.subscribe(onReceive, "meshtastic.receive.text")
        print(f"[DEVICE] Successfully connected to {com_port}! Listening for messages...\n")
        
        while True:
            time.sleep(1) # Keep the script running
            
    except Exception as ex:
        print(f"Error: {ex}")
    finally:
        if 'interface' in locals():
            interface.close()
            print("[DEVICE] Connection closed.")

if __name__ == "__main__":
    port = sys.argv[1] if len(sys.argv) > 1 else 'COM3'
    main(port)
```

### Sending (`send_mesh.py`):
Connects to a specific COM port, sends a targeted text string to the broadcast channel, and disconnects.

```python
import meshtastic
import meshtastic.serial_interface
import sys

def send_message(com_port):
    print(f"[DEVICE] Connecting to Heltec V3 via USB on {com_port}...")
    try:
        # Start the connection
        interface = meshtastic.serial_interface.SerialInterface(devPath=com_port)
        print("[DEVICE] Successfully connected!")

        # Define the message
        msg = "Hi Device B! Did you get this message from Device A?"
        print(f"[DEVICE] Sending message: {msg}")

        # Send to the default channel
        interface.sendText(msg)
        print("[DEVICE] Message sent successfully!")

        # Close the connection
        interface.close()
        print("[DEVICE] Connection closed.")
        
    except Exception as e:
        print(f"Error connecting or sending: {e}")

if __name__ == "__main__":
    port = sys.argv[1] if len(sys.argv) > 1 else 'COM3'
    send_message(port)
```

## 4. Key Troubleshooting Learnings

*   **`PermissionError(13, '存取被拒。')`**: This means the COM port is locked by another program. Common culprits are the Meshtastic Web Flasher tab, Arduino IDE Serial Monitor, or a dangling Python script running in the background. Stopping the process or re-plugging the USB resolves this.
*   **"Message sent but not received"**: If device A says sent but B's screen doesn't show it, and A/B are right next to each other, they might be *too close*, causing radio overload. Separate them by a few meters. If that fails, double-check that `Modem Preset` and `PSK` (Channel keys) match perfectly. The mobile App's "QR Code Scan" feature is the most foolproof method for syncing channel configurations.
