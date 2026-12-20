from arduino.app_utils import App, Bridge
import json
import urllib.request
import urllib.error

# Your laptop's FastAPI server
LAPTOP_IP = "10.55.39.222"

HALL_URL = f"http://{LAPTOP_IP}:8000/api/hall"
ACCEL_URL = f"http://{LAPTOP_IP}:8000/api/accelerometer"


def send_data(url, payload):
    try:
        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(request, timeout=3) as response:
            print(f"Wi-Fi transmission successful: HTTP {response.status}")

    except Exception as error:
        print("Wi-Fi transmission error:", error)


# Receive Hall sensor readings from sketch.ino
def hall_reading(value):
    send_data(HALL_URL, {
        "value": int(value)
    })


# Receive accelerometer X, Y and Z readings from sketch.ino
def accelerometer_reading(xg, yg, zg):
    send_data(ACCEL_URL, {
        "x": float(xg),
        "y": float(yg),
        "z": float(zg)
    })


if __name__ == "__main__":
    Bridge.provide("hall_reading", hall_reading)
    Bridge.provide("accelerometer_reading", accelerometer_reading)

    print("Fabric Sensor Logger started")
    print("Hall sensor and accelerometer Wi-Fi callbacks registered")

    App.run()
