# Engineering log

## 2026-11-27: spatial detection, tracking decision

### Worked
- OAK-D Lite holds USB 3.0 (SuperSpeed). The 480M reading is the bootloader
  state (03e7:2485); it switches to 5000M (03e7:f63b) once a program connects.
- YOLOv6-nano 512x384 on the camera chip: 20.5 fps max, ~8% of one Pi core.
- Spatial detection (detection + stereo depth): ~18.6 fps.
- Distance vs tape measure: 506 mm at 500 mm, 860 mm at 840 mm,
  2 to 5 cm error from 0.5 to 1.5 m. Not verified beyond 1.5 m.
- Stereo settings: left-right check on, 7x7 median filter, subpixel off,
  depth aligned to the RGB camera.

### Did not work
- Subpixel mode with the median filter: disparity range (3040) exceeds the
  median filter limit (1024), so the filter is disabled.
- YOLOv10-nano (512x288): only 15 fps, slower than YOLOv6-nano despite
  fewer pixels. Cause not investigated.
- Camera-side tracking: imageless tracker drops the ID immediately when
  detection stops; color-histogram tracker keeps IDs through short gaps but
  leaves ghost boxes. Both lose identity under occlusion.
- Depth fails on shiny steel, glass and plain white surfaces, and below
  about 40 cm.

### Decisions
- Per-frame detection with spatial coordinates, no persistent IDs.
- Show distance only when confidence >= 0.6 and 0.4 m <= Z <= 3 m.

### Dashboard (scripts/dashboard.py)
- Live MJPEG view with boxes, labels, confidence and distance, built on vision/camera.py.
- Green box = confidence >= 0.6 and 0.4 m <= Z <= 3 m; orange "depth?" otherwise.
- Person count and fps overlaid. No ghost boxes: a box exists only while the detector sees the object.

### Dashboard v2 (scripts/dashboard_ws.py, scripts/static/index.html)
- FastAPI: MJPEG video at /video, JSON stats over WebSocket at /ws.
- Dark UI with fps sparkline, per-object confidence and distance, auto-reconnect.
- USB link read from the camera instead of hardcoded.

### Depth range check
- Tape measure vs camera Z checked at about 0.5, 1.5 and 4 m; error at 4 m was similar to the near range.
- Trusted range raised from 3 m to 4 m (confidence >= 0.6 and 0.4 m <= Z <= 4 m).
- Beyond 4 m not verified. Depth steps grow with distance, so absolute error is larger at range.

### Depth range check
- Tape measure vs camera Z checked at about 0.5, 1.5 and 4 m; error at 4 m was similar to the near range.
- Trusted range raised from 3 m to 4 m (confidence >= 0.6 and 0.4 m <= Z <= 4 m).
- Beyond 4 m not verified. Depth steps grow with distance, so absolute error is larger at range.
