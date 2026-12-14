#!/usr/bin/env python3
"""Shared 3D model of the electronics used by every NAFSAN ESP32 robot: the "ESP32 deck".

    printed DECK PLATE (58 x 63 mm, the same 4 M3 holes as the micro:bit electronics carrier, so it
    goes on the very same pads / pillars in every robot) carrying
      - an ESP32 NodeMCU-32S (USB-C, 38 pins) lying PINS UP in a cradle: Dupont wires plug straight
        onto its pins from above; USB-C at the -y end of the deck
      - a PCA9685 16-channel servo board (62.5 x 25.4 mm) on 4 posts: S1..S8 servos, M1..M4 motor
        signals (to small DRV8833 motor driver boards where a robot has DC motors)

Board frame (the same as the micro:bit version, mb_hw.py):
    x : across the deck (-29 .. +29)       ESP32 on the -x half, PCA9685 on the +x half
    y : along the deck  (-31.5 .. +31.5)   ESP32 USB-C at the -y end
    z : 0 = underside of the deck plate
Every function takes a placement (cx, cy, z, rot): the deck centre in robot coordinates, the height of
the deck underside and a rotation about z in degrees.

The deck is held by 4 countersunk M3 screws. On the PCA9685 side they sit inside the two hollow outer
posts, so they go in BEFORE the PCA9685 is fitted. The ESP32 rests on two ledges (a strip of double-sided foam tape on
each holds it); the deck screw under its USB end is also fitted first.
Boards vary by a millimetre between makers: every pocket has 0.4 mm of play.
"""
import math

import numpy as np
from manifold3d import Manifold

BOARD_W, BOARD_D = 58.0, 63.0                      # deck plate outline (x, y) = micro:bit carrier outline
PCB_T = 3.0                                        # deck plate thickness (the old name is kept: other code uses it)
DECK_T = PCB_T
HOLES = [(sx * 25.2, sy * 27.9) for sx in (-1, 1) for sy in (-1, 1)]   # M3 holes (= micro:bit carrier)

# ---- ESP32 NodeMCU-32S, USB-C version (pins up) ----
ESP_W, ESP_L, ESP_PCB = 25.6, 51.5, 1.6            # PCB (x, y), thickness
ESP_CX = -13.3                                     # centre line of the board
ESP_Y0 = -BOARD_D / 2 + 0.3                        # USB end of the board
ESP_Y1 = ESP_Y0 + ESP_L
POCKET_X0, POCKET_X1 = ESP_CX - 14.1, ESP_CX + 14.1   # 28.2 mm wide: fits the 25.4 .. 28 mm boards
CRADLE_WALL = 1.6
LEDGE_H = 4.0                                      # PCB underside above the deck top (room for the module + tape)
Z_ESP = DECK_T + LEDGE_H                           # ESP32 PCB underside (from the deck underside)
PIN_ROW_DX = 11.43                                 # pin rows +-11.43 mm from the centre line (22.86 mm apart)
PIN_PITCH = 2.54
HDR_H, PIN_H = 2.5, 8.5                            # header plastic / pin length above the PCB
DUPONT = 14.0                                      # Dupont housing on a pin

# ---- PCA9685 (Adafruit layout, clones are the same) ----
PCA_W, PCA_L = 25.4, 62.5
PCA_CX = 15.9
PCA_HOLES = [(PCA_CX + sx * 9.5, sy * 28.0) for sx in (-1, 1) for sy in (-1, 1)]
POST_H = 5.0
Z_PCA = DECK_T + POST_H                            # PCA9685 PCB underside
SERVO_HDR_X = PCA_CX + 8.4                         # the 3 x 16 servo header columns sit near the +x edge

