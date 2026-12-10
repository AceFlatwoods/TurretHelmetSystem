import cv2
import serial
import time
import json
import requests
from io import BytesIO
from ultralytics import YOLO

# ---------- Discord, put your own webhook here ----------
WEBHOOK_URL = "https://discord.com/api/webhooks/NUMBER/TOKEN"
COOLDOWN_SECONDS = 30
last_alert_time = 0

def send_discord_alert(message, image_frame=None):
    global last_alert_time
    now = time.time()
    if now - last_alert_time < COOLDOWN_SECONDS:
        return
    
    files = None
    if image_frame is not None:
        success, buffer = cv2.imencode('.jpg', image_frame)
        if success:
            image_bytes = BytesIO(buffer.tobytes())
            files = {
                "file": ("deteccion.jpg", image_bytes, "image/jpeg")
            }
    
    payload = {"content": message}
    
    try:
        if files:
            response = requests.post(WEBHOOK_URL, data=payload, files=files, timeout=10)
        else:
            response = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        
        if response.status_code in [200, 204]:
            last_alert_time = now
            print("[Discord] Alerta enviada.")
        else:
            print(f"[Discord] Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[Discord] Error de conexión: {e}")

# ---------- Serial ----------
SERIAL_PORT = "COM6"
BAUD_RATE = 115200

try:
    esp = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"[OK] Conectado a {SERIAL_PORT}")
except serial.SerialException as e:
    print(f"[ERROR] No se pudo abrir {SERIAL_PORT}: {e}")
    esp = None

# ---------- Modelo ----------
model = YOLO("hemlet.pt")

HEAD_CLASS = 0
HELMET_CLASS = 1

# ---------- Webcam ----------
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cv2.namedWindow("Deteccion", cv2.WINDOW_NORMAL)

# ---------- Servos ----------
SERVO_A_MIN, SERVO_A_MAX = 25, 115
SERVO_B_MIN, SERVO_B_MAX = 25, 135

INVERT_A = False
INVERT_B = True

# ---------- Apuntado ----------
AIM_Y_OFFSET = 0.75

# ---------- Suavizado ----------
last_a = 90.0
last_b = 90.0
ALPHA = 0.3

# ---------- Zona muerta ----------
DEADBAND = 2
prev_sent_a = None
prev_sent_b = None

# ---------- Láser ----------
laser_on = False

def boxes_overlap(box1, box2):
    x1_min, y1_min, x1_max, y1_max = box1
    x2_min, y2_min, x2_max, y2_max = box2
    return not (x1_max < x2_min or x2_max < x1_min or
                y1_max < y2_min or y2_max < y1_min)

def pixel_to_angle(cx, cy, frame_w, frame_h):
    a = (cy / frame_h) * (SERVO_A_MAX - SERVO_A_MIN) + SERVO_A_MIN
    b = (cx / frame_w) * (SERVO_B_MAX - SERVO_B_MIN) + SERVO_B_MIN
    if INVERT_A:
        a = SERVO_A_MAX + SERVO_A_MIN - a
    if INVERT_B:
        b = SERVO_B_MAX + SERVO_B_MIN - b
    return a, b

def send_angle(servo, angle):
    if esp is None:
        return
    angle = max(0, min(180, int(round(angle))))
    esp.write(f"{servo}:{angle}\n".encode())

def send_laser(state):
    """state: True para encender, False para apagar"""
    if esp is None:
        return
    esp.write(f"L:{1 if state else 0}\n".encode())

while True:
    ret, frame = cap.read()
    if not ret:
        break

    h, w = frame.shape[:2]
    results = model(frame, classes=[HEAD_CLASS, HELMET_CLASS],
                    imgsz=640, verbose=False)[0]

    head_boxes, helmet_boxes = [], []
    for box in results.boxes:
        cls_id = int(box.cls[0])
        coords = box.xyxy[0].tolist()
        if cls_id == HEAD_CLASS:
            head_boxes.append(coords)
        elif cls_id == HELMET_CLASS:
            helmet_boxes.append(coords)

    annotated_frame = results.plot()

    target_box = None
    target_is_ambiguous = False

    if head_boxes:
        candidate_box = max(head_boxes, key=lambda b: (b[2]-b[0])*(b[3]-b[1]))
        has_overlap = any(boxes_overlap(candidate_box, hb) for hb in helmet_boxes)
        if has_overlap:
            target_is_ambiguous = True
        else:
            target_box = candidate_box

    if target_box:
        x1, y1, x2, y2 = target_box
        cx = (x1 + x2) / 2
        cy = y1 + (y2 - y1) * AIM_Y_OFFSET

        a_target, b_target = pixel_to_angle(cx, cy, w, h)
        last_a = ALPHA * a_target + (1 - ALPHA) * last_a
        last_b = ALPHA * b_target + (1 - ALPHA) * last_b

        if prev_sent_a is None or abs(last_a - prev_sent_a) >= DEADBAND:
            send_angle("A", last_a)
            prev_sent_a = last_a

        if prev_sent_b is None or abs(last_b - prev_sent_b) >= DEADBAND:
            send_angle("B", last_b)
            prev_sent_b = last_b

        estado = "SIN casco"

        # Encender láser si hay objetivo sin casco
        if not laser_on:
            send_laser(True)
            laser_on = True

        send_discord_alert(
            f"Persona SIN casco detectada. Ángulo B: {int(last_b)}°",
            image_frame=annotated_frame
        )

        cv2.circle(annotated_frame, (int(cx), int(cy)), 6, (0, 0, 255), -1)
        cv2.putText(annotated_frame,
                    f"{estado}  A: {int(last_a)}  B: {int(last_b)}",
                    (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)

    else:
        # No hay objetivo (o es ambiguo): apagar láser
        if laser_on:
            send_laser(False)
            laser_on = False

    if target_is_ambiguous:
        cv2.putText(annotated_frame, "AMBIGUO: Casco/Cabeza solapados",
                    (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    cv2.imshow("Deteccion", annotated_frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
if esp:
    esp.close()
