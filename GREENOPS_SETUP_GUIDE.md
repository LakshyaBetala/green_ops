# Ultimate A-Z Guide: GreenOps ESP8266 Smart Lighting

This is the complete, start-to-finish guide to implementing your GreenOps minor project. It covers everything from wiring the hardware to finding your IP address, installing dependencies, and running the code and the **React Dashboard**.

---

## 1. Why is this new version better? (The "GreenOps" Edge Architecture)

Your previous system (`finalmain.py`) used an older HOG+SVM method and simple frame-differencing for motion detection, communicating directly to the ESPs via HTTP loops. 

**Here is why the new architecture maps perfectly to the research paper:**
1. **Edge Computation & ONNX**: Instead of doing basic motion detection, your laptop (The Edge Gateway) runs a state-of-the-art **YOLOv8 AI** using the highly optimized ONNX Runtime. This detects *stationary* humans, solving the biggest issue with PIR/Motion sensors (where lights turn off if you sit still).
2. **Aggressive Throttling (Green-Ops Paradox)**: Running AI at 30 FPS uses massive amounts of power, defeating the purpose of saving energy with smart lights. We explicitly throttle the Python code to **1 Frame Per Second (1 FPS)**. This solves the "Green-Ops Paradox" by guaranteeing the AI consumes less energy than the lights it saves.
3. **Decoupled MQTT Actuation**: Instead of the Python script halting while it sends HTTP requests to 4 different ESPs, the script instantly publishes a tiny payload `[1,0,0,0]` to an MQTT Broker. The 4 ESP8266s are entirely independent and just listen. If ESP 3 crashes, the rest of the system works perfectly!

---

## 2. How the Grid Detection Works (The Logic)

We are splitting the camera feed into **4 distinct zones** (a 2x2 Grid). When the Python code detects a person using the YOLO AI model, it calculates the **center** (centroid) of the person.

The screen is divided like this:
- **Zone 1 (Top-Left):** Controlled by ESP8266 #1 (Grid Index: 0)
- **Zone 2 (Top-Right):** Controlled by ESP8266 #2 (Grid Index: 1)
- **Zone 3 (Bottom-Left):** Controlled by ESP8266 #3 (Grid Index: 2)
- **Zone 4 (Bottom-Right):** Controlled by ESP8266 #4 (Grid Index: 3)

The Python script generates an array `[Z1, Z2, Z3, Z4]` where `1` means occupied and `0` means empty. For example, if someone is standing in the Top-Left of the camera, the script sends `{"grid": [1, 0, 0, 0]}`.
ESP #1 sees the `1` at the 0th position and turns its relay **ON**. The others turn **OFF**.

---

## 3. Wiring the Hardware (Direct LED Connection)

You have 4 ESP8266 microcontrollers. For **each** of them, you can connect an LED directly to the board without a relay:

1. **ESP8266 Pin GND** -> Connect to the **short leg** (Cathode) of the LED.
2. **ESP8266 Pin D1 (GPIO 5)** -> Connect to the **long leg** (Anode) of the LED.

*Note: The code specifically uses pin **D1** to provide 3.3V to the LED when occupied.*

---

## 4. Finding Your Laptop's IP Address

Your laptop (the "Edge Gateway") is the brain of the operation. Both the MQTT Broker and the Python script run here. The 4 ESP8266 devices need to know your laptop's IP address to connect to it.

**Mac:**
1. Open Terminal and type: `ipconfig getifaddr en0`
2. If it returns blank, type: `ipconfig getifaddr en1`
3. Write this IP address down (e.g., `192.168.1.5`).

**Windows:**
1. Open Command Prompt and type: `ipconfig`
2. Look for "IPv4 Address" under your main Wi-Fi adapter. Write it down.

---

## 5. Setting up MQTT (Mosquitto)

MQTT is the messenger that takes the `[1,0,0,0]` array from Python and instantly beams it to the ESP8266 over Wi-Fi.

