#include <Servo.h>

#define SERVO_PIN_A   9
#define SERVO_PIN_B   10
#define LASER_PIN     8
#define SERIAL_BAUD   115200

Servo servoA;
Servo servoB;

String rxLine = "";

void setup() {
  Serial.begin(SERIAL_BAUD);

  servoA.attach(SERVO_PIN_A);
  servoB.attach(SERVO_PIN_B);

  servoA.write(90);
  servoB.write(90);

  pinMode(LASER_PIN, OUTPUT);
  digitalWrite(LASER_PIN, LOW); // Láser apagado al inicio

  Serial.println("[BOOT] Arduino Turret + Laser");
  Serial.println("Commands: A:<0-180> | B:<0-180> | X:<0-180> | L:<0|1>");
}

void loop() {
  while (Serial.available()) {
    char ch = (char)Serial.read();

    if (ch == '\n' || ch == '\r') {
      if (rxLine.length() > 0) {
        handleCommand(rxLine);
        rxLine = "";
      }
    } else {
      if (rxLine.length() < 32) rxLine += ch;
    }
  }
}

void handleCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  int colon = cmd.indexOf(':');
  if (colon < 1) {
    Serial.println("[WARN] Bad format. Use A:90 / B:90 / X:90 / L:1");
    return;
  }

  String target = cmd.substring(0, colon);
  target.toUpperCase();

  if (target == "L") {
    int state = cmd.substring(colon + 1).toInt();
    digitalWrite(LASER_PIN, state ? HIGH : LOW);
    Serial.print("[OK] Laser -> ");
    Serial.println(state ? "ON" : "OFF");
    return;
  }

  int angle = cmd.substring(colon + 1).toInt();
  angle = constrain(angle, 0, 180);

  if (target == "A") {
    servoA.write(angle);
    Serial.print("[OK] A -> ");
    Serial.println(angle);
  }
  else if (target == "B") {
    servoB.write(angle);
    Serial.print("[OK] B -> ");
    Serial.println(angle);
  }
  else if (target == "X") {
    servoA.write(angle);
    servoB.write(angle);
    Serial.print("[OK] A & B -> ");
    Serial.println(angle);
  }
  else {
    Serial.print("[WARN] Unknown target: ");
    Serial.println(target);
  }
}