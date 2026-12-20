
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import asyncio
import csv
import json
import random
import re
import time
import uuid
from datetime import datetime

BASE = Path(__file__).parent
RUNS_DIR = Path.home() / "Documents" / "FabricDetection" / "Runs"

app = FastAPI(title="Fabric Detection Logger")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

state = {
    "status": "IDLE",
    "run_id": None,
    "config": None,
    "sample_count": 0,
    "start_monotonic": None,
    "paused_total": 0,
    "pause_started": None,
    "last_values": {},
    "run_dir": None,
    "csv_file": None,
    "csv_writer": None,
    "metadata": None,
    "events_file": None,
    "task": None,
    "hall_value": None,
    "hall_label": "WAITING",

    # Accelerometer readings
    "accel_x": 0.0,
    "accel_y": 0.0,
    "accel_z": 0.0,
    "accel_received": False
}


def clean(s):
    return re.sub(
        r'[^A-Za-z0-9_-]+',
        '-',
        str(s).strip()
    ).strip('-').upper() or 'NA'


def write_event(event, detail=None):
    if state.get("events_file"):
        rec = {
            "event": event,
            "timestamp": datetime.now().astimezone().isoformat()
        }

        if detail:
            rec["detail"] = detail

        state["events_file"].write(json.dumps(rec) + "\n")
        state["events_file"].flush()


def save_meta():
    if state.get("metadata") and state.get("run_dir"):
        with open(
            state["run_dir"] / "metadata.json",
            "w",
            encoding="utf-8"
        ) as f:
            json.dump(state["metadata"], f, indent=2)


def close_files():
    for key in ("csv_file", "events_file"):
        f = state.get(key)

        if f:
            try:
                f.flush()
                f.close()
            except Exception:
                pass

    state["csv_file"] = None
    state["events_file"] = None
    state["csv_writer"] = None


def make_run(config):
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    fabric_parts = [
        f"{clean(f['type'])}-{f['kg']:g}KG"
        for f in config["fabrics"]
    ]

    fabric_code = (
        "MIXED"
        if len(fabric_parts) > 1
        else (
            clean(config["fabrics"][0]["type"])
            if config["fabrics"]
            else "NOFABRIC"
        )
    )

    total = sum(float(f["kg"]) for f in config["fabrics"])
    total_code = f"{total:g}KG"

    prefix = (
        f"{clean(config['dut'])}_"
        f"{clean(config['doe'])}_"
        f"{fabric_code}_"
        f"{total_code}"
    )

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = f"{prefix}_{stamp}_{uuid.uuid4().hex[:4].upper()}"

    run_dir = RUNS_DIR / run_id
    run_dir.mkdir()

    sensors = config["sensors"]

    columns = ["timestamp", "elapsed_s"]

    for sensor in sensors:
        if sensor == "vibration":
            columns.extend(["accel_x", "accel_y", "accel_z"])
        else:
            columns.append(sensor)

    csvf = open(
        run_dir / "sensor_data.csv",
        "w",
        newline="",
        encoding="utf-8"
    )

    writer = csv.writer(csvf)
    writer.writerow(columns)

    events = open(
        run_dir / "events.jsonl",
        "w",
        encoding="utf-8"
    )

    has_hardware = "hall" in sensors
    has_simulated = any(
        s in sensors for s in ("pressure", "current")
    )

    if has_hardware and has_simulated:
        mode = "hardware+simulation"
    elif has_hardware:
        mode = "hardware"
    else:
        mode = "simulation"

    metadata = {
        "run_id": run_id,
        "title": config.get("title", ""),
        "dut": config["dut"],
        "doe": config["doe"],
        "fabric_composition": config["fabrics"],
        "total_fabric_kg": total,
        "sensors": sensors,
        "csv_columns": columns,
        "device": config.get("device", "Arduino UNO Q"),
        "device_ip": config.get("device_ip", ""),
        "mode": mode,
        "start_time": datetime.now().astimezone().isoformat(),
        "end_time": None,
        "status": "RECORDING",
        "sample_count": 0,
        "sampling_rate_requested_hz": config.get("sampling_rate", 10),
        "sampling_rate_actual_hz": None
    }

    state.update(
        status="RECORDING",
        run_id=run_id,
        config=config,
        sample_count=0,
        start_monotonic=time.monotonic(),
        paused_total=0,
        pause_started=None,
        last_values={},
        run_dir=run_dir,
        csv_file=csvf,
        csv_writer=writer,
        metadata=metadata,
        events_file=events
    )

    write_event("START", {"configuration": config})
    save_meta()

    return run_id


async def sampler():
    while state["status"] in ("RECORDING", "PAUSED"):

        if state["status"] == "PAUSED":
            await asyncio.sleep(0.1)
            continue

        config = state["config"]
        now = datetime.now().astimezone().isoformat()

        elapsed = (
            time.monotonic()
            - state["start_monotonic"]
            - state["paused_total"]
        )

        values = {}

        # Real accelerometer readings received over Wi-Fi.
        # Remain zero until the Arduino sends actual readings.
        if "vibration" in config["sensors"]:
            values["accel_x"] = state["accel_x"]
            values["accel_y"] = state["accel_y"]
            values["accel_z"] = state["accel_z"]

        # Existing simulated pressure sensor.
        if "pressure" in config["sensors"]:
            values["pressure"] = round(
                100 + random.gauss(0, 2.2), 3
            )

        # Existing simulated current sensor.
        if "current" in config["sensors"]:
            values["current"] = round(
                1.5 + random.gauss(0, .18), 4
            )

        # Actual Hall sensor data received over Wi-Fi.
        if "hall" in config["sensors"]:
            values["hall"] = (
                state["hall_value"]
                if state["hall_value"] is not None
                else ""
            )

        state["last_values"] = {
            "timestamp": now,
            "elapsed_s": round(elapsed, 4),
            **values
        }

        row = [now, round(elapsed, 5)]

        for sensor in config["sensors"]:
            if sensor == "vibration":
                row.extend([
                    values["accel_x"],
                    values["accel_y"],
                    values["accel_z"]
                ])
            else:
                row.append(values.get(sensor, ""))

        state["csv_writer"].writerow(row)

        state["sample_count"] += 1
        state["metadata"]["sample_count"] = state["sample_count"]

        if state["sample_count"] % 10 == 0:
            state["csv_file"].flush()
            save_meta()

        await asyncio.sleep(
            1 / max(float(config.get("sampling_rate", 10)), 1)
        )


