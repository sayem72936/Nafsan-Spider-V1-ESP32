#!/usr/bin/env python3
"""Wiring diagram generator shared by the NAFSAN ESP32 robots.

Draws, from above and to scale, the parts on the "ESP32 deck" and around it:
  * ESP32 NodeMCU-32S, lying PINS UP in its cradle (so we see its underside, pin names next to each pin),
  * PCA9685 16-channel servo board: servos S1..S8 on outputs 0..7, motor signals on outputs 8..15,
  * DRV8833 motor driver boards (one per two motor channels),
  * HC-SR04P, line sensors, passive buzzer, battery, switch and 5 V buck converter.
Same drawing style as the Arduino / micro:bit diagrams (wiring_parts.py, mb_wiring.py).

A robot's CAD/<robot>_wiring.py calls draw(cfg, svg_path, png_path).
cfg keys:
  title           "NAFSAN SPIDER V1"
  servos          [("S1", ("FRONT-LEFT", "hip")), ...]      S1..S8 = PCA9685 outputs 0..7
  extra_servo     ("NECK", "neck servo")                    optional 9th servo, signal on GPIO 13
  motors          [("M1", ["LEFT FRONT"]), ...]             TT motors per channel M1..M4
  drv             [["M1", "M3"], ["M2", "M4"]]              which motor channels share a DRV8833 (A, B)
  sonar           "HC-SR04P (eyes)" or None                 TRIG -> GPIO 26, ECHO -> GPIO 27
  line            [("32", "left"), ...]                     TCRT5000 modules (3.3 V), OUT -> GPIO
  buck, buck_amps
  map_title, map_lines, notes
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mb_wiring as mw  # noqa: E402   (also sets wiring_parts.DY = 0)
import wiring_parts as wp  # noqa: E402
from wiring_parts import (BG, C, Ln, Part, R, battery, buzzer, darker, e, rocker, sr04, svg, tcrt, text,  # noqa: E402
                          tt_motor, wire)
from mb_wiring import (BAT, ECHO, GND, LINE_COL, M_BLK, M_RED, SV_G, SV_S, SV_V, TRIG, V5, V33, buck, dot,  # noqa: E402
                       panel, plug, servo_cable, sg90)

W, H = 2200, 1660
SDA_C, SCL_C, BUZ_C = "#1e88e5", "#fdd835", "#7cb342"
JMP = ["#8e24aa", "#ab47bc", "#00897b", "#26a69a", "#5c6bc0", "#7986cb", "#f4511e", "#ff8a65"]   # PCA 8..15

# ---------------------------------------------------------------- NodeMCU-32S pin rows
# k = 0 at the USB-C end.  "IN" = the row nearer the PCA9685 on the deck, "OUT" = the other row.
LEFT_COL = ["5V", "CMD", "SD3", "SD2", "13", "GND", "12", "14", "27", "26", "25", "33", "32", "35", "34", "SVN",
            "SVP", "EN", "3V3"]
RIGHT_COL = ["CLK", "SD0", "SD1", "15", "2", "0", "4", "16", "17", "5", "18", "19", "GND", "21", "RX", "TX", "22",
             "23", "GND"]
ESP_L, ESP_W = 51.5, 25.6
ROW_V = {"top": ESP_W / 2 - 11.43, "bot": ESP_W / 2 + 11.43}


def pin_u(k):
    return 3.5 + 1.27 + k * 2.54


def esp32(P):
    """NodeMCU-32S seen from BELOW (it lies pins up on the deck). USB-C on the left.
    Top row = the board's right-hand column (21, 22, GND ...), bottom row = left-hand column (5V ... 3V3)."""
    P.open()
    R(0, 0, ESP_L, ESP_W, "url(#gEspPcb)", 1.2, "#0b0b0b", 0.3)
    R(-1.2, ESP_W / 2 - 4.5, 7.5, 9.0, "url(#gSilverV)", 1.5, "#757575", 0.25)        # USB-C
    R(-1.9, ESP_W / 2 - 2.0, 1.4, 4.0, "#212121", 0.6)
    R(40.5, 4.5, 10.0, 16.6, "none", 0.8, "#5f6b75", 0.25, ' stroke-dasharray="1,0.8"')  # antenna (other side)
    for row, names in (("top", RIGHT_COL), ("bot", LEFT_COL)):
        v = ROW_V[row]
        R(pin_u(0) - 1.27, v - 1.27, 19 * 2.54, 2.54, "#1b1b1b", 0.3)
        for k, n in enumerate(names):
            fill = {"GND": "#9e9e9e", "5V": "#e53935", "3V3": "#e91e63"}.get(n, "#ffca28")
            R(pin_u(k) - 0.42, v - 0.42, 0.84, 0.84, fill, 0.1)
    P.close()
    for row, names, dv in (("top", RIGHT_COL, 2.0), ("bot", LEFT_COL, -2.0)):
        for k, n in enumerate(names):
            col = {"GND": "#cfd8dc", "5V": "#ff8a80", "3V3": "#f48fb1"}.get(n, "#ffffff")
            P.silk(pin_u(k), ROW_V[row] + dv, n, 1.25, col, "end" if dv > 0 else "start", rot=-90)
    P.silk(25.0, ESP_W / 2 - 1.0, "ESP32 NodeMCU-32S", 2.0, "#ffffff")
    P.silk(25.0, ESP_W / 2 + 1.6, "seen from below: pins up, as it lies on the deck", 1.2, "#ffca28", weight="normal")
    P.silk(45.5, ESP_W / 2 + 0.4, "(antenna)", 1.1, "#90a4ae", weight="normal")
    P.silk(3.0, ESP_W / 2 - 5.6, "USB-C", 1.2, "#cfd8dc")

    def p(name, row=None):
        if row is None:
            row = "top" if name in RIGHT_COL and name not in LEFT_COL else "bot"
        names = RIGHT_COL if row == "top" else LEFT_COL
        if name == "GND":
            k = {"top": 18, "bot": 5}[row]
        else:
            k = names.index(name)
        return P.pt(pin_u(k), ROW_V[row])
    P.p = p


