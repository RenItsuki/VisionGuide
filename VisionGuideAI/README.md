# VisionGuide AI

Windows desktop MVP for webcam object tracking and non-overlapping voice guidance using YOLO26n, OpenCV, ByteTrack, Tk, and offline text-to-speech.

## Run

From the workspace root:

```powershell
python -m pip install -r VisionGuideAI/requirements.txt
python -m VisionGuideAI.main
```

The default model is the existing `yolo26n.pt` in the workspace root. Settings are saved in `VisionGuideAI/config.json` after first launch.

## Behavior

- Tracks objects with ByteTrack and displays persistent IDs.
- Divides the camera view into a 3x3 grid (upper/middle/lower and left/middle/right).
- Uses tracked box movement to distinguish moving objects from stationary detections.
- Gives moving hazards concise warnings and suggests a safer left/right direction.
- Prioritizes hazards and repeats useful speech about every 1.5 seconds.
- Clears queued speech for very-close center hazards.
- Keeps detection, distance, and navigation modules independent of the desktop UI for later Android reuse.

## Model coverage

The stock COCO checkpoint covers person, vehicles, bicycle, motorcycle, chair, bottle, cup, backpack, laptop, dog, cat, and `dining table`. It does not cover `door`. The included HomeObjects-3K dataset covers door/table and other furniture, but a checkpoint trained only on it will no longer contain COCO people/vehicle classes. For all required classes in one model, train one checkpoint on a merged/combined dataset with a unified class map.

## Safety

Bounding-box area is only a rough proximity cue. This prototype has no calibrated depth sensing and must not be treated as a sole mobility aid or replacement for a cane, guide dog, or formal orientation-and-mobility training.