**Mac:**
1. Open Terminal.
2. Install Homebrew (if you don't have it): `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`
3. Install Mosquitto: `brew install mosquitto`
4. Start the Broker: `brew services start mosquitto`

**Windows:**
1. Download Mosquitto from [mosquitto.org/download](https://mosquitto.org/download/).
2. Install it.
3. Open Windows Services, find "Mosquitto Broker", right-click and click "Start".

---

## 6. Coding the 4 ESP8266 Devices

I have created 4 separate code folders for you in this directory:
- `greenops_esp8266_zone1/greenops_esp8266_zone1.ino`
- `greenops_esp8266_zone2/greenops_esp8266_zone2.ino`
- `greenops_esp8266_zone3/greenops_esp8266_zone3.ino`
- `greenops_esp8266_zone4/greenops_esp8266_zone4.ino`

**Steps for each ESP:**
1. Open the `.ino` file in the Arduino IDE.
2. Go to **Sketch > Include Library > Manage Libraries**.
3. Search for and install:
   - **PubSubClient** by Nick O'Leary
   - **ArduinoJson** by Benoit Blanchon
4. Inside the code, change these **3 lines**:
   ```cpp
   const char* ssid = "YOUR_WIFI_SSID"; // Your Wi-Fi name
   const char* password = "YOUR_WIFI_PASSWORD"; // Your Wi-Fi password
   const char* mqtt_server = "192.168.137.1"; // Change THIS to the laptop IP address you found in Step 3!
   ```
5. Connect your first ESP8266 via USB, select its COM/Serial port, and hit **Upload**.
6. Repeat steps 4 and 5 for the other three ESP8266 devices using their respective Zone files.

---

## 7. Setting Up Python (The Edge Compute)

Your laptop acts as the "Edge Device". We will run the Python script `greenops_edge.py`.

1. Open a Terminal / Command Prompt in this folder (`/Users/apple/Downloads/DEISDG-esplight`).
2. Install the exact libraries needed:
   ```bash
   pip install opencv-python paho-mqtt ultralytics onnxruntime flask flask-cors
   ```
3. Open `greenops_edge.py` in a code editor and find line 11:
   ```python
   MQTT_BROKER = "192.168.137.1"
   ```
   **Change this** to your laptop's IP address (the same one you put in the Arduino code).
   - `CAMERA_SOURCE` is already pointing to your DroidCam at `"http://10.9.84.177:4747/video"`.

---

## 8. Setting Up the React Dashboard (`vite-project`)

The `vite-project` folder is your frontend monitor. We updated the Python Edge Gateway to quickly serve a Flask API on port 5000 so the frontend can display real-time statuses without extra wiring.

1. Open a new Terminal and navigate into the folder:
   ```bash
   cd /Users/apple/Downloads/DEISDG-esplight/vite-project
   ```
2. Install the necessary Node.js dependencies:
   ```bash
   npm install
   ```
3. Start the dashboard server:
   ```bash
   npm run dev
   ```
4. Click the `http://localhost:5173` link in the terminal to view your live visual dashboard!

---

## 9. Testing The Final System!

Everything is wired, flashed, and installed. Here is how you test it for your review tomorrow:

1. Make sure your laptop and all 4 ESP8266s are connected to the **same Wi-Fi network**.
2. Make sure Mosquitto is running on your laptop.
3. Plug in the power to your 4 ESP8266 breadboards.
4. Open the Arduino IDE Serial Monitor (Baud Rate: 115200) for one of the ESPs. You should see it say "WiFi connected" and "connected to MQTT".
5. Run the Python script on your laptop:
   ```bash
   python greenops_edge.py
   ```
   *(The first time, it will download a tiny YOLOv8 model. The background Flask server will automatically spin up on port 5000).*
6. Open your browser to your Vite Dashboard (`http://localhost:5173`).
7. You will see a 4-grid layout (Zone 1 to 4) updating live every second!
8. Walk around the room!
   - As you enter Zone 1, the Python script instantly publishes to MQTT and your ESP #1 LED turns **ON**.
   - The Vite Dashboard turns the card Green.
   - The framerate is intentionally slow (1 FPS) because this is **GreenOps**—we want to save electricity!

Good luck with your minor project review! You have a truly decoupled Edge AI architecture identical to the research paper with a beautiful modern dashboard attached.