# ---------------------------------------------------------------- PCA9685 (Adafruit-style, 62.5 x 25.4 mm)
PCA_L, PCA_W = 62.5, 25.4
CTRL = ["GND", "OE", "SCL", "SDA", "VCC", "V+"]
HDR_ROW = {"G": 1.6, "V": 4.14, "S": 6.68}          # from the top edge: GND (brown) / V+ (red) / PWM (orange)
TERM = {"V+": 27.5, "GND": 33.5}


def ch_u(i):
    return 9.2 + i * 2.54 + (i // 4) * 2.4


def pca(P):
    P.open()
    R(0, 0, PCA_L, PCA_W, "url(#gPcbBlue)", 1.5, "#0d3c78", 0.3)
    for u, v in ((3.0, 22.4), (59.5, 22.4), (3.0, 3.0), (59.5, 3.0)):
        C(u, v, 1.6, BG, "#c9a227", 0.4)
    for i in range(16):
        u = ch_u(i)
        for r, (key, v) in enumerate(HDR_ROW.items()):
            R(u - 1.27, v - 1.27, 2.54, 2.54, "#1b1b1b", 0.2)
            R(u - 0.42, v - 0.42, 0.84, 0.84, "#ffca28", 0.1)
    for u in (1.6, PCA_L - 1.6):
        for j, n in enumerate(CTRL):
            v = 8.0 + j * 2.54
            R(u - 1.27, v - 1.27, 2.54, 2.54, "#1b1b1b", 0.2)
            R(u - 0.42, v - 0.42, 0.84, 0.84, "#ffca28", 0.1)
    R(24.0, 18.5, 13.0, 7.6, "url(#gTermBlue)", 0.6, "#0d47a1", 0.25)                 # V+ terminal
    for u in TERM.values():
        C(u, 21.6, 1.7, "url(#gSilverR)", "#616161", 0.15)
    R(27.0, 10.0, 8.0, 5.0, "#1d1d1d", 0.4)                                            # PCA9685 chip
    P.close()
    for j, n in enumerate(CTRL):
        P.silk(4.0, 8.0 + j * 2.54, n, 1.3, "#ffffff", "start")
        P.silk(PCA_L - 4.0, 8.0 + j * 2.54, n, 1.3, "#ffffff", "end")
    for i in range(16):
        P.silk(ch_u(i), 9.6, str(i), 1.3, "#ffca28" if i < 8 else "#ce93d8")
    P.silk(ch_u(0) - 1.9, 1.6, "GND", 0.95, "#cfd8dc", "end")
    P.silk(ch_u(0) - 1.9, 4.14, "V+", 0.95, "#ff8a80", "end")
    P.silk(ch_u(0) - 1.9, 6.68, "PWM", 0.95, "#ffcc80", "end")
    P.silk(TERM["V+"], 17.6, "V+", 1.4, "#ff8a80")
    P.silk(TERM["GND"], 17.6, "−", 1.6, "#ffffff")
    P.silk(31.0, 15.4, "PCA9685", 1.5, "#ffffff")
    P.silk(15.0, 12.2, "servos S1..S8 = 0..7", 1.3, "#ffca28", weight="normal")
    P.silk(46.5, 12.2, "motor signals = 8..15", 1.3, "#ce93d8", weight="normal")

    def p(name):
        if name.startswith("T"):                       # "TV+" / "TGND": screw terminal
            return P.pt(TERM[name[1:]], 21.6)
        if name[0] in "LR" and name[1:] in CTRL:        # "LSDA" / "RV+": control headers
            return P.pt(1.6 if name[0] == "L" else PCA_L - 1.6, 8.0 + CTRL.index(name[1:]) * 2.54)
        ch, row = name.split(".")                      # "3.S"
        return P.pt(ch_u(int(ch)), HDR_ROW[row])
    P.p = p


# ---------------------------------------------------------------- DRV8833 module (red, 2 x 6 pins)
DRV_L = ["IN1", "IN2", "IN3", "IN4", "EEP", "ULT"]
DRV_R = ["OUT1", "OUT2", "OUT3", "OUT4", "GND", "VCC"]


def drv8833(P, name):
    P.open()
    R(0, 0, 19.0, 17.0, "url(#gDrv)", 0.8, "#7f0000", 0.3)
    for u, names in ((1.6, DRV_L), (17.4, DRV_R)):
        for j in range(6):
            v = 2.15 + j * 2.54
            R(u - 1.27, v - 1.27, 2.54, 2.54, "#1b1b1b", 0.2)
            R(u - 0.42, v - 0.42, 0.84, 0.84, "#ffca28", 0.1)
    R(7.0, 5.5, 5.0, 6.0, "#1d1d1d", 0.4)
    P.close()
    for j, n in enumerate(DRV_L):
        P.silk(3.3, 2.15 + j * 2.54, n, 1.15, "#ffffff", "start")
    for j, n in enumerate(DRV_R):
        P.silk(15.7, 2.15 + j * 2.54, n, 1.15, "#ffffff", "end")
    P.silk(9.5, 14.6, "DRV8833", 1.3, "#ffffff")
    P.silk(9.5, 16.2, name, 1.05, "#ffcdd2", weight="normal")
    P.p = lambda n: P.pt(1.6, 2.15 + DRV_L.index(n) * 2.54) if n in DRV_L else \
        P.pt(17.4, 2.15 + DRV_R.index(n) * 2.54)


def joint(x, y):
    wp.joint(x, y)


# ---------------------------------------------------------------- the page
def draw(cfg, svg_path, png_path):
    svg.clear()
    e(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    e(wp.DEFS)
    e("""<defs>
<linearGradient id="gEspPcb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f3640"/><stop offset="1" stop-color="#14181d"/></linearGradient>
<linearGradient id="gDrv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e53935"/><stop offset="1" stop-color="#8e0000"/></linearGradient>
<linearGradient id="gTermBlue" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#42a5f5"/><stop offset="1" stop-color="#1565c0"/></linearGradient>
<linearGradient id="gServo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1976d2"/><stop offset=".5" stop-color="#42a5f5"/><stop offset="1" stop-color="#1565c0"/></linearGradient>
<linearGradient id="gBuck" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#43a047"/><stop offset="1" stop-color="#1b5e20"/></linearGradient>
</defs>""")
    e(f'<rect width="{W}" height="{H}" fill="{BG}"/>')
    text(40, 38, f"{cfg['title']} (ESP32) — Wiring Diagram", 30, "start", "bold", "#e65100")
    text(40, 70, "Parts drawn from above, pins in their real places. Black plugs = Dupont / servo plug on header pins "
         "· grey dots = wires soldered together · wires that only cross are not connected", 15, "start", "normal",
         "#546e7a")

    K = 9.0
    PX, PY = 560, 540
    Pc = Part(PX, PY, K)
    pca(Pc)
    EX, EY = 600, 900
    Pe = Part(EX, EY, K)
    esp32(Pe)
    servos = cfg.get("servos", [])
    motors = dict(cfg.get("motors", []))

    # ------------------------------------------------------------------ servos on PCA 0..7
    n = len(servos)
    if n:
        lanes = {s: Pc.p(f"{int(s[1:]) - 1}.G")[0] for s, _ in servos}
        xs0, xs1 = 130, (820 if motors else 1350)
        order = sorted(servos, key=lambda t: lanes[t[0]])
        step = (xs1 - xs0) / max(1, n - 1)
        sx = {s: (xs0 + i * step if n > 1 else 700) for i, (s, _) in enumerate(order)}
        ytop = 215
        left = [s for s, _ in order if sx[s] <= lanes[s]]
        right = [s for s, _ in order if sx[s] > lanes[s]]
        lev = {}
        y_hi, y_lo = 360, PY - 40
        m = max(len(left), len(right))
        for grp, rev in ((left, True), (right, False)):
            for i, s in enumerate(sorted(grp, key=lambda s: lanes[s], reverse=rev)):
                lev[s] = y_hi + i * (y_lo - y_hi) / max(1, m - 0.5)
        for s, lab in servos:
            S = Part(sx[s], ytop, 4.6)
            sg90(S)
            text(sx[s], ytop - 118, lab[0], 15 if n <= 6 else 12.5, "middle", "bold", "#263238")
            if len(lab) > 1 and lab[1]:
                text(sx[s], ytop - 100, lab[1], 13, "middle", "normal", "#546e7a")
            e(f'<circle cx="{sx[s] + 30:.1f}" cy="{ytop - 40:.1f}" r="13" fill="#263238"/>')
            text(sx[s] + 30, ytop - 39.5, s, 12, "middle", "bold", "#fff")
            cx, cy = S.cable
            ch = int(s[1:]) - 1
            gx, gy = Pc.p(f"{ch}.G")
            _, sy = Pc.p(f"{ch}.S")
            ln = lanes[s]
            path = [(cx, cy), (cx, lev[s]), (ln, lev[s]), (ln, gy - 2.2 * K)]
            servo_cable(path, offs=(5.2, 0.0, -5.2) if sx[s] <= ln else (-5.2, 0.0, 5.2))
            plug(gx - 1.3 * K, gy - 2.6 * K, 2.6 * K, (sy - gy) + 3.9 * K)
            for row, c in (("G", SV_G), ("V", SV_V), ("S", SV_S)):
                dot(*Pc.p(f"{ch}.{row}"), c)

    # ------------------------------------------------------------------ DRV8833 + motors (top right)
    if motors:
        drvs = cfg.get("drv") or [list(motors)[i:i + 2] for i in range(0, len(motors), 2)]
        KD, KM = 6.0, 2.3
        DX, MX = 1185, 1410
        nmot = sum(len(motors[c]) for c in motors)
        MSTEP = 66 if nmot > 4 else 84
        y_d, ym = 118, 140
        pw_pts = []
        for d, chans in enumerate(drvs):
            nm = "A" if d == 0 else "B"
            Pd = Part(DX, y_d, KD)
            drv8833(Pd, f"motor driver {nm}" if len(drvs) > 1 else "tail motor driver")
            text(DX + 9.5 * KD, y_d - 12, f"DRV8833 {nm}" if len(drvs) > 1 else "DRV8833", 15, "middle", "bold",
                 "#263238")
            for slot, mch in enumerate(chans):
                mi = int(mch[1:])
                pca_ch = 8 + 2 * (mi - 1)
                for j in range(2):
                    a = Pc.p(f"{pca_ch + j}.S")
                    b = Pd.p(f"IN{2 * slot + j + 1}")
                    col = JMP[pca_ch + j - 8]
                    wire([a, (a[0], b[1]), b], col, "dup", "dup", w=3.8, r=8)
                    dot(*a, col)
                    text(a[0] + 4, PY - 34 - (pca_ch + j - 8) % 2 * 14, str(pca_ch + j), 11, "start", "bold", col)
                # motor red on OUT1 / OUT3, black on OUT2 / OUT4; motors drawn mirrored: their tabs face the DRV
                o_p, o_n = Pd.p(f"OUT{2 * slot + 1}"), Pd.p(f"OUT{2 * slot + 2}")
                labels = motors.get(mch, [mch])
                Lb = DX + 19 * KD + 18 + (len(chans) - 1 - slot) * 30          # black lane, red lane = Lb + 14
                Lr = Lb + 14
                prev = None
                for j, lab in enumerate(labels):
                    Pm = Part(MX + 64.6 * KM, ym, KM, flip=True)
                    tt_motor(Pm)
                    text(MX + 64.6 * KM + 12, ym + 20, lab, 14, "start", "bold", "#263238")
                    text(MX + 64.6 * KM + 12, ym + 38, f"{mch}{' (parallel)' if len(labels) > 1 else ''}", 12.5,
                         "start", "normal", "#546e7a")
                    pa, pb = Pm.pin["+"], Pm.pin["-"]
                    if prev is None:
                        wire([o_p, (Lr, o_p[1]), (Lr, pa[1]), pa], M_RED, "dup", None, w=3.8)
                        wire([o_n, (Lb, o_n[1]), (Lb, pb[1]), pb], M_BLK, "dup", None, w=3.8)
                    else:
                        wire([(Lr, prev[0]), (Lr, pa[1]), pa], M_RED, None, None, w=3.8)
                        wire([(Lb, prev[1]), (Lb, pb[1]), pb], M_BLK, None, None, w=3.8)
                        joint(Lr, prev[0])
                        joint(Lb, prev[1])
                    prev = (pa[1], pb[1])
                    ym += MSTEP
            pw_pts.append((Pd.p("VCC"), Pd.p("GND")))
            y_d = max(y_d + 17 * KD + 60, ym - MSTEP - 10)
            ym = max(ym, y_d + 22)
        # DRV power: VCC / GND from the PCA9685 right header V+ / GND
        rv, rg = Pc.p("RV+"), Pc.p("RGND")
        xg, xv = 1166, 1180
        for i, (v, g) in enumerate(pw_pts):
            yv, yg = v[1] + 14, g[1] + 28
            if i == 0:
                wire([v, (v[0] + 10, v[1]), (v[0] + 10, yv), (xv, yv), (xv, rv[1]), rv], V5, "dup", "dup", w=3.8)
                wire([g, (g[0] + 22, g[1]), (g[0] + 22, yg), (xg, yg), (xg, rg[1]), rg], GND, "dup", "dup", w=3.8)
                dot(*rv, V5)
                dot(*rg, GND)
            else:
                wire([v, (v[0] + 10, v[1]), (v[0] + 10, yv), (xv, yv)], V5, "dup", None, w=3.8)
                wire([g, (g[0] + 22, g[1]), (g[0] + 22, yg), (xg, yg)], GND, "dup", None, w=3.8)
                joint(xv, yv)
                joint(xg, yg)

    # ------------------------------------------------------------------ ESP32 <-> PCA9685 (right header)
    # top row pins 21 (SDA), 22 (SCL), GND and the 3V3 pin of the bottom row -> PCA9685 SDA / SCL / GND / VCC
    rsda, rscl, rgnd, rvcc = Pc.p("RSDA"), Pc.p("RSCL"), Pc.p("RGND"), Pc.p("RVCC")
    xr0 = PX + PCA_L * K
    links = [("GND", rgnd, GND, 1164, 812), ("22", rscl, SCL_C, 1152, 828), ("21", rsda, SDA_C, 1140, 844)]
    if motors:
        links[0] = ("GND", Pc.p("LGND"), GND, None, None)
    for name, dst, col, lane, lv in links:
        a = Pe.p(name, "top")
        if lane is None:
            continue
        wire([a, (a[0], lv), (lane, lv), (lane, dst[1]), dst], col, "dup", "dup", w=4.0)
        dot(*dst, col)
    if motors:
        # PCA right GND feeds the DRVs: the ESP32 GND goes to the LEFT header GND instead
        a = Pe.p("GND", "top")
        dst = Pc.p("LGND")
        wire([a, (a[0], 812), (PX - 70, 812), (PX - 70, dst[1]), dst], GND, "dup", "dup", w=4.0)
        dot(*dst, GND)
    a = Pe.p("3V3", "bot")
    wire([a, (a[0], EY + ESP_W * K + 40), (1128, EY + ESP_W * K + 40), (1128, rvcc[1]), rvcc], V33, "dup", "dup",
         w=4.0)
    dot(*rvcc, V33)
    wp.tag(1128, 1110, "3V3", V33)

    # ------------------------------------------------------------------ 5 V to the ESP32 from the PCA left header V+
    lv5 = Pc.p("LV+")
    a = Pe.p("5V", "bot")
    y5 = EY + ESP_W * K + 26
    wire([lv5, (PX - 20, lv5[1]), (PX - 20, y5), (a[0], y5), a], V5, "dup", "dup", w=4.0)
    dot(*lv5, V5)
    wp.tag(PX - 20, 860, "5 V", V5)

    # ------------------------------------------------------------------ sensors (left column)
    lvcc, lgnd = Pc.p("LVCC"), Pc.p("LGND")
    y_next = 560
    bot_lv = EY + ESP_W * K + 60                         # levels under the ESP32 for its bottom-row signals
    if cfg.get("sonar"):
        Ps = Part(60, y_next, 5.0)
        sr04(Ps)
        text(60 + 22.5 * 5, y_next - 44, cfg["sonar"], 16, "middle", "bold", "#263238")
        text(60 + 22.5 * 5, y_next - 26, "3.3 V version: HC-SR04P or RCWL-1601", 12.5, "middle", "normal", "#546e7a")
        vcc, trg, ech, gnd = (Ps.pin[k] for k in ("VCC", "TRIG", "ECHO", "GND"))
        wire([vcc, (vcc[0], y_next + 150), (PX - 50, y_next + 150), (PX - 50, lvcc[1]), lvcc], V33, "dup", "dup",
             w=4.0)
        dot(*lvcc, V33)
        if motors:
            g_dst = Pe.p("GND", "bot")
            wire([gnd, (gnd[0], y_next + 135), (PX - 100, y_next + 135), (PX - 100, bot_lv + 64),
                  (g_dst[0], bot_lv + 64), g_dst], GND, "dup", "dup", w=4.0)
            dot(*g_dst, GND)
        else:
            wire([gnd, (gnd[0], y_next + 135), (PX - 35, y_next + 135), (PX - 35, lgnd[1]), lgnd], GND, "dup",
                 "dup", w=4.0)
            dot(*lgnd, GND)
        for i, (sig, pin, col) in enumerate(((trg, "26", TRIG), (ech, "27", ECHO))):
            b = Pe.p(pin, "bot")
            yy = bot_lv + 16 + i * 16
            yh = y_next + 165 + i * 15
            wire([sig, (sig[0], yh), (420 + i * 14, yh), (420 + i * 14, yy), (b[0], yy), b], col, "dup", "dup",
                 w=4.0)
            dot(*b, col)
        y_next += 230

    lines = cfg.get("line", [])
    for i, (pin, lab) in enumerate(lines):
        Pt = Part(60, y_next + i * 78, 4.2)
        tcrt(Pt)
        text(60 + 16 * 4.2, y_next + i * 78 - 10, f"TCRT5000 {lab}", 13.5, "middle", "bold", "#263238")
        col = LINE_COL[i % len(LINE_COL)]
        b = Pe.p(pin, "bot")
        a = Pt.pin["OUT"]
        lx = 392 + (len(lines) - 1 - i) * 14
        yy = bot_lv + 92 + i * 14
        wire([a, (lx, a[1]), (lx, yy), (b[0], yy), b], col, "dup", "dup", w=3.8)
        dot(*b, col)
        a2, a3 = Pt.pin["VCC"], Pt.pin["GND"]
        wire([a2, (a2[0] + 18, a2[1])], V33, "dup", None, w=3.4)
        wire([a3, (a3[0] + 18, a3[1])], GND, "dup", None, w=3.4)
    if lines:
        yl = y_next + len(lines) * 78 - 6
        text(60, yl, "Line sensors VCC / GND (pink / black stubs):", 11.5, "start", "normal", "#546e7a")
        text(60, yl + 15, "solder to the HC-SR04P VCC / GND wires", 11.5, "start", "normal",
             "#546e7a")

    # ------------------------------------------------------------------ extra servo on GPIO 13
    if cfg.get("extra_servo"):
        lab, sub = cfg["extra_servo"]
        S = Part(300, 800, 4.6)
        sg90(S)
        text(240, 790, lab, 15, "end", "bold", "#263238")
        text(240, 808, sub, 12.5, "end", "normal", "#546e7a")
        for k, ln in enumerate(("orange → GPIO 13", "red → the 5 V wire", "brown → the GND wire")):
            text(240, 838 + k * 17, ln, 11.5, "end", "normal", "#546e7a")
        cx, cy = S.cable
        b = Pe.p("13", "bot")
        ys = bot_lv + 100
        wire([(cx + 5, cy), (cx + 5, ys), (b[0], ys), b], SV_S, None, "dup", w=4.0)
        dot(*b, SV_S)
        jv = (PX - 20, 990)
        wire([(cx, cy), (cx, 990), jv], SV_V, None, None, w=4.0)
        joint(*jv)
        jg = (PX - 100, 1012) if motors else (PX - 35, 1012)
        wire([(cx - 5, cy), (cx - 5, 1012), jg], SV_G, None, None, w=4.0)
        joint(*jg)

    # ------------------------------------------------------------------ buzzer on GPIO 25
    bp, bn = buzzer(1240, 1080)
    text(1240, 1030, "passive buzzer", 14, "middle", "bold", "#263238")
    b25 = Pe.p("25", "bot")
    wire([bp, (bp[0] + 20, bp[1]), (bp[0] + 20, bot_lv + 40), (b25[0], bot_lv + 40), b25], BUZ_C, None, "dup",
         w=3.8)
    dot(*b25, BUZ_C)
    gb = Pe.p("GND", "top")
    if not cfg.get("sonar") or not motors:
        gb2 = Pe.p("GND", "bot")
        wire([bn, (bn[0] + 36, bn[1]), (bn[0] + 36, bot_lv + 78), (gb2[0] + 0, bot_lv + 78), gb2], GND, None,
             "dup", w=3.8)
        dot(*gb2, GND)
    else:
        gx = Pe.p("GND", "bot")[0]
        wire([bn, (bn[0] + 36, bn[1]), (bn[0] + 36, bot_lv + 64), (gx, bot_lv + 64)], GND, None, None, w=3.8)
        joint(gx, bot_lv + 64)

    # ------------------------------------------------------------------ power
    Pb = Part(60, 1405, 3.0)
    battery(Pb)
    text(60 + 38.5 * 3, 1405 + 41 * 3 + 24, "Battery holder 2 × 18650 (7.4 V)", 16, "middle", "bold", "#263238")
    bpp = (60 + 77 * 3, 1405 + 10.6 * 3)
    bnn = (60 + 77 * 3, 1405 + 29.6 * 3)
    top_tab, bot_tab = rocker(440, 1385)
    text(405, 1385, "power", 14, "end", "bold", "#263238")
    text(405, 1403, "switch", 14, "end", "bold", "#263238")
    Pk = Part(640, 1480, 5.0)
    buck(Pk, cfg.get("buck_amps", "3 A"))
    text(640 + 21.5 * 5, 1480 - 18, cfg.get("buck", "5 V buck converter (3 A or more)"), 15, "middle", "bold",
         "#263238")
    wire([bpp, (bpp[0] + 40, bpp[1]), (bpp[0] + 40, bot_tab[1] + 40), (bot_tab[0], bot_tab[1] + 40), bot_tab], BAT,
         None, None)
    wire([top_tab, (top_tab[0], top_tab[1] - 22), (580, top_tab[1] - 22), (580, Pk.pin["IN+"][1]),
          Pk.pin["IN+"]], BAT, None, None)
    wp.tag(510, top_tab[1] - 22, "7.4 V switched", BAT)
    wire([bnn, (bnn[0] + 60, bnn[1]), (bnn[0] + 60, 1630), (600, 1630), (600, Pk.pin["IN-"][1]), Pk.pin["IN-"]],
         GND, None, None)
    op, on = Pk.pin["OUT+"], Pk.pin["OUT-"]
    tv, tg = Pc.p("TV+"), Pc.p("TGND")
    xr = 1300
    wire([op, (xr, op[1]), (xr, 790), (tv[0], 790), tv], V5, None, "bare")
    wire([on, (xr + 18, on[1]), (xr + 18, 774), (tg[0], 774), tg], GND, None, "bare")
    wp.tag(xr + 9, 1380, "5 V", V5)

    # ------------------------------------------------------------------ panels (right column)
    px, pw = 1690, 490
    y = 100
    ylist = cfg.get("map_lines", [])
    if ylist:
        h = 50 + 23 * len(ylist)
        panel(px, y, pw, h, cfg.get("map_title", "WHICH PIN IS WHICH"))
        for i, ln in enumerate(ylist):
            text(px + 20, y + 60 + i * 23, ln, 13.5, "start", "normal", "#37474f")
        y += h + 18
    rows = [(BAT, "7.4 V battery + (after the switch)"), (GND, "GND / battery − / motor −"),
            (V5, "5 V from the buck converter"), (V33, "3.3 V from the ESP32 (logic, sensors)"),
            (SDA_C, "I²C SDA: GPIO 21 → PCA9685 SDA"), (SCL_C, "I²C SCL: GPIO 22 → PCA9685 SCL")]
    if servos or cfg.get("extra_servo"):
        rows += [(SV_G, "servo brown → GND"), (SV_V, "servo red → V+"), (SV_S, "servo orange → PWM")]
    if cfg.get("sonar"):
        rows += [(TRIG, "HC-SR04P TRIG ← GPIO 26"), (ECHO, "HC-SR04P ECHO → GPIO 27")]
    rows.append((BUZ_C, "buzzer + ← GPIO 25"))
    if motors:
        rows += [(JMP[0], "PCA9685 8..15 → DRV8833 IN1..IN4"), (M_RED, "motor red → OUT1 / OUT3"),
                 (M_BLK, "motor black → OUT2 / OUT4")]
    for i, (pin, lab) in enumerate(cfg.get("line", [])):
        rows.append((LINE_COL[i % len(LINE_COL)], f"line sensor {lab} OUT → GPIO {pin}"))
    h = 50 + 26 * len(rows)
    panel(px, y, pw, h, "WIRE COLOURS")
    for i, (c, txt) in enumerate(rows):
        x, yy = px + 22, y + 58 + i * 26
        e(f'<line x1="{x}" y1="{yy}" x2="{x + 34}" y2="{yy}" stroke="{darker(c)}" stroke-width="7" stroke-linecap="round"/>')
        e(f'<line x1="{x}" y1="{yy}" x2="{x + 34}" y2="{yy}" stroke="{c}" stroke-width="4" stroke-linecap="round"/>')
        text(x + 46, yy, txt, 13, "start", "normal", "#37474f")
    y += h + 18
    notes = ["1. Set the buck converter to 5.0 V with a multimeter BEFORE",
             "    connecting it. 5 V feeds the PCA9685 V+ terminal (servos),",
             "    the ESP32 5V pin" + (" and the DRV8833 VCC." if motors else "."),
             "2. ESP32 pins take 3.3 V only: sensors run on 3V3, never 5 V.",
             "3. Servo plugs: brown on GND (board edge), orange on PWM.",
             "4. Upload the sketch over USB-C (Arduino IDE: ESP32 Dev Module,",
             "    Minimal SPIFFS) or the web flasher; later updates over Wi-Fi.",
             "5. Don't power the robot from USB alone: servos need the battery."]
    if motors:
        notes += ["6. DRV8833: EEP / ULT stay free. If a motor never turns,",
                  "    link EEP to VCC (some boards have no pull-up)."]
    notes += cfg.get("notes", [])
    h = 50 + 22 * len(notes)
    panel(px, y, pw, h, "IMPORTANT")
    for i, ln in enumerate(notes):
        text(px + 20, y + 60 + i * 22, ln, 13, "start", "normal", "#37474f")
    e("</svg>")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print("wrote", svg_path)
    mw.W, mw.H = W, H
    mw.to_png(svg_path, png_path)
