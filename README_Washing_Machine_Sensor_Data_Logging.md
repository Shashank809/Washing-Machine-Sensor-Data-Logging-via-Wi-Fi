# Washing Machine Sensor Data Logging via Wi-Fi

**KLE Technological University — Department of Electronics and Communication Engineering**  
**Senior Design Project | Semester VII | 2026–2027**

## Team

| Name | USN |
|---|---|
| Vishal A Angadi | 01FE23BEC095 |
| Vaishnavi D Chavan | 01FE23BEC111 |
| Shashank R Naik | 01FE23BEC150 |
| Ravi Ajay Gawade | 01FE23BEC193 |

## 1. Overview

This project implements a wireless sensor acquisition and data-logging system for washing-machine monitoring. An Arduino UNO Q reads a KY-003 Hall-effect sensor and an LSM6DSOX three-axis accelerometer. The Arduino Router Bridge forwards named notifications to `main.py`; the Python application sends the readings over Wi-Fi to a FastAPI backend hosted on a Windows 11 laptop. The backend stores each collection run separately as CSV and serves a browser dashboard for status, session control, run history, metadata and CSV downloads.

This README covers **Project B only**. The separate Edge AI model deployment project is excluded.

## 2. Architecture

```text
KY-003 Hall sensor (D2) ─┐
                        ├─> Arduino UNO Q sketch ─> Arduino Router Bridge
LSM6DSOX (Wire1, 0x6A) ─┘                              │
                                                       v
                                                Python main.py
                                                       │ HTTP over Wi-Fi
                                                       v
                                      FastAPI backend on Windows laptop
                                           │                 │
                                           v                 v
                                    CSV run storage     Web dashboard
```

## 3. Hardware setup

| Component | Connection / configuration |
|---|---|
| Arduino UNO Q | Main acquisition and communication platform. |
| KY-003 Hall sensor | Digital output to D2; configure as `INPUT_PULLUP`. LOW (`0`) = magnet detected; HIGH (`1`) = no magnet. |
| LSM6DSOX (Modulino Movement) | Qwiic interface; I2C through `Wire1`; address `0x6A`; acceleration in g. |
| Laptop | Windows 11; same Wi-Fi network as Arduino UNO Q; hosts FastAPI and dashboard. |

The reported sketch uses `LOG_INTERVAL = 100` ms and `millis()` scheduling, equivalent to a nominal 10 Hz sampling interval. If the accelerometer is not detected during startup, the sketch continues with zero acceleration values.

For repeatable stationary measurements, keep the sensor fixed in orientation. Actual washing-machine vibration testing and rigid mounting were listed as pending in the report; do not treat tabletop or handheld data as washing-machine vibration data.

## 4. Software and dependencies

| Layer | Named software / dependency | Reported version |
|---|---|---|
| Board programming | Arduino IDE / Arduino App Lab | Not recorded |
| Accelerometer | `Arduino_LSM6DSOX` library | Not recorded |
| Bridge | Arduino Router Bridge | Exact package/header version not recorded |
| Python runtime | Python on the UNO Q Linux environment and laptop | Not recorded |
| Backend | FastAPI | Not recorded |
| Server | Uvicorn | Not recorded |
| Development serial support | PySerial | Not recorded; used during development/testing |
| Frontend | HTML, CSS, JavaScript | No external framework specified |
| Storage | CSV | File format |

**Important:** The supplied project report does not state exact version numbers. Capture the actual versions from the machines and libraries used for the final working build. Do not substitute guessed version numbers.

### Header-file / import verification

The report names `Arduino_LSM6DSOX` and `Wire1`, but does not reproduce the sketch include lines. Verify these against the working `sketch.ino`. `Wire.h` is the Arduino I2C interface header and `Arduino_LSM6DSOX.h` is the expected header associated with the named library; confirm exact spelling in the installed library. The exact Router Bridge header/API and Python Bridge package imports are not specified in the report, so copy them from the working source/environment rather than guessing.

The report does not show the full imports in `main.py` or `app.py`. Any additional HTTP client or helper package must be identified from those source files and included in the dependency record.

## 5. Execution environments

- **Arduino UNO Q:** Linux-based board environment; runs the sensor sketch and `main.py` Bridge communication application.
- **Windows laptop:** Windows 11; runs the FastAPI/Uvicorn backend and hosts CSV storage and dashboard.
- **Network:** Both devices must be connected to the same Wi-Fi network. The board sends requests to the laptop's local IP address on TCP port `8000`.
- **Browser:** Used to access the web-based dashboard.

