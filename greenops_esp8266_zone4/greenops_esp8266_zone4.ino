#include <ESP8266WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// Wi-Fi Configuration - CHANGE THESE TO YOUR WI-FI
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// MQTT Configuration
// IMPORTANT: Change this to your Laptop's IPv4 Address
const char* mqtt_server = "192.168.137.1"; 
const int mqtt_port = 1883;
const char* mqtt_topic = "building/classroom/grid_state";

// ZONE CONFIGURATION
// This is ESP #4 (Bottom-Right Grid Zone)
const int GRID_INDEX = 3; 
const int LED_PIN = D1; // Pin D1 connected directly to the positive (long) leg of the LED. Connect the short leg to GND.

WiFiClient espClient;
PubSubClient client(espClient);

void setup_wifi() {
  delay(10);
  Serial.println();
  Serial.print("Connecting to ");
  Serial.println(ssid);

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("WiFi connected");
}

void callback(char* topic, byte* payload, unsigned int length) {
  String message = "";
  for (int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  
  StaticJsonDocument<200> doc;
  DeserializationError error = deserializeJson(doc, message);
  if (error) return;

  JsonArray grid = doc["grid"];
  int zoneState = grid[GRID_INDEX];
  
  if (zoneState == 1) {
    digitalWrite(LED_PIN, HIGH); // Turn ON LED
    Serial.println("Zone 4 Occupied -> Light ON");
  } else {
    digitalWrite(LED_PIN, LOW);  // Turn OFF LED
    Serial.println("Zone 4 Empty -> Light OFF");
  }
}

void reconnect() {
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    String clientId = "ESP8266Client-Zone4";
    if (client.connect(clientId.c_str())) {
      Serial.println("connected");
      client.subscribe(mqtt_topic);
    } else {
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  setup_wifi();
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();
}
