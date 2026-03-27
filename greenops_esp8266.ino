#include <ESP8266WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// Wi-Fi Configuration
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// MQTT Configuration
const char* mqtt_server = "192.168.137.1"; // IP of the Edge Gateway (Laptop/Raspberry Pi)
const int mqtt_port = 1883;
const char* mqtt_topic = "building/classroom/grid_state";

// ESP8266 Configuration for this specific node
// Change this index for each of the 4 ESP8266s: 
// ESP #1 = 0, ESP #2 = 1, ESP #3 = 2, ESP #4 = 3
const int GRID_INDEX = 0; 
const int RELAY_PIN = D1; // Pin connected to the Relay (e.g. GPIO 5)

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

  Serial.println("");
  Serial.println("WiFi connected");
  Serial.println("IP address: ");
  Serial.println(WiFi.localIP());
}

void callback(char* topic, byte* payload, unsigned int length) {
  // Convert payload to String
  String message = "";
  for (int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  
  Serial.print("Message arrived [");
  Serial.print(topic);
  Serial.print("] ");
  Serial.println(message);

  // Parse JSON {"grid": [0, 1, 0, 1]}
  StaticJsonDocument<200> doc;
  DeserializationError error = deserializeJson(doc, message);

  if (error) {
    Serial.print(F("deserializeJson() failed: "));
    Serial.println(error.f_str());
    return;
  }

  // Extract grid array
  JsonArray grid = doc["grid"];
  
  // Read the specific grid index for this ESP
  int zoneState = grid[GRID_INDEX];
  
  if (zoneState == 1) {
    digitalWrite(RELAY_PIN, HIGH); // Turn Relay ON
    Serial.print("Zone ");
    Serial.print(GRID_INDEX + 1);
    Serial.println(" is Occupied. Light ON.");
  } else {
    // Optional Hysteresis: wait or delay before turning off to prevent flicker
    // (A simple approach here, but pure GreenOps edge might just send the exact state)
    // To implement simple software hysteresis, one could use millis() intervals
    digitalWrite(RELAY_PIN, LOW); // Turn Relay OFF
    Serial.print("Zone ");
    Serial.print(GRID_INDEX + 1);
    Serial.println(" is Empty. Light OFF.");
  }
}

void reconnect() {
  // Loop until we're reconnected
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    // Create a random client ID
    String clientId = "ESP8266Client-GridZone-";
    clientId += String(GRID_INDEX);
    
    // Attempt to connect
    if (client.connect(clientId.c_str())) {
      Serial.println("connected");
      // Subscribe to the topic
      client.subscribe(mqtt_topic);
      Serial.print("Subscribed to: ");
      Serial.println(mqtt_topic);
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      Serial.println(" try again in 5 seconds");
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW); // Initialize to OFF

  setup_wifi();
  
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop(); // Keeps MQTT connection alive and polls for messages
}