## 6. Recommended project structure

The report identifies the source filenames but does not provide a complete repository tree. A clean handover can use this structure, adjusted to match the actual source folders:

```text
washing-machine-logger/
  arduino/
    sketch.ino
  board-python/
    main.py
  backend/
    app.py
    static/
      index.html
      app.js
      style.css
  requirements.txt
  requirements-lock.txt
  README.md
```

The reported runtime storage folder is `Documents/FabricDetection/Runs`, with each data-collection run stored separately.

## 7. Install and configure

### Arduino environment

1. Install Arduino IDE or use Arduino App Lab.
2. Install/select the Arduino UNO Q board support/runtime. Record its exact version.
3. Install the `Arduino_LSM6DSOX` library and record its version.
4. Ensure the Router Bridge runtime/API used by the working sketch is available. Its exact package/version is not stated in the report.
5. Open `sketch.ino`, verify D2/`INPUT_PULLUP`, `Wire1`, I2C address `0x6A`, Bridge initialization and `LOG_INTERVAL = 100`.
6. Build and run the sketch on the Arduino UNO Q.

### Windows laptop backend

1. Install a Python runtime compatible with the actual backend code. The report does not provide its version.
2. Open a terminal in the folder containing `app.py`.
3. Create a virtual environment if setting up a fresh machine:

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   python -m pip install --upgrade pip
   ```

4. Install the named backend packages:

   ```powershell
   python -m pip install fastapi uvicorn
   ```

5. Install other packages only if they are imported by the actual source code. PySerial is named as a development/testing tool in the report; confirm whether the current runtime needs it.
6. Allow inbound TCP port `8000` through Windows Firewall.
7. Connect the laptop to the same Wi-Fi network as the board and note the laptop's local IP address.

### Arduino UNO Q Python application

`main.py` runs in the board's Linux environment and registers Bridge callbacks. The project report does not identify the Bridge Python package installation command or exact import names. Use the runtime supplied with the working Arduino UNO Q/App Lab environment; do not install a guessed package. Configure the backend destination in `main.py` to the laptop's current local IP and port `8000`.

## 8. Configuration reference

| Setting | Value |
|---|---|
| Serial baud | `115200` |
| Hall input | `D2` |
| Hall pin mode | `INPUT_PULLUP` |
| Hall logic | `0` = magnet detected; `1` = no magnet |
| Accelerometer bus | `Wire1` / I2C |
| Accelerometer address | `0x6A` |
| Acquisition interval | `100 ms` (`LOG_INTERVAL = 100`) |
| Backend host binding | `0.0.0.0` |
| Backend port | `8000` |
| Backend destination | Laptop local IP address |
| CSV run directory | `Documents/FabricDetection/Runs` |

## 9. Run the system

1. Power the Arduino UNO Q and connect both sensors.
2. Connect the board and laptop to the same Wi-Fi network.
3. Configure the laptop IP address in the board-side `main.py`.
4. In the laptop terminal, from the directory containing `app.py`, start the backend:

   ```powershell
   python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
   ```

5. Run the Arduino sketch.
6. Run `main.py` in the Arduino UNO Q environment with the configured Router Bridge runtime. The report does not record a universal launch command for this file; use the actual deployment procedure in the working project.
7. Open the dashboard using the URL configured by the project. Confirm that current sensor/system status is displayed.
8. Start a session. Use pause/resume as required, then stop or cancel the run.
9. Review run history and metadata, and download the CSV for the completed run.

Keep the Uvicorn terminal running while the dashboard and board communicate with the backend.

## 10. API endpoints

| Endpoint | Purpose |
|---|---|
| `/api/status` | Current system and sensor status |
| `/api/start` | Start a new data-collection session |
| `/api/pause` | Pause the current session |
| `/api/resume` | Resume a paused session |
| `/api/stop` | Stop the current session |
| `/api/cancel` | Cancel the current session |
| `/api/runs` | List recorded sessions |
| `/api/run/{id}/csv` | Download a run's CSV |
| `/api/run/{id}/metadata` | Retrieve run metadata |
| `/api/hall` | Receive Hall sensor readings |
| `/api/accelerometer` | Receive accelerometer readings |

The report gives endpoint paths and purposes, but not HTTP methods, JSON payload schemas, response schemas or authentication. Check `app.py` before integrating another client.

## 11. CSV contents

The report identifies these fields: Hall sensor state, `accel_x`, `accel_y`, `accel_z` and time-related information. Exact timestamp column names should be confirmed from an actual CSV sample. Acceleration values are in g.

## 12. Validation procedures

### Hall sensor

- Verify that Hall readings reach the backend and appear in the recorded data.
- Use the active-LOW interpretation: `0` means magnet detected and `1` means no magnet.
- The report says test datasets predominantly contained `1`; a complete magnet-detection validation sequence was not documented.

### Accelerometer

| Test | Reported result |
|---|---|
| Hand movement | X, Y and Z changed with movement and orientation; this is not machine vibration data. |
| Stationary table, no phone (~22.4 s) | X: +0.020 to +0.025 g; Y: +0.025 to +0.037 g; Z: +1.008 to +1.014 g. |
| Short transient (~7.8–8.1 s) | Y reached about 0.073 g; Z briefly changed to about 0.982 g and 1.024 g before returning near baseline. |
| Orientation test | Different axes became dominant as the sensor was rotated, demonstrating orientation response. |

### Communication and dashboard

- Confirm Wi-Fi connection and HTTP delivery to the laptop backend.
- Confirm dashboard status, session creation and CSV logging.
- Confirm run history and CSV download.
- The report records HTTP status code `200` responses and automatic hotspot reconnection after a board restart.

## 13. Troubleshooting

| Symptom | Checks |
|---|---|
| No backend readings | Check `main.py`, Bridge callbacks, laptop IP, shared Wi-Fi and port 8000. |
| Laptop unreachable | Check same-network connection and Windows Firewall inbound TCP rule for port 8000. |
| Accelerometer values remain zero | Check Qwiic, `Wire1`, address `0x6A` and sensor initialization. |
| Hall logic appears reversed | Confirm `INPUT_PULLUP` and active-LOW interpretation. |
| CSV not updating | Ensure a session is active and not paused/stopped/cancelled. |
| Dashboard cannot fetch data | Check the API base URL in the actual frontend source. |
| Board fails to reconnect | Check saved Wi-Fi / NetworkManager profile and automatic-connect setting. |

## 14. Record exact versions for reproducibility

The original report does **not** specify exact version numbers. Before submitting or sharing the project, complete the following record from the actual development systems:

| Item | How to check | Actual version |
|---|---|---|
| Windows build | `winver` | To be recorded |
| Laptop Python | `py --version` | To be recorded |
| FastAPI | `py -m pip show fastapi` | To be recorded |
| Uvicorn | `py -m pip show uvicorn` | To be recorded |
| PySerial (if used) | `py -m pip show pyserial` | To be recorded |
| Arduino IDE | Help > About | To be recorded |
| UNO Q board package | Arduino Boards Manager / App Lab details | To be recorded |
| Arduino_LSM6DSOX | Arduino Library Manager | To be recorded |
| Router Bridge | Board runtime / package details | To be recorded |
| Board Linux and Python | `uname -a`, `python3 --version` | To be recorded |
| Browser | Browser About page | To be recorded |

After testing the backend environment, capture its installed Python package set:

```powershell
python -m pip freeze > requirements-lock.txt
```

Reinstall that recorded set on a compatible Python environment with:

```powershell
python -m pip install -r requirements-lock.txt
```

Keep Arduino board and library versions in a separate record; `pip freeze` does not capture them.

## 15. Known limitations and future work

- Actual washing-machine vibration testing and fixed sensor mounting were pending.
- Higher-frequency vibration acquisition was pending; the current nominal rate is 10 Hz.
- RMS, peak, peak-to-peak, variance and FFT analysis were planned.
- Automatic unbalanced-load detection and ML-based condition classification were planned.
- Pressure and current sensor integration was not completed.
- Local buffering during Wi-Fi interruptions was identified for further completion and validation.

## 16. Handover checklist

- [ ] `sketch.ino`
- [ ] `main.py`
- [ ] `app.py`
- [ ] `static/index.html`, `static/app.js`, `static/style.css`
- [ ] Verified Python dependency file and lock file
- [ ] Arduino UNO Q board package and library version record
- [ ] Sample CSV and metadata from a test run
- [ ] This README
- [ ] Procedural Document and Execution Document

## 17. Source and accuracy note

Project-specific details in this README are based on the supplied Senior Design Project Report, Project B: Washing Machine Sensor Data Logging via Wi-Fi. Full source-code imports, exact dependency versions, request/response schemas, HTTP methods, launch command for `main.py`, and the exact dashboard URL are not included in that report and must be confirmed from the actual implementation. No unreported versions or API schemas have been invented.
