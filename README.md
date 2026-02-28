# Heltec V3 與 LoRa 應用完整指南 (Meshtastic & 私有 IoT)

這份文件總結了如何將 Heltec V3 設備設定為 Meshtastic 節點、使用 Python 控制收發，以及針對不同應用情境的 LoRa 硬體挑選建議。

---

## 一、 Heltec V3 韌體升級 (Firmware Upgrade)

當官方網頁版燒錄器 (flasher.meshtastic.org) 無法成功連線或燒錄時，最穩健的做法是使用命令列工具 `esptool`。

### 燒錄步驟：
1. **下載韌體：** 至 Meshtastic 官方 GitHub Release 頁面，下載對應 `heltec-v3` 的最新版固件壓縮檔。
2. **解壓縮並找到安裝腳本：** 解壓縮後，裡面會有 `device-install.bat` (Windows) 或 `device-install.sh` (Mac/Linux)。
3. **確認 COM Port：** 將設備接上電腦，在 PowerShell 中執行 `[System.IO.Ports.SerialPort]::GetPortNames()` 確認剛接上的通訊埠（例如 `COM13`）。
4. **執行燒錄指令：** 在終端機進入解壓縮的目錄，執行以下指令：
   ```powershell
   .\device-install.bat -f firmware-heltec-v3-2.7.15.567b8ea.bin -p COM13
   ```
5. **等待完成：** 腳本會自動清除舊資料 (Erase Flash) 並寫入新系統。完成後設備會自動重啟，OLED 螢幕亮起即代表成功。

---

## 二、 Meshtastic 頻段與 App 設定 (同步設定)

為了確保多台設備（或是與台灣社群玩家）能完美互通，我們必須將設備的核心無線電參數統一。

### 必備的「通關密語」設定：
在 Meshtastic 手機 App (或是透過 Python CLI) 必須確認以下三項一致：
1. **地區 (Region)：** 設為 **`TW` (Taiwan)** (台灣合法可用頻段約落在 920.0 - 925.0 MHz)。
2. **調變預設模式 (Modem Preset)：** 設為 **`LongFast`** (長距離與較快傳輸，這是全球與台灣公開群的標準預設)。
3. **頻道與加密金鑰 (Channel / PSK)：** 主頻道 (Primary) 名稱維持預設，且金鑰 (PSK) 必須為預設值 **`Default`** (也就是 `AQ==`)。

### 如何使用手機 App 完美同步兩台設備：
若其中一台設定跑掉，最快的方法是用手機 App 直接傳送設定：
1. 將 **設備A** 透過藍牙連線至手機 App，進入「頻道 (Channels)」，點擊主頻道並選擇「分享 (Share) -> 顯示 QR Code」。
2. 中斷連線，將手機 App 改為藍牙連線至 **設備B**。
3. 進入「頻道 (Channels)」，點擊「掃描」按鈕，掃描剛才 A 設備的 QR Code，兩台設備的頻道與金鑰即完美同步。
   *(註：若手機連線要求配對 PIN 碼，請查看 Heltec V3 上的 OLED 小螢幕，上面會立刻秀出專屬的 6 位數字密碼)*

---

## 三、 Python 控制收發程式碼範例

透過電腦端的 Python 控制插著 USB 的設備，非常適合用來做定點中繼或自動化發送站。

**前置作業：**請確保電腦中已安裝所需套件：`pip install meshtastic pubsub serial`

### 1. 接收器腳本 (`receive_mesh.py`)
用於持續監聽指定的 COM Port，當收到新訊息時自動列印在終端機。