SERVO_TOP = POST_H + 1.6 + HDR_H + DUPONT          # servo plugs: top above the deck top (about 23 mm)
TERM_TOP = 12.0
TOP = DECK_T + max(LEDGE_H + ESP_PCB + HDR_H + DUPONT, POST_H + 1.6 + HDR_H + DUPONT) + 4.0   # with wire bends
MB_TOP = TOP                                       # "top of the electronics" (old name, used by fit tests)
MB_Z0 = Z_ESP                                      # (old names kept for code shared with the micro:bit set)
MB_W = BOARD_W
SOCKET_Y = 0.0                                     # (old names: the micro:bit plane / its front and back -
MB_PCB, MB_FRONT, MB_BACK = ESP_PCB, 0.0, 0.0      #  labels now point at the deck centre)


def _box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def _cyl_z(x, y, z0, z1, r, seg=24):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate((x, y, z0))


def _union(parts):
    parts = [p for p in parts if p is not None and not p.is_empty()]
    if not parts:
        return Manifold()
    out = parts[0]
    for p in parts[1:]:
        out = out + p
    return out


def _place(m, cx, cy, z, rot):
    return m.rotate((0, 0, rot)).translate((cx, cy, z))


def _rbox(x0, x1, y0, y1, z0, z1, r=2.0):
    """Box with rounded vertical edges."""
    r = min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01)
    m = [_box(x0 + r, x1 - r, y0, y1, z0, z1), _box(x0, x1, y0 + r, y1 - r, z0, z1)]
    m += [_cyl_z(x, y, z0, z1, r, 24) for x in (x0 + r, x1 - r) for y in (y0 + r, y1 - r)]
    return _union(m)


# ======================================================================================= the printed deck
def deck():
    """The printed ESP32 deck, in the board frame (z = 0 on the print bed). Prints as it is, no supports."""
    hw, hd = BOARD_W / 2, BOARD_D / 2
    m = _rbox(-hw, hw, -hd, hd, 0, DECK_T, 3.0)
    # ESP32 cradle: side walls + the back wall; the USB end (-y) is open
    wall_z1 = Z_ESP + 1.2
    cy1 = ESP_Y1 + 0.4
    walls = [_box(POCKET_X0 - CRADLE_WALL, POCKET_X0, -hd + 6.5, cy1 + CRADLE_WALL, 0, wall_z1),
             _box(POCKET_X1, POCKET_X1 + CRADLE_WALL, -hd, cy1 + CRADLE_WALL, 0, wall_z1),
             _box(POCKET_X0 - CRADLE_WALL, POCKET_X1 + CRADLE_WALL, cy1, cy1 + CRADLE_WALL, 0, wall_z1)]
    # ledges under the two long edges of the ESP32 (only in the middle: the deck screw under the USB end)
    ledges = [_box(POCKET_X0, POCKET_X0 + 2.2, -18.0, 18.0, 0, Z_ESP),
              _box(POCKET_X1 - 2.2, POCKET_X1, -18.0, 18.0, 0, Z_ESP)]
    # PCA9685 posts: inner 2 solid (M2.5 self-tapping), outer 2 are tubes around the deck's countersunk
    # M3 screws (screw the deck down first, then the PCA9685 goes on)
    posts = []
    for (x, y) in PCA_HOLES:
        posts.append(_cyl_z(x, y, 0, DECK_T + POST_H, 3.0 if x < PCA_CX else 3.4, 40))
    m = _union([m] + walls + ledges + posts)
    cut = []
    for x, y in HOLES:                                                       # 4 x M3 countersunk, flush
        cut.append(_cyl_z(x, y, -1, DECK_T + POST_H + 1, 1.7, 24))
        cut.append(Manifold.cylinder(1.6, 1.7, 3.3, 32).translate((x, y, DECK_T - 1.6)))
        cut.append(_cyl_z(x, y, DECK_T - 0.01, DECK_T + POST_H + 1, 2.45 if x > 0 else 3.3, 32))   # driver room
    for (x, y) in PCA_HOLES:
        if x < PCA_CX:
            cut.append(_cyl_z(x, y, 1.0, DECK_T + POST_H + 1, 1.0, 16))       # M2.5 pilot hole
    m = m - _union(cut)
    return m


