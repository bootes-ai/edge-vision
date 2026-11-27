# edge-vision

Edge AI vision system on a Raspberry Pi 4 with a Luxonis OAK-D Lite.
Object detection and stereo depth run on the camera chip, so the Pi only receives results.

## Hardware
- Raspberry Pi 4B (4 GB), Ubuntu 22.04, booting from a USB SSD
- OAK-D Lite on USB 3.0

## Software
- Python 3.10, DepthAI 3.12.2, OpenCV

## Status
- Detection: YOLOv6-nano 512x384, about 18 fps with spatial coordinates
- Distance: checked against a tape measure from 0.5 to 1.5 m (2 to 5 cm error), not verified beyond that
- Camera-side tracking was tested and dropped (identity lost under occlusion, ghost boxes)

## Layout
- `vision/camera.py`: camera and pipeline layer
- `scripts/`: small test and demo scripts
- `docs/LOG.md`: engineering log of what worked and what did not
