#!/usr/bin/env python3
"""Draws Images/spider_wiring_diagram.svg and .png - NAFSAN SPIDER V1, ESP32 edition.

Run:  python spider_wiring.py      (the PNG needs Chrome or Edge, the SVG does not)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import esp_wiring  # noqa: E402

ROOT = os.path.dirname(HERE)
CFG = {
    "title": "NAFSAN SPIDER V1",
    "servos": [("S1", ("FRONT-LEFT", "hip")), ("S2", ("FRONT-LEFT", "knee")),
               ("S3", ("FRONT-RIGHT", "hip")), ("S4", ("FRONT-RIGHT", "knee")),
               ("S5", ("REAR-LEFT", "hip")), ("S6", ("REAR-LEFT", "knee")),
               ("S7", ("REAR-RIGHT", "hip")), ("S8", ("REAR-RIGHT", "knee"))],
    "sonar": "HC-SR04P (eyes, in the head)",
    "buck_amps": "3 A",
    "map_title": "WHICH SERVO IS WHICH",
    "map_lines": ["Robot seen from above, head at the front:",
                  "  FRONT-LEFT  hip S1 · knee S2      FRONT-RIGHT hip S3 · knee S4",
                  "  REAR-LEFT   hip S5 · knee S6      REAR-RIGHT  hip S7 · knee S8",
                  "  (S1..S8 = PCA9685 outputs 0..7)",
                  "Hip servo (in the body plate) swings the leg forward / back.",
                  "Knee servo (on the hip part) lifts the leg.",
                  "HC-SR04P: VCC → 3V3, TRIG → GPIO 26, ECHO → GPIO 27",
                  "USB-C points to the hole in the rear of the shell."],
}

if __name__ == "__main__":
    esp_wiring.draw(CFG, os.path.join(ROOT, "Images", "spider_wiring_diagram.svg"),
                   os.path.join(ROOT, "Images", "spider_wiring_diagram.png"))