# ======================================================================================= the boards
def local_parts():
    """Deck + ESP32 + PCA9685 in the board frame: dict group -> Manifold (colour groups for the pictures)."""
    d = deck()
    # ESP32 (pins up: the components face down into the cradle)
    x0, x1 = ESP_CX - ESP_W / 2, ESP_CX + ESP_W / 2
    zb = Z_ESP
    pcb = _box(x0, x1, ESP_Y0, ESP_Y1, zb, zb + ESP_PCB)
    for sx in (-1, 1):                                                          # pin holes look
        for i in range(19):
            y = ESP_Y0 + 3.5 + 1.27 + i * PIN_PITCH + 0.6
            pcb = pcb - _cyl_z(ESP_CX + sx * PIN_ROW_DX, y, zb - 1, zb + 3, 0.5, 8)
    module = _box(ESP_CX - 9.0, ESP_CX + 9.0, ESP_Y1 - 25.5, ESP_Y1 - 0.5, zb - 3.1, zb)       # ESP32-WROOM shield
    chips = [_box(ESP_CX - 3.5, ESP_CX + 3.5, ESP_Y0 + 12, ESP_Y0 + 17, zb - 1.0, zb),
             _box(ESP_CX + 5.0, ESP_CX + 8.0, ESP_Y0 + 8, ESP_Y0 + 14.5, zb - 1.6, zb)]
    usb = _rbox(ESP_CX - 4.5, ESP_CX + 4.5, ESP_Y0 - 1.0, ESP_Y0 + 7.3, zb - 3.3, zb, 1.4)
    hdr, pins = [], []
    for sx in (-1, 1):
        x = ESP_CX + sx * PIN_ROW_DX
        y_a = ESP_Y0 + 3.5
        hdr.append(_box(x - 1.27, x + 1.27, y_a, y_a + 19 * PIN_PITCH, zb + ESP_PCB, zb + ESP_PCB + HDR_H))
        for i in range(19):
            y = y_a + 1.27 + i * PIN_PITCH
            pins.append(_box(x - 0.32, x + 0.32, y - 0.32, y + 0.32, zb - 2.5, zb + ESP_PCB + PIN_H))
    # PCA9685
    pz = Z_PCA
    pca = _box(PCA_CX - PCA_W / 2, PCA_CX + PCA_W / 2, -PCA_L / 2, PCA_L / 2, pz, pz + 1.6)
    for x, y in PCA_HOLES:
        pca = pca - _cyl_z(x, y, pz - 1, pz + 3, 1.3, 16)
    pchips = [_box(PCA_CX - 4, PCA_CX + 4, -4, 4, pz + 1.6, pz + 2.8)]
    shdr, spins = [], []
    for g in range(4):                                       # 4 blocks of 3 x 4 pins (16 channels)
        y0 = -24.0 + g * 12.4
        shdr.append(_box(SERVO_HDR_X - 3.8, SERVO_HDR_X + 3.8, y0, y0 + 10.2, pz + 1.6, pz + 1.6 + HDR_H))
        for c in range(4):
            for k in range(3):
                x = SERVO_HDR_X - 2.54 + k * 2.54
                y = y0 + 1.27 + c * 2.54
                spins.append(_box(x - 0.32, x + 0.32, y - 0.32, y + 0.32, pz + 1.6, pz + 1.6 + PIN_H))
    for sy in (-1, 1):                                       # 6-pin control headers at both ends
        y = sy * 29.0
        shdr.append(_box(PCA_CX - 7.6, PCA_CX + 7.6, y - 1.27, y + 1.27, pz + 1.6, pz + 1.6 + HDR_H))
        for k in range(6):
            x = PCA_CX - 6.35 + k * 2.54
            spins.append(_box(x - 0.32, x + 0.32, y - 0.32, y + 0.32, pz + 1.6, pz + 1.6 + PIN_H))
    term = _box(PCA_CX - 12.2, PCA_CX - 4.6, -5.0, 5.0, pz + 1.6, pz + 1.6 + 9.0)     # V+ screw terminal
    return {"deck": d, "esp_pcb": pcb, "esp_module": module, "esp_chips": _union(chips + [usb]),
            "esp_hdr": _union(hdr + shdr), "pins_gold": _union(pins + spins), "pca_pcb": _union([pca] + pchips),
            "pca_term": term}


