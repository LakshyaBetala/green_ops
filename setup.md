# GreenOps System Setup & Execution Guide

This document outines the specific configurations you need to change in the code and how to run both the Edge Gateway and the React Dashboard.

## 1. What You Need To Change

### ESP8266 Firmware
For each of the 4 ESP files (e.g., `greenops_esp8266_zone1.ino`), change the top configuration block:
```cpp
const char* ssid = "YOUR_WIFI_SSID";          // Change to your Wi-Fi name
const char* password = "YOUR_WIFI_PASSWORD";  // Change to your Wi-Fi password
const char* mqtt_server = "192.168.137.1";    // Change to your laptop's Wi-Fi IP Address
```

### Python Edge Gateway
In `greenops_edge.py`, simply modify your laptop's IP address:
```python
MQTT_BROKER = "192.168.137.1"                 # Change to your laptop's Wi-Fi IP Address
CAMERA_SOURCE = "http://10.9.84.177:4747/video" # Ensure this matches your live DroidCam IP
```

---

## 2. How to Run the Code

### Start the MQTT Broker
Ensure Mosquitto is running on your laptop. This handles the lightweight messaging between the Python edge gateway and the 4 ESP microcontrollers.

### 1. Flash the ESPs
Upload the specific Arduino `.ino` files to your 4 respective ESP8266 boards. Make sure your LEDs are connected directly to the `GND` and `D1` pins via their short and long legs. Power them on.

### 2. Run the Edge Compute Vision Model
Open up a terminal in this project folder and run the Python AI file:
```bash
pip install opencv-python paho-mqtt ultralytics onnxruntime flask flask-cors
python greenops_edge.py
```
*Note: This will download the ONNX model (if missing) and start a background Flask server on port 5000. The bounding boxes will display your camera feed.*

### 3. Run the Live Dashboard
Open a new terminal tab, enter the vite directory, and start the React dashboard:
```bash
cd vite-project
npm install
npm run dev
```
Click the local link (`http://localhost:5173`) to view the beautiful dashboard. It polls your Edge Gateway every second to visually show the live states of the 4 lighting grids.
