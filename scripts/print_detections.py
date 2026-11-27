import logging, sys, time
sys.path.insert(0, ".")
from vision.camera import SpatialCamera

logging.basicConfig(level=logging.INFO)
cam = SpatialCamera()
cam.start()
t0 = time.time()
n = 0
try:
    while cam.running() and time.time() - t0 < 15:
        r = cam.read()
        n += 1
        if n % 18 == 0:
            print([(d.label, round(d.confidence, 2), round(d.z_mm)) for d in r.detections], flush=True)
finally:
    cam.stop()
print(f"frames: {n}, fps: {time.time() and n / (time.time() - t0):.1f}")
