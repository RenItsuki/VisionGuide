# VisionGuidePhone

Android version of VisionGuide AI.

It uses:

- CameraX for live camera preview
- ONNX Runtime Android for the exported `yolo26n.onnx` model
- Android TextToSpeech for voice guidance
- 3x3 grid guidance: upper/middle/lower + left/center/right
- Motion detection across frames
- Direction suggestions like `Move left`, `Move right`, and `Stop`

## App UI

The phone app has three main controls:

- **Start / Stop**: opens or closes the camera detection loop.
- **Settings**: lets you change speech delay, motion sensitivity, notify distance, side-edge ignore area, and priority override.
- **Guidance card**: shows the latest spoken instruction.

While the camera opens, the app shows a small pulsing **Opening camera...** animation.

## Guidance behavior

- Strong moving objects get priority over still objects.
- Small movement is ignored because it may come from the user walking.
- Far objects are announced without left/right movement commands.
- Objects on the very far left/right edge are treated as lower collision risk, so the app informs you without telling you to dodge.
- Speech waits about 2 seconds by default.
- Higher priority hazards, people, vehicles, and strong moving objects can override the delay.

## Build in Android Studio

1. Open Android Studio.
2. Choose **Open**.
3. Select this folder:

   `C:\Users\JOY KARMAKAR\Documents\AI project\VisionGuidePhone`

4. Let Gradle sync.
5. Connect your Android phone with USB debugging enabled.
6. Press **Run**.

To build an APK, see [BUILD_APK.md](BUILD_APK.md).

The model is already included here:

`app/src/main/assets/yolo26n.onnx`

## Important

This project was created from the Windows prototype. I could not build the APK locally because this computer has no command-line Gradle/Android SDK configured, and the installed Java is Java 8. Android Studio includes its own modern JDK and Gradle support, so it should be used for the first APK build.