@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/status")
def status():
    return {
        "status": state["status"],
        "run_id": state["run_id"],
        "sample_count": state["sample_count"],
        "values": state["last_values"],
        "simulation": (
            state["config"] is None
            or "hall" not in state["config"]["sensors"]
        ),
        "hall_status": state["hall_label"],
        "accelerometer_received": state["accel_received"]
    }


@app.post("/api/hall")
async def receive_hall(data: dict):
    try:
        value = int(data.get("value"))
    except (TypeError, ValueError):
        return {"error": "Invalid Hall sensor value"}

    if value not in (0, 1):
        return {"error": "Hall sensor value must be 0 or 1"}

    state["hall_value"] = value

    if value == 0:
        state["hall_label"] = "MAGNET_DETECTED"
    else:
        state["hall_label"] = "NO_MAGNET"

    return {
        "received": True,
        "value": value,
        "status": state["hall_label"]
    }


@app.post("/api/accelerometer")
async def receive_accelerometer(data: dict):
    try:
        x = float(data.get("x"))
        y = float(data.get("y"))
        z = float(data.get("z"))

        if not all(map(lambda v: abs(v) < 1000, (x, y, z))):
            return {"error": "Invalid accelerometer reading"}

    except (TypeError, ValueError):
        return {"error": "Invalid accelerometer data"}

    state["accel_x"] = round(x, 4)
    state["accel_y"] = round(y, 4)
    state["accel_z"] = round(z, 4)
    state["accel_received"] = True

    return {
        "received": True,
        "x": state["accel_x"],
        "y": state["accel_y"],
        "z": state["accel_z"]
    }


@app.post("/api/start")
async def start(config: dict):
    if state["status"] in ("RECORDING", "PAUSED"):
        return {"error": "A run is already active"}

    if not config.get("sensors"):
        return {"error": "Select at least one sensor"}

    if not config.get("fabrics"):
        return {"error": "Add at least one fabric and its quantity"}

    try:
        rid = make_run(config)
        state["task"] = asyncio.create_task(sampler())

        return {
            "run_id": rid,
            "status": state["status"]
        }

    except Exception as e:
        close_files()
        return {"error": f"Could not start recording: {e}"}


@app.post("/api/pause")
def pause():
    if state["status"] != "RECORDING":
        return {"error": "Not recording"}

    state["status"] = "PAUSED"
    state["pause_started"] = time.monotonic()

    write_event("PAUSE")
    state["metadata"]["status"] = "PAUSED"
    save_meta()

    return {"status": "PAUSED"}


@app.post("/api/resume")
def resume():
    if state["status"] != "PAUSED":
        return {"error": "Not paused"}

    state["paused_total"] += (
        time.monotonic() - state["pause_started"]
    )

    state["pause_started"] = None
    state["status"] = "RECORDING"

    write_event("RESUME")
    state["metadata"]["status"] = "RECORDING"
    save_meta()

    return {"status": "RECORDING"}


async def finish(status_name):
    if state["status"] not in ("RECORDING", "PAUSED"):
        return {"error": "No active run"}

    if state["status"] == "PAUSED" and state["pause_started"]:
        state["paused_total"] += (
            time.monotonic() - state["pause_started"]
        )

    write_event(status_name)

    if state["metadata"]:
        state["metadata"]["status"] = status_name
        state["metadata"]["end_time"] = (
            datetime.now().astimezone().isoformat()
        )

        state["metadata"]["active_duration_s"] = round(
            time.monotonic()
            - state["start_monotonic"]
            - state["paused_total"],
            4
        )

        state["metadata"]["sample_count"] = state["sample_count"]
        save_meta()

    state["status"] = status_name
    close_files()

    if state.get("task") and not state["task"].done():
        state["task"].cancel()

    return {
        "status": status_name,
        "run_id": state["run_id"]
    }


@app.post("/api/stop")
async def stop():
    return await finish("COMPLETED")


@app.post("/api/cancel")
async def cancel():
    return await finish("CANCELLED")


@app.get("/api/runs")
def runs():
    out = []

    if RUNS_DIR.exists():
        for d in sorted(RUNS_DIR.iterdir(), reverse=True):
            mf = d / "metadata.json"

            if d.is_dir() and mf.exists():
                try:
                    out.append(json.loads(mf.read_text()))
                except Exception:
                    pass

    return out


@app.get("/api/run/{run_id}/csv")
def get_csv(run_id: str):
    p = RUNS_DIR / run_id / "sensor_data.csv"

    if p.exists():
        return FileResponse(
            p,
            filename=f"{run_id}.csv"
        )

    return {"error": "CSV not found"}


@app.get("/api/run/{run_id}/metadata")
def get_metadata(run_id: str):
    p = RUNS_DIR / run_id / "metadata.json"

    if p.exists():
        return json.loads(p.read_text())

    return {"error": "Run not found"}
