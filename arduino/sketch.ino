#include <Wire.h>
#include <Arduino_LSM6DSOX.h>
#include "Arduino_RouterBridge.h"

// Hall sensor remains connected to D2
const int hallPin = D2;

// Modulino Movement accelerometer
LSM6DSOXClass movementIMU(Wire1, 0x6A);

bool movementReady = false;

unsigned long previousLogTime = 0;
const unsigned long LOG_INTERVAL = 100;

void setup() {
  Serial.begin(115200);

  pinMode(hallPin, INPUT_PULLUP);

  Bridge.begin();

  delay(1000);

  // Try to initialize the accelerometer.
  // If it is not connected, the application continues with zero readings.
  movementReady = movementIMU.begin();

  Serial.println("Fabric Sensor Logger Started");
  Serial.println(movementReady
    ? "Accelerometer: READY"
    : "Accelerometer: NOT DETECTED - using zeros");

  Serial.println("Hall Sensor: READY");
}

void loop() {
  unsigned long currentTime = millis();

  if (currentTime - previousLogTime >= LOG_INTERVAL) {
    previousLogTime = currentTime;

    // Read Hall sensor
    int hallState = digitalRead(hallPin);
    Bridge.notify("hall_reading", hallState);

    // Default accelerometer readings
    float xg = 0.0;
    float yg = 0.0;
    float zg = 0.0;

    // Read actual acceleration only when the sensor is initialized
    if (movementReady && movementIMU.accelerationAvailable()) {
      movementIMU.readAcceleration(xg, yg, zg);
    }

    // Send all three acceleration axes
    Bridge.notify("accelerometer_reading", xg, yg, zg);
  }
}
