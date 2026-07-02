# TensorFlow Lite Model Directory

Place trained `.tflite` models in this directory for Edge AI inference.

## Bundled Models

| Model File | Purpose | Status |
|------------|---------|--------|
| `face_landmarker.task` | MediaPipe Face Landmarker (478 landmarks) | **Included** |

## Expected Models (Future)

| Model File | Purpose | Input Size |
|------------|---------|------------|
| `drowsiness.tflite` | Eye closure / drowsiness classification | 224×224 RGB |
| `distraction.tflite` | Gaze / head pose classification | 224×224 RGB |
| `yawn.tflite` | Yawn detection | 224×224 RGB |

## Integration

EdgeGuard uses an abstract `BaseDetector` interface. To enable TFLite inference:

1. Train or obtain a compatible `.tflite` model.
2. Copy it to this directory.
3. Install TensorFlow Lite runtime:
   ```bash
   pip install tflite-runtime
   # or full TensorFlow:
   pip install tensorflow
   ```
4. Swap the detector in `app.py`:
   ```python
   from detector.tflite_detector import TFLiteDetector
   eye_detector = TFLiteDetector(model_path="models/drowsiness.tflite")
   ```

The UI, alertness engine, and logging layers require **no changes**.

## Raspberry Pi / Jetson Deployment

- **Raspberry Pi**: Use `tflite-runtime` ARM builds; replace `WebcamSource` with `PiCameraSource`.
- **Jetson Nano**: Use TensorRT-optimized `.tflite` or `.engine` models with the same detector interface.

## Model Training Notes

Recommended training data:
- Driver-facing camera frames labeled for drowsiness states
- Augment with varied lighting, eyewear, and head angles
- Export with TensorFlow Lite converter (`tf.lite.TFLiteConverter`)

See `detector/tflite_detector.py` for the reference implementation.
