"""Camera layer: owns the DepthAI pipeline, returns plain Python objects.

Nothing outside this module should import depthai.
"""
from dataclasses import dataclass
import logging
import depthai as dai

log = logging.getLogger("vision.camera")

MODEL = "yolov6-nano"
PLATFORM = "RVC2"


@dataclass
class Detection:
    label: str
    confidence: float
    box: tuple          # (x1, y1, x2, y2) in pixels of the returned frame
    x_mm: float
    y_mm: float
    z_mm: float


@dataclass
class Result:
    frame: object       # BGR numpy array (512x384)
    detections: list
    timestamp: float


class SpatialCamera:
    def __init__(self, model=MODEL, platform=PLATFORM):
        self._desc = dai.NNModelDescription(model, platform=platform)
        self._pipeline = None
        self._q_det = None
        self._q_img = None
        self.labels = []
        self.usb_speed = "?"

    def start(self):
        p = dai.Pipeline()
        cam = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
        left = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_B)
        right = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_C)
        stereo = p.create(dai.node.StereoDepth)
        stereo.setLeftRightCheck(True)
        stereo.setSubpixel(False)
        stereo.initialConfig.setMedianFilter(dai.MedianFilter.KERNEL_7x7)
        stereo.setDepthAlign(dai.CameraBoardSocket.CAM_A)
        left.requestOutput((640, 400)).link(stereo.left)
        right.requestOutput((640, 400)).link(stereo.right)

        nn = p.create(dai.node.SpatialDetectionNetwork).build(cam, stereo, self._desc)
        nn.setBoundingBoxScaleFactor(0.5)
        nn.setDepthLowerThreshold(300)
        nn.setDepthUpperThreshold(6000)
        self.labels = nn.getClasses()
        self._q_det = nn.out.createOutputQueue()
        self._q_img = nn.passthrough.createOutputQueue()

        p.start()
        self._pipeline = p
        self.usb_speed = p.getDefaultDevice().getUsbSpeed().name
        log.info("pipeline started, USB speed: %s", p.getDefaultDevice().getUsbSpeed())

    def read(self):
        """Block until the next frame; returns a Result."""
        det = self._q_det.get()
        img = self._q_img.get().getCvFrame()
        h, w = img.shape[:2]
        out = []
        for d in det.detections:
            c = d.spatialCoordinates
            out.append(Detection(
                label=self.labels[d.label],
                confidence=d.confidence,
                box=(int(d.xmin * w), int(d.ymin * h), int(d.xmax * w), int(d.ymax * h)),
                x_mm=c.x, y_mm=c.y, z_mm=c.z,
            ))
        return Result(frame=img, detections=out, timestamp=det.getTimestamp().total_seconds())

    def running(self):
        return self._pipeline is not None and self._pipeline.isRunning()

    def stop(self):
        if self._pipeline is not None:
            self._pipeline.stop()
            self._pipeline = None