def colours():
    return {"deck": (245, 124, 0), "esp_pcb": (25, 25, 30), "esp_module": (200, 200, 205),
            "esp_chips": (60, 60, 64), "esp_hdr": (22, 22, 24), "pins_gold": (215, 170, 60),
            "pca_pcb": (30, 70, 160), "pca_term": (30, 110, 200)}


def parts(cx, cy, z, rot=0.0):
    """Deck + boards placed in robot coordinates: list of (group, Manifold)."""
    return [(g, _place(m, cx, cy, z, rot)) for g, m in local_parts().items()]


def envelope(cx, cy, z, rot=0.0, plugs=True):
    """Space the electronics need (with the Dupont / servo plugs) - for fit tests."""
    hw, hd = BOARD_W / 2, BOARD_D / 2
    top_esp = Z_ESP + ESP_PCB + (HDR_H + DUPONT if plugs else PIN_H)
    top_pca = Z_PCA + 1.6 + (HDR_H + DUPONT if plugs else PIN_H)
    m = [_box(-hw, hw, -hd, hd, 0, DECK_T + POST_H),
         _box(POCKET_X0 - CRADLE_WALL, POCKET_X1 + CRADLE_WALL, ESP_Y0 - 1.0, ESP_Y1 + 2.0, 0, top_esp),
         _box(PCA_CX - PCA_W / 2, PCA_CX + PCA_W / 2, -PCA_L / 2, PCA_L / 2, 0, top_pca)]
    return _place(_union(m), cx, cy, z, rot)


def to_robot(u, v, w, cx, cy, z, rot=0.0):
    """A point of the board frame in robot coordinates."""
    a = math.radians(rot)
    return np.array([cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a), z + w])


def window_cutter(*_a, **_k):
    """The micro:bit needed a window for its display; the ESP32 deck does not (kept so shared code runs)."""
    return Manifold()


def slot_cutter(*_a, **_k):
    """The micro:bit stood up through a slot in the roof; the ESP32 deck lies flat (the roof stays closed)."""
    return Manifold()


def usb_cutter(cx, cy, z, rot=0.0, depth=40.0):
    """The path of a USB-C plug into the ESP32 (it goes in along +y of the board, at the -y end).
    A robot can cut this out of a wall in front of the deck to program without opening it."""
    zc = Z_ESP - 1.6
    m = _rbox(ESP_CX - 7.0, ESP_CX + 7.0, ESP_Y0 - depth, ESP_Y0 + 0.5, zc - 5.0, zc + 5.0, 2.0)
    return _place(m, cx, cy, z, rot)


def pad_points(cx, cy, rot=0.0):
    """Robot xy of the 4 deck screw holes (pads / pillars go here)."""
    return [tuple(to_robot(hx, hy, 0, cx, cy, 0, rot)[:2]) for hx, hy in HOLES]


def esp_point(cx, cy, z, rot=0.0, w=None):
    """Middle of the ESP32 (for labels in the pictures)."""
    return to_robot(ESP_CX, (ESP_Y0 + ESP_Y1) / 2, Z_ESP + ESP_PCB + (HDR_H if w is None else w), cx, cy, z, rot)


def pca_point(cx, cy, z, rot=0.0):
    return to_robot(PCA_CX, 0, Z_PCA + 6, cx, cy, z, rot)


def usb_point(cx, cy, z, rot=0.0):
    return to_robot(ESP_CX, ESP_Y0, Z_ESP - 1.6, cx, cy, z, rot)


if __name__ == "__main__":
    for g, m in parts(0, 0, 0):
        b = m.bounding_box()
        print(f"{g:12s} vol {m.volume():8.0f}  bbox {np.round(b, 1)}")
    d = deck()
    print("deck: volume", round(d.volume()), "mm3, genus", d.genus(), " top of electronics:", TOP)
    e = envelope(0, 0, 0)
    print("envelope bbox", np.round(e.bounding_box(), 1))
