import sys, threading, time
sys.path.insert(0, ".")
import cv2
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from vision.camera import SpatialCamera

PORT = 8000
latest = None
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.end_headers()
        try:
            while True:
                with lock:
                    jpg = latest
                if jpg is None:
                    time.sleep(0.05)
                    continue
                self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(jpg))
                self.wfile.write(jpg)
                self.wfile.write(b"\r\n")
                time.sleep(1 / 20)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *a):
        pass


threading.Thread(target=ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever, daemon=True).start()

cam = SpatialCamera()
cam.start()
print(f"Open http://<pi-ip>:{PORT} in your laptop browser", flush=True)

t_last, n, fps = time.time(), 0, 0.0
try:
    while cam.running():
        r = cam.read()
        img = r.frame
        h = img.shape[0]
        persons = 0
        for d in r.detections:
            if d.confidence < 0.5:
                continue
            persons += d.label == "person"
            x1, y1, x2, y2 = d.box
            trusted = d.confidence >= 0.6 and 400 <= d.z_mm <= 4000
            col = (0, 255, 0) if trusted else (0, 165, 255)
            ztxt = f"{d.z_mm/1000:.2f}m" if trusted else "depth?"
            cv2.rectangle(img, (x1, y1), (x2, y2), col, 2)
            cv2.putText(img, f"{d.label} {d.confidence:.2f} {ztxt}", (x1 + 2, max(y1 - 6, 12)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1)
        n += 1
        if time.time() - t_last >= 1:
            fps, n, t_last = n / (time.time() - t_last), 0, time.time()
        cv2.putText(img, f"{fps:.1f} fps  persons: {persons}", (6, h - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if ok:
            with lock:
                latest = buf.tobytes()
except KeyboardInterrupt:
    pass
finally:
    cam.stop()
