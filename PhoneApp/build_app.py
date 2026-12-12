#!/usr/bin/env python3
"""Builds the phone apps of NAFSAN Spider robot V1 (ESP32 edition) - run:  python build_app.py

  NafsanSpider_Android.aia       MIT App Inventor project (Android, Bluetooth)
  NafsanSpider_WiFi_iPhone.html  the Wi-Fi controller page (iPhone / iPad / any browser); the robot serves this
                          page itself at http://192.168.4.1 - built into the firmware as
                          Firmware/NafsanSpider_ESP32/app_page.h
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "Common"))
import esp_app  # noqa: E402

H = lambda t, c, cls="": {"text": t, "hold": c, "cls": cls}          # drive while held  # noqa: E731
T = lambda t, c, cls="purple", st=None: {"text": t, "tap": c, "cls": cls, "status": st}  # noqa: E731

CFG = {
    "title": "NAFSAN SPIDER V1", "sub": "4-legged walking robot · ESP32 edition", "accent": "#ff6d00",
    "tele": "Eyes -- cm",
    "items": [
        ("row", [H("↖", "G", "big"), H("▲", "F", "big acc"), H("↗", "I", "big")]),
        ("row", [H("⟲", "L", "big acc"), T("■", "S", "big red"), H("⟳", "R", "big acc")]),
        ("row", [H("↙", "H", "big"), H("▼", "B", "big acc"), H("↘", "J", "big")]),
        ("row", [H("◀ CRAB", "Y"), H("CRAB ▶", "T")]),
        ("slider", {"id": "spd", "label": "Speed", "min": 1, "max": 10, "value": 7, "cmd": "#", "digit": True,
                    "sendOnConnect": True}),
        ("sec", "Actions"),
        ("row", [T("STAND", "P", st="Standing"), T("SIT", "O", st="Resting"), T("WAVE", "W", st="Waving hello")]),
        ("row", [T("DANCE", "E", st="Dancing"), T("PUSH-UPS", "Z", st="Push-ups"),
                 {"text": "HORN", "hold": "V", "up": "v", "cls": "grey"}]),
        ("sec", "Modes"),
        ("row", [T("MANUAL", "M", "grey", "Manual"), T("AUTO AVOID", "A", "grey", "Auto obstacle avoid"),
                 {"text": "GAIT: TROT", "toggle": ("k", "K", "GAIT: CREEP", "GAIT: TROT"), "cls": "grey"}]),
        ("row", [T("BODY ▼", "u", "grey"), T("BODY ▲", "U", "grey"), T("CALIBRATE", "C", "grey",
                                                                      "Calibrate: all servos at 90°")]),
    ],
    "note": "Held arrows walk, release = stop.",
    "note_wifi": "Held arrows walk, release = stop.<br>Wi-Fi: NAFSAN-SPIDER-xxxx · password nafsan123 · http://192.168.4.1<br>Android app (Bluetooth): PhoneApp/NafsanSpider_Android.aia",
}

if __name__ == "__main__":
    esp_app.build_all(CFG, HERE, "NafsanSpider", "SPIDER",
                      os.path.join(HERE, "..", "Firmware", "NafsanSpider_ESP32"),
                      os.path.join(HERE, "..", "Images", "phone_app.png"))
