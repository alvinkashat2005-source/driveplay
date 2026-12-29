#!/data/data/com.termux/files/usr/bin/bash
# driveplay Termux setup
# Run this once after installing Termux on your Android device.

set -e

echo "=== driveplay Termux setup ==="
echo ""

# Update packages
pkg update -y
pkg upgrade -y

# Install Python and ffmpeg
pkg install -y python ffmpeg

# Install pip deps
pip install aiohttp

# Clone and install driveplay
if [ -d "$HOME/driveplay" ]; then
    cd "$HOME/driveplay" && git pull
else
    pkg install -y git
    git clone https://github.com/alvinkashat2005-source/driveplay.git "$HOME/driveplay"
fi

cd "$HOME/driveplay"
pip install -e .

echo ""
echo "=== Setup complete ==="
echo ""
echo "To start streaming your screen to Tesla:"
echo ""
echo "  python -m driveplay run"
echo ""
echo "Then open http://<this-phone-ip>:8080 in Tesla browser."
echo ""
echo "Find your IP with: ifconfig wlan0 | grep inet"
echo ""
echo "Options:"
echo "  --fps 15          Lower FPS to save battery"
echo "  --size 480x270    Lower resolution for smoother stream"
echo "  --port 9090       Use a different port"
echo ""
