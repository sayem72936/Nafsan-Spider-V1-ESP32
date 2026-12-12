// Made by PhoneApp/build_app.py - the Wi-Fi controller page this robot serves at http://192.168.4.1
#pragma once
#include <pgmspace.h>
const char APP_PAGE[] PROGMEM = R"NAFSAN(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="theme-color" content="#12161f"><meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>NAFSAN SPIDER V1 controller</title>
<style>:root{--acc:#ff6d00}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent;user-select:none;-webkit-user-select:none}
body{margin:0;background:#12161f;color:#fff;font-family:Segoe UI,Roboto,Arial,sans-serif;
     display:flex;justify-content:center;touch-action:manipulation}
.app{width:100%;max-width:480px;padding:14px 14px 28px}
h1{margin:4px 0 0;text-align:center;color:var(--acc);font-size:28px;letter-spacing:1px}
.sub{text-align:center;color:#90a4ae;font-size:13px;margin-bottom:10px}
.row{display:flex;gap:8px;margin:7px 0}
.row>*{flex:1}
button{border:0;border-radius:12px;color:#fff;font-weight:700;font-size:15px;padding:0 4px;height:52px;
       background:#263238;font-family:inherit;box-shadow:0 2px 0 rgba(0,0,0,.35)}
button:active,button.on{filter:brightness(1.35);transform:translateY(1px)}
button.acc{background:var(--acc)} button.red{background:#d50000} button.cyan{background:#00b8d4}
button.purple{background:#6a1b9a} button.grey{background:#455a64} button.green{background:#2e7d32}
button.big{height:78px;font-size:30px}
button.toggle.on{background:#00b8d4}
#status{text-align:center;font-weight:700;font-size:15px;color:#ff5252;margin:6px 0 2px}
#status.ok{color:#69f0ae}
#tele{text-align:center;font-weight:700;color:#00b8d4;font-size:15px;min-height:20px}
.sl{display:flex;align-items:center;gap:10px;margin:4px 0}
.sl span{width:92px;font-size:14px;color:#cfd8dc}
.sl b{width:44px;text-align:right;font-size:14px}
input[type=range]{flex:1;accent-color:var(--acc);height:32px}
.note{color:#78909c;font-size:12px;text-align:center;margin-top:14px;line-height:1.45}
.sec{color:#90a4ae;font-size:12px;letter-spacing:1px;margin:14px 2px 2px;text-transform:uppercase}
</style></head>
<body><div class="app">
<h1>NAFSAN SPIDER V1</h1><div class="sub">4-legged walking robot · ESP32 edition</div>
<div id="status">● Not connected</div>
<div id="tele">Eyes -- cm</div>
<div class="row"><button class="big" data-hold="G">↖</button><button class="big acc" data-hold="F">▲</button><button class="big" data-hold="I">↗</button></div>
<div class="row"><button class="big acc" data-hold="L">⟲</button><button class="big red" data-tap="S">■</button><button class="big acc" data-hold="R">⟳</button></div>
<div class="row"><button class="big" data-hold="H">↙</button><button class="big acc" data-hold="B">▼</button><button class="big" data-hold="J">↘</button></div>
<div class="row"><button class="" data-hold="Y">◀ CRAB</button><button class="" data-hold="T">CRAB ▶</button></div>
<div class="sl"><span>Speed</span><input type="range" id="spd" min="1" max="10" value="7" step="1"><b id="spd_v"></b></div>
<div class="sec">Actions</div>
<div class="row"><button class="purple" data-tap="P" data-status="Standing">STAND</button><button class="purple" data-tap="O" data-status="Resting">SIT</button><button class="purple" data-tap="W" data-status="Waving hello">WAVE</button></div>
<div class="row"><button class="purple" data-tap="E" data-status="Dancing">DANCE</button><button class="purple" data-tap="Z" data-status="Push-ups">PUSH-UPS</button><button class="grey" data-hold="V" data-up="v" data-norep="1">HORN</button></div>
<div class="sec">Modes</div>
<div class="row"><button class="grey" data-tap="M" data-status="Manual">MANUAL</button><button class="grey" data-tap="A" data-status="Auto obstacle avoid">AUTO AVOID</button><button class="grey toggle" data-toggle="k|K|GAIT: CREEP|GAIT: TROT">GAIT: TROT</button></div>
<div class="row"><button class="grey" data-tap="u">BODY ▼</button><button class="grey" data-tap="U">BODY ▲</button><button class="grey" data-tap="C" data-status="Calibrate: all servos at 90°">CALIBRATE</button></div>
<div class="row"><button id="bye" class="red">STOP EVERYTHING</button></div>
<div class="note">Held arrows walk, release = stop.<br>Wi-Fi: NAFSAN-SPIDER-xxxx · password nafsan123 · http://192.168.4.1<br>Android app (Bluetooth): PhoneApp/NafsanSpider_Android.aia</div>
</div>
<script>
const CFG = {"stopCmd": "S", "byeCmd": "D", "tele": null, "sliders": [{"id": "spd", "cmd": "#", "digit": true, "sendOnConnect": true}]};
const BASE = (location.protocol.startsWith("http") && location.hostname) ? "" : "http://192.168.4.1";
let held = null, holdTimer = null, upCmd = null, online = false, said = false, q = [], busy = false, fails = 0;
const $ = id => document.getElementById(id);

function status(t, ok) { const s = $("status"); s.textContent = "● " + t; s.className = ok ? "ok" : ""; }

function pump() {
  if (busy) return;
  const path = q.length ? q.shift() : null;
  if (!path) return;
  busy = true;
  const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 1500);
  fetch(BASE + path, {cache: "no-store", signal: ctl.signal}).then(r => r.text()).then(t => {
    fails = 0;
    if (!online) { online = true; status("Connected to the robot", true); if (!said) hello(); }
    if (t) onLine(t.trim());
  }).catch(() => {
    if (++fails >= 2) { online = false; said = false; status("Not connected - join the robot's Wi-Fi", false); }
  }).finally(() => { clearTimeout(timer); busy = false; pump(); });
}

function send(cmd) {
  if (q.length > 6) q = q.filter(p => p !== "/t");          // never let a backlog build up
  q.push("/c?k=" + encodeURIComponent(cmd)); pump();
}

function hello() {
  said = true; send("#");
  for (const s of CFG.sliders || []) if (s.sendOnConnect) slide(s, $(s.id).value);
}

setInterval(() => { if (!q.length && !busy) { q.push("/t"); pump(); } }, 400);

// telemetry line from the robot. CFG.tele = {prefix, sliders: [slider id per field], text: "... {0} ... {1} ..."}
let dragging = null, dragEnd = 0;
function onLine(line) {
  const T = CFG.tele;
  if (!T || !line.startsWith(T.prefix + ",")) { $("tele").textContent = line; return; }
  const f = line.slice(T.prefix.length + 1).split(",");
  (T.sliders || []).forEach((id, i) => {
    if (!id || f[i] === undefined || id === dragging || Date.now() < dragEnd) return;
    const s = (CFG.sliders || []).find(x => x.id === id);
    $(id).value = f[i];
    $(id + "_v").textContent = s && s.show ? s.show.replace("#", f[i]) : f[i];
  });
  if (T.text) $("tele").textContent = T.text.replace(/\{(\d+)\}/g, (m, k) => (T.names && T.names[k] && T.names[k][f[k]]) || f[k] || "");
}

function press(cmd, up, rep) { release(); held = cmd; upCmd = up; send(cmd); if (rep) holdTimer = setInterval(() => send(held), 200); }
function release() {
  if (held === null) return;
  clearInterval(holdTimer); held = null; if (upCmd) send(upCmd);
}

function slide(s, v) {
  $(s.id + "_v").textContent = (s.show ? s.show.replace("#", v) : v);
  if (s.cmd) send(s.cmd.replace("#", s.digit ? String(Math.max(0, Math.min(9, v - 1))) : v));
}

function wire() {
  document.querySelectorAll("button[data-hold]").forEach(b => {
    const c = b.dataset.hold, up = b.dataset.up !== undefined ? b.dataset.up : CFG.stopCmd, rep = b.dataset.norep === undefined;
    const down = e => { e.preventDefault(); press(c, up, rep); b.classList.add("on"); };
    const up_ = e => { e.preventDefault(); b.classList.remove("on"); release(); };
    b.addEventListener("pointerdown", down); b.addEventListener("pointerup", up_);
    b.addEventListener("pointerleave", up_); b.addEventListener("pointercancel", up_);
    b.addEventListener("contextmenu", e => e.preventDefault());
  });
  document.querySelectorAll("button[data-tap]").forEach(b => b.addEventListener("click", () => {
    send(b.dataset.tap);
    if (b.dataset.status) $("tele").textContent = b.dataset.status;
  }));
  document.querySelectorAll("button[data-toggle]").forEach(b => {
    const [on, off, lon, loff] = b.dataset.toggle.split("|");
    b.addEventListener("click", () => {
      const now = !b.classList.contains("on"); b.classList.toggle("on", now);
      b.textContent = now ? lon : loff; send(now ? on : off);
    });
  });
  for (const s of CFG.sliders || []) {
    const el = $(s.id);
    let t = 0;
    el.addEventListener("input", () => { dragging = s.id; const n = Date.now(); if (n - t > 80 || !s.throttle) { t = n; slide(s, el.value); } });
    el.addEventListener("change", () => { slide(s, el.value); dragging = null; dragEnd = Date.now() + 700; });
    $(s.id + "_v").textContent = s.show ? s.show.replace("#", el.value) : el.value;
  }
  $("bye").onclick = () => { release(); send(CFG.byeCmd || "D"); };
  window.addEventListener("blur", release);
  document.addEventListener("visibilitychange", () => { if (document.hidden) release(); });
  status("Looking for the robot…", false);
}
window.addEventListener("load", wire);
</script>
</body></html>
)NAFSAN";
