import asyncio, sys, threading, time
from pathlib import Path
sys.path.insert(0, ".")
import cv2
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse, StreamingResponse
from vision.camera import SpatialCamera

app = FastAPI()
state = {"jpeg": None, "stats": {"fps": 0.0, "persons": 0, "detections": [], "usb": "?"}}
lock = threading.Lock()
stop = threading.Event()


def camera_loop():
    cam = SpatialCamera()
    cam.start()
    with lock:
        state["stats"]["usb"] = cam.usb_speed
    t_last, n = time.time(), 0
    try:
        while cam.running() and not stop.is_set():
            r = cam.read()
            img = r.frame
            h = img.shape[0]
            dets, persons = [], 0
            for d in r.detections:
                if d.confidence < 0.5:
                    continue
                trusted = d.confidence >= 0.6 and 400 <= d.z_mm <= 3000
                persons += d.label == "person"
                x1, y1, x2, y2 = d.box
                col = (0, 255, 0) if trusted else (0, 165, 255)
                ztxt = f"{d.z_mm/1000:.2f}m" if trusted else "depth?"
                cv2.rectangle(img, (x1, y1), (x2, y2), col, 2)
                cv2.putText(img, f"{d.label} {d.confidence:.2f} {ztxt}", (x1 + 2, max(y1 - 6, 12)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1)
                dets.append({"label": d.label, "conf": round(d.confidence, 2),
                             "x": round(d.x_mm), "y": round(d.y_mm), "z": round(d.z_mm),
                             "trusted": trusted})
            n += 1
            now = time.time()
            if now - t_last >= 1:
                with lock:
                    state["stats"]["fps"] = round(n / (now - t_last), 1)
                n, t_last = 0, now
            ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if ok:
                with lock:
                    state["jpeg"] = buf.tobytes()
                    state["stats"]["persons"] = persons
                    state["stats"]["detections"] = dets
    finally:
        cam.stop()


threading.Thread(target=camera_loop, daemon=True).start()

PAGE = """<html><head><title>edge-vision</title></head>
<body style="font-family:sans-serif;margin:16px">
<h3>edge-vision</h3>
<div style="display:flex;gap:16px;flex-wrap:wrap">
  <img src="/video" style="max-width:640px;width:100%">
  <div>
    <div id="s">connecting...</div>
    <table id="t" border="1" cellpadding="4" style="border-collapse:collapse;margin-top:8px"></table>
  </div>
</div>
<script>
const ws = new WebSocket("ws://" + location.host + "/ws");
ws.onmessage = e => {
  const d = JSON.parse(e.data);
  document.getElementById("s").textContent =
    d.fps + " fps | USB " + d.usb + " | persons: " + d.persons;
  let rows = "<tr><th>object</th><th>conf</th><th>X mm</th><th>Y mm</th><th>Z mm</th></tr>";
  for (const o of d.detections)
    rows += "<tr><td>" + o.label + "</td><td>" + o.conf + "</td><td>" + o.x + "</td><td>" + o.y +
            "</td><td>" + (o.trusted ? o.z : "depth?") + "</td></tr>";
  document.getElementById("t").innerHTML = rows;
};
ws.onclose = () => document.getElementById("s").textContent = "disconnected";
</script></body></html>"""


@app.get("/")
def index():
    return HTMLResponse((Path(__file__).parent / "static" / "index.html").read_text())


async def mjpeg():
    while True:
        with lock:
            jpg = state["jpeg"]
        if jpg is not None:
            yield b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n%b\r\n" % (len(jpg), jpg)
        await asyncio.sleep(1 / 20)


@app.get("/video")
def video():
    return StreamingResponse(mjpeg(), media_type="multipart/x-mixed-replace; boundary=frame")


@app.websocket("/ws")
async def ws(sock: WebSocket):
    await sock.accept()
    try:
        while True:
            with lock:
                payload = dict(state["stats"])
            await sock.send_json(payload)
            await asyncio.sleep(0.2)
    except Exception:
        pass


@app.on_event("shutdown")
def shutdown():
    stop.set()
