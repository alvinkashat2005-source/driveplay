# driveplay

Stream an Android device's screen to a Tesla (or any browser). Renders while gear != P.

## Quick start

```bash
pip install -e .

# Test pattern (no device needed)
python -m driveplay run

# Android via USB (requires scrcpy + adb)
python -m driveplay run --source adb://

# Android via MJPEG (IP Webcam app)
python -m driveplay run --source http://192.168.1.100:8080/video

# Video file
python -m driveplay run --source movie.mp4 --size 1280x720
```

Then open `http://<server-ip>:8080` in the Tesla browser. Tap to fullscreen.

## Android setup

**USB (best quality):** Install [scrcpy](https://github.com/Genymobile/scrcpy). Connect phone via USB, enable USB debugging, run with `--source adb://`.

**WiFi (no cable):** Install [IP Webcam](https://play.google.com/store/apps/details?id=com.pas.webcam) on phone. Start server, use the MJPEG URL shown.

## Options

```
--source    adb:// | http://... | rtsp://... | file.mp4
--size      WxH output resolution (default 640x360)
--fps       Target frame rate (default 30)
--host      Bind address (default 0.0.0.0)
--port      Bind port (default 8080)
```