```python
import meshtastic
import meshtastic.serial_interface
from pubsub import pub
import time
import sys

def onReceive(packet, interface):
    try:
        # 解析收到封包中的文字內容
        if 'decoded' in packet and 'text' in packet['decoded']:
            text = packet['decoded']['text']
            sender = packet.get('fromId', 'Unknown')
            print(f"\n=> 收到新訊息！來自 [{sender}]: {text}")
    except Exception as e:
        print(f"解析封包失敗: {e}")

def main(com_port):
    print(f"正在啟動接收監聽，目標通訊埠: {com_port}...")
    try:
        # 建立與設備的連線
        interface = meshtastic.serial_interface.SerialInterface(devPath=com_port)
        pub.subscribe(onReceive, "meshtastic.receive.text")
        print(f"已成功連線至 {com_port}！開始等待訊息...\n")
        
        # 保持程式持續運行，不會立刻退出
        while True:
            time.sleep(1) 
            
    except Exception as ex:
        print(f"發生錯誤: {ex}")
    finally:
        if 'interface' in locals():
            interface.close()
            print("連線已關閉。")

if __name__ == "__main__":
    port = sys.argv[1] if len(sys.argv) > 1 else 'COM3'
    main(port)
```

### 2. 發送器腳本 (`send_mesh.py`)
執行後發送一條訊息並自動斷開連線。

```python
import meshtastic
import meshtastic.serial_interface
import sys

def send_message(com_port):
    print(f"正在嘗試透過 USB 連線至 {com_port}...")
    try:
        # 連線至設備
        interface = meshtastic.serial_interface.SerialInterface(devPath=com_port)
        print("連線成功！")

        # 設定欲發送之訊息
        msg = "Hi! 這是透過 Python 腳本自動發送的測試訊息！"
        print(f"準備發送: {msg}")

        # 發送至預設廣播頻道
        interface.sendText(msg)
        print("訊息發送成功！")

        # 發送完畢關閉連線，釋放資源
        interface.close()
        print("已安全斷開連線。")
        
    except Exception as e:
        print(f"連線或發送失敗: {e}")

if __name__ == "__main__":
    port = sys.argv[1] if len(sys.argv) > 1 else 'COM3'
    send_message(port)
```

**⚠️ 常見排除錯誤：**若在執行時遇到 `PermissionError(13, '存取被拒。')`，代表該 COM Port 正被網頁版管理介面、Arduino IDE 的 Serial Monitor、或之前另一支還被掛在背景運作未被終止的 Python 腳本佔用。請關閉佔用相關程式或直接重拔插 USB 設備。

---

## 四、 如何挑選適合的 LoRa 設備模組？

根據你的應用場景不同，挑選的 DIY 裸模組或開發板的科技樹也完全不同：

### 情境 1：想要加入 Meshtastic 全球網狀網路 (Mesh)
這類應用需要韌體對於 LoRa 晶片有極高且最底層的控制權，以達成複雜的分散式繞徑與加解密。
*   **挑選原則：** 必須是**「純 SPI 介面」**，且核心晶片最好是 **Semtech SX1262** 的模組。
*   **懶人推薦成品：** Heltec V3、LilyGO T-Echo、T-Beam。
*   **推薦 DIY 裸晶模組：** 億佰特 (Ebyte) 出品的 **`E22-900M22S`** (標準功率) 或 **`E22-900M30S`** (大功率 1W)。購買時請認明型號中有 **`M`**，代表它是支援 SPI 接腳。

### 情境 2：自製私有單純的遠端通訊/感測網路 (In-house IoT)
例如自己家裡溫濕度監測，不需要跟別人的設備連網，也不想自己在那邊弄複雜的網格路由器，只想輕鬆做到「A 端輸入文字、B 端輸出文字」的無腦無線通訊。
*   **挑選原則：** 強烈建議選用**「UART 序列埠透傳 / AT 控制」**的 LoRa 模組。這類模組會把雜七雜八的 RF 打包設定封裝在一顆內建微控制器 (MCU) 中，你只要像接普通的 Serial 藍牙模組一樣，丟訊息進去就對了。
*   **推薦 DIY 裸晶模組：** 億佰特 (Ebyte) 出品的 **`E220-900T22D`** (採用 LLCC68 晶片，性價比高) 或是 **`E22-900T22S`**。認明型號中有 **`T`** 或是 **`P`**，代表它支援直接的 Serial UART 透傳（TX/RX）。
