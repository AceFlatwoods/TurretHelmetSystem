# Protection Compliance System (AKA Turret Helmet System)

A smart surveillance system that detects whether people are wearing safety helmets, tracks them with a small motorized turret, points a laser at those without a helmet, and sends photographic evidence to Discord in real time.

## Overview

Helmet Bot combines computer vision, machine learning, and physical actuation to automate safety-helmet compliance monitoring. A webcam feeds video to a YOLO-based detector that classifies people as wearing or not wearing a helmet. When a person without a helmet is detected, a two-axis servo turret follows them and a laser pointer marks the target. A snapshot of the annotated frame is sent to a Discord channel via webhook as evidence.

The system runs on a laptop (vision + decision logic) connected over serial to an Arduino (servo and laser control).

## Visual Evidences
| Image 1 | Image 2 | Image 3 |
| :---: | :---: | :---: |
| ![LaserPoint01](<img width="250" alt="image" src="https://github.com/user-attachments/assets/8f08bfdf-a747-4644-97af-351659a909b6" />) | ![LaserPoint02](<img width="250" alt="image" src="https://github.com/user-attachments/assets/eb12d82c-8da4-4ade-a6d4-23d3dcb93551" />) | ![LaserPoint03](<img width="250" alt="image" src="https://github.com/user-attachments/assets/5681855c-45ef-4ff4-ba26-87997dcc8dfc" />) |
| System pointing at someone | System pointing at someone again | System ignoring person with helmet and pointing at someone without one |

## How It Works

1. **Capture** — OpenCV reads frames from the webcam.
2. **Detect** — The YOLO model (`hemlet.pt`) detects `head` and `helmet` bounding boxes.
3. **Decide** — If a head box has no overlapping helmet box, the person is considered "no helmet". If both boxes overlap (ambiguous detection), the target is ignored.
4. **Aim** — The center of the target box is mapped to pan/tilt angles, smoothed, and sent to the Arduino over serial.
5. **Signal** — The Arduino moves the servos and turns on the laser while a no-helmet target is active.
6. **Alert** — The annotated frame is posted to Discord through a webhook, rate-limited by a cooldown.

## Features

- Real-time helmet / no-helmet detection
- Two-axis motorized tracking with smoothing and deadband
- Ambiguity handling (ignores overlapping head/helmet detections)
- Laser signaling for no-helmet targets
- Discord alerts with annotated snapshot and cooldown
- Graceful degradation if the serial port or webhook is unavailable

## Limitations

- Detection accuracy depends on lighting, distance, and camera quality
- The model is trained for head/helmet detection; person detection may be unreliable
- Servo movement is slow relative to fast targets
- The laser is a low-power pointer used for signaling, not a safety device
- Requires a laptop for inference; not fully embedded

## Hardware

| Component | Connection |
|---|---|
| Servo A (tilt) | D9 |
| Servo B (pan) | D10 |
| Laser (2-pin module: S + GND) | D8 |
| Arduino | USB to laptop (COM port) |
| Webcam | USB / built-in |

Servos are powered from 5V with a common ground to the Arduino. The laser module is driven directly from D8 (signal used as supply).

## Software Requirements

- Python 3.9+
- `ultralytics`
- `opencv-python`
- `pyserial`
- `requests`

Install with:

```bash
pip install ultralytics opencv-python pyserial requests
```
Arduino side requires the `Servo` library (bundled with the Arduino IDE).

## Configuration

Key parameters in `main.py`:

| Parameter | Description |
|---|---|
| `SERIAL_PORT` | Arduino port (e.g. `COM6`, `/dev/ttyUSB0`) |
| `WEBHOOK_URL` | Discord webhook URL |
| `COOLDOWN_SECONDS` | Minimum time between Discord alerts |
| `SERVO_A_MIN/MAX` | Tilt angle limits |
| `SERVO_B_MIN/MAX` | Pan angle limits |
| `INVERT_A`, `INVERT_B` | Reverse axis direction if needed |
| `AIM_Y_OFFSET` | Vertical aim point within the head box (0.5 = center, 1.0 = bottom) |
| `ALPHA` | Smoothing factor for servo movement |
| `DEADBAND` | Minimum angle change before sending a new command |

## Serial Protocol

The Arduino accepts newline-terminated commands:

| Command | Action |
|---|---|
| `A:<0-180>` | Set tilt servo angle |
| `B:<0-180>` | Set pan servo angle |
| `X:<0-180>` | Set both servos |
| `L:0` / `L:1` | Laser off / on |

## Usage

1. Upload `turret.ino` to the Arduino.
2. Close the Arduino Serial Monitor (it locks the port).
3. Set `SERIAL_PORT` and `WEBHOOK_URL` in `main.py`.
4. Run:

```bash
python main.py
```

5. Press `q` in the video window to quit.

## License and Attribution

This project's code is original by me, but the "hemlet.pt" model file comes from https://github.com/meryemsakin/helmet-detection-yolov8. That model currently has no license, and all rights belong to the original author. Please contact the original author for authorization before using this model.
