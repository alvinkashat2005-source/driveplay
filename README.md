# driveplay

Cast your Android screen to a Tesla browser. No middle machine needed. Renders while gear != P.

## Termux setup (Android to Tesla, no laptop)

1. Install [Termux](https://f-droid.org/en/packages/com.termux/) from F-Droid
2. Open Termux and run:
   ```
   curl -sL https://raw.githubusercontent.com/alvinkashat2005-source/driveplay/main/termux-setup.sh | bash
   ```
3. Start streaming:
   ```
   python -m driveplay run
   ```
4. Find your phone's IP:
   ```
   ifconfig wlan0 | grep inet
   ```
5. On the Tesla, open the browser and go to `http://<phone-ip>:8080`
6. Tap the screen to go fullscreen

Both the phone and Tesla must be on the same WiFi network (or use the Tesla's hotspot).

## How it works

```
Android screen --> screenrecord --> ffmpeg --> WebSocket --> Tesla browser
     (Termux)        (H264 pipe)    (JPEG)     (aiohttp)     (canvas)
```

Auto-restarts capture before Android's 3-minute `screenrecord` limit.
Falls back to `screencap` (slower, ~3 FPS) if ffmpeg is unavailable.

## Source options

```bash
# Self-capture in Termux (auto-detected on Android)
python -m driveplay run

# Force screenshot mode (no ffmpeg needed, slower)
python -m driveplay run --source screen://screencap

# From another Android via USB
python -m driveplay run --source adb://

# MJPEG stream (IP Webcam app)
python -m driveplay run --source http://192.168.1.100:8080/video

# Video file or RTSP
python -m driveplay run --source movie.mp4
python -m driveplay run --source rtsp://camera/stream
```

## Options

```
--source    screen:// | adb:// | http://... | rtsp://... | file.mp4
--size      WxH output resolution (default 640x360)
--fps       Target frame rate (default 15 on Termux, 30 otherwise)
--host      Bind address (default 0.0.0.0)
--port      Bind port (default 8080)
```

## Tips for Tesla

- Use `--fps 15 --size 480x270` if the stream stutters
- Tesla MCU1 handles lower resolutions better
- The HUD shows live FPS so you can tune it
- Tap anywhere on Tesla screen to toggle fullscreen
- The page auto-reconnects if the stream drops
