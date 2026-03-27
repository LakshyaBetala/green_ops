import cv2
import time
import json
import logging
import threading
from flask import Flask, jsonify
from flask_cors import CORS
import paho.mqtt.client as mqtt
from ultralytics import YOLO
import os

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MQTT Configuration
MQTT_BROKER = "192.168.137.1"  # Replace with the IP address of the MQTT Broker (your laptop or external broker)
MQTT_PORT = 1883
MQTT_TOPIC = "building/classroom/grid_state"

# Flask Server Config
app = Flask(__name__)
CORS(app) # Allow Vite frontend to fetch data
global_grid_state = [0, 0, 0, 0]

@app.route('/status')
def status():
    return jsonify({"grid": global_grid_state})

def run_flask():
    app.run(host='0.0.0.0', port=5000, use_reloader=False)

# Configuration
CAMERA_SOURCE = "http://10.9.84.177:4747/video" # Defaulting to your DroidCam feed
FPS_LIMIT = 1     # 1 FPS inference throttling to reduce energy (GreenOps constraint)
GRID_SIZE = (2, 2) # 2x2 grid corresponding to 4 lighting zones

# Person Class ID in COCO dataset
PERSON_CLASS_ID = 0 

# Ensure ONNX model exists
onnx_model_path = 'yolov8n.onnx'
if not os.path.exists(onnx_model_path):
    logger.info("ONNX model not found. Downloading and exporting YOLOv8n to ONNX format...")
    pt_model = YOLO('yolov8n.pt')
    pt_model.export(format='onnx', dynamic=True)

# Initialize YOLO using ONNX runtime
logger.info(f"Loading YOLO model with ONNX runtime from {onnx_model_path}...")
model = YOLO(onnx_model_path, task='detect')

# Setup MQTT Client
mqtt_client = mqtt.Client()

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("Connected successfully to MQTT Broker.")
    else:
        logger.error(f"Failed to connect to MQTT Broker. return code: {rc}")

def setup_mqtt():
    mqtt_client.on_connect = on_connect
    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_start()  # Start the background thread
    except Exception as e:
        logger.error(f"MQTT Connection Error: {e}. Please ensure mosquitto broker is running.")

def run_edge_node():
    camera = cv2.VideoCapture(CAMERA_SOURCE)
    if not camera.isOpened():
        logger.error(f"Could not open camera source: {CAMERA_SOURCE}")
        return

    logger.info("Camera connected successfully. Starting Green-Ops Edge Vision system.")
    
    frame_counter = 0
    # Capture loop
    while True:
        ret, frame = camera.read()
        if not ret:
            logger.warning("Failed to grab frame.")
            time.sleep(1)
            continue
        
        # We only want to process at exactly 1 FPS. 
        # But cv2.VideoCapture buffers frames. Let's discard frames if we are throttling by time.
        # Alternatively, since we want 1 FPS exact inference rate, we can grab a frame, do inference, and sleep.
        # However, to avoid processing stale buffered frames, we should flush the buffer by reading repeatedly
        # or just grab latest.
        # Simple approach for 1 FPS: 
        
        height, width = frame.shape[:2]
        cell_height = height // GRID_SIZE[0]
        cell_width = width // GRID_SIZE[1]
        
        start_time = time.time()
        
        # 1. Run inference using ONNX model (GreenOps constraint)
        # We set conf=0.4 to filter low-confidence detections
        results = model(frame, classes=[PERSON_CLASS_ID], conf=0.4, verbose=False)
        
        # 2. Grid Mapping
        # Initialize occupancy for the 4 zones (2x2 grid)
        # Zones layout:
        # Zone 0 (top-left)    | Zone 1 (top-right)
        # Zone 2 (bottom-left) | Zone 3 (bottom-right)
        global global_grid_state
        grid_occupancy = [0, 0, 0, 0]
        
        for r in results:
            boxes = r.boxes
            for box in boxes:
                # Bounding box coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                
                # Compute centroid
                cx = (x1 + x2) / 2
                cy = (y1 + y2) / 2
                
                # Determine grid zone
                col = int(cx // cell_width)
                row = int(cy // cell_height)
                
                # Constrain col and row in case centroid is exactly on the edge
                col = min(col, GRID_SIZE[1] - 1)
                row = min(row, GRID_SIZE[0] - 1)
                
                grid_index = row * GRID_SIZE[1] + col
                grid_occupancy[grid_index] = 1
                
                # Draw bounding box and centroid
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 255), 2)
                cv2.circle(frame, (int(cx), int(cy)), 5, (0, 0, 255), -1)

        # Draw grid lines
        for i in range(1, GRID_SIZE[0]):
            cv2.line(frame, (0, i * cell_height), (width, i * cell_height), (255, 0, 0), 2)
        for j in range(1, GRID_SIZE[1]):
            cv2.line(frame, (j * cell_width, 0), (j * cell_width, height), (255, 0, 0), 2)
            
        # Put grid status on frame
        for i in range(GRID_SIZE[0]):
            for j in range(GRID_SIZE[1]):
                idx = i * GRID_SIZE[1] + j
                status = "ON" if grid_occupancy[idx] else "OFF"
                color = (0, 255, 0) if grid_occupancy[idx] else (0, 0, 255)
                cx = j * cell_width + 10
                cy = i * cell_height + 30
                cv2.putText(frame, f"Zone {idx+1}: {status}", (cx, cy), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # 3. Publish to MQTT and Update Global State
        global_grid_state = grid_occupancy
        payload = {"grid": grid_occupancy}
        mqtt_client.publish(MQTT_TOPIC, json.dumps(payload))
        logger.info(f"Published MQTT Payload: {payload}")
        
        # Display the frame
        cv2.imshow('GreenOps Vision: 1 FPS ONNX Object Detection', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
        # Inference and logic time
        processing_time = time.time() - start_time
        sleep_time = max(0, (1.0 / FPS_LIMIT) - processing_time)
        
        # Flush buffer before next read simulating continuous stream but grabbing latest
        if sleep_time > 0:
            time.sleep(sleep_time)

        # Flush OpenCV camera buffer to prevent lag in stream
        # Read a few quick frames to clear old ones
        for _ in range(5):
             camera.grab()

    camera.release()
    cv2.destroyAllWindows()
    mqtt_client.loop_stop()
    mqtt_client.disconnect()

if __name__ == "__main__":
    setup_mqtt()
    # Start flask server in a background thread
    threading.Thread(target=run_flask, daemon=True).start()
    
    run_edge_node()

