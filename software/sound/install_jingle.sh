#!/bin/sh
# Retrotendo jingle at boot (optional). Plymouth plays no sound: a small systemd service
# plays the jingle as soon as the sound card is ready, and tells the animation to start at the same moment.
# Usage, in the "sound" folder copied to the console:   sudo sh install_jingle.sh
# To force an output (see  aplay -l):                   sudo DEVICE=plughw:0,3 sh install_jingle.sh
set -e
[ "$(id -u)" -eq 0 ] || { echo "Run this script with sudo"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"

apt-get install -y alsa-utils
mkdir -p /usr/share/sounds/retrotendo
cp "$HERE/retrotendo_jingle.wav" /usr/share/sounds/retrotendo/jingle.wav

# --- the launcher: waits for the sound card, finds the connected HDMI output, retries if needed
cat > /usr/local/bin/retrotendo-jingle <<'LAUNCHER'
#!/bin/sh
export LC_ALL=C                              # aplay output in English, whatever the system language
SOUND=/usr/share/sounds/retrotendo/jingle.wav
FORCE="__DEVICE__"

# lines "card 0: PCH [...], device 3: HDMI 0 [VG27AQ5A]"  ->  "0 3 VG27AQ5A"
devices() {
  aplay -l 2>/dev/null | grep -i hdmi | sed -n 's/^card \([0-9]*\):.*device \([0-9]*\): .*\[\(.*\)\]$/\1 \2 \3/p'
}

outputs() {
  [ -n "$FORCE" ] && { echo "$FORCE"; return; }
  # 1) the HDMI output carrying the name of a screen (connected): its name is not "HDMI N"
  devices | while read -r c d name; do
    case "$name" in "HDMI "[0-9]*|"") ;; *) echo "plughw:$c,$d" ;; esac
  done
  # 2) every HDMI output, then the default output
  devices | while read -r c d name; do echo "plughw:$c,$d"; done
  echo default
}

i=0
while [ $i -lt 50 ]; do                      # 50 x 0.1 s = 5 s for the sound card to appear (the boot waits)
  if aplay -l 2>/dev/null | grep -q "^card [0-9]"; then
    for c in /proc/asound/card[0-9]*; do       # turns on the digital outputs (often muted by default)
      n=${c##*card}
      for k in 0 1 2 3 4 5 6 7 8; do amixer -q -c "$n" sset "IEC958,$k" on 2>/dev/null || true; done
      amixer -q -c "$n" sset Master 85% unmute 2>/dev/null || true
    done
    for dev in $(outputs); do
      aplay -q -D "$dev" "$SOUND" 2>/dev/null &
      p=$!
      sleep 0.05
      if kill -0 "$p" 2>/dev/null; then        # aplay is playing: start the animation at the same time
        plymouth update --status=retrotendo-go 2>/dev/null || true
        if wait "$p"; then echo "jingle played on $dev"; exit 0; fi
      elif wait "$p"; then                     # (file played in under 50 ms: impossible, but tidy)
        exit 0
      fi
    done
  fi
  i=$((i + 1)); sleep 0.1
done
echo "no usable sound output"; aplay -l
exit 1
LAUNCHER
sed -i "s|__DEVICE__|${DEVICE:-}|" /usr/local/bin/retrotendo-jingle
chmod +x /usr/local/bin/retrotendo-jingle

# --- the service: starts early, doesn't hold up the boot
cat > /etc/systemd/system/retrotendo-jingle.service <<UNIT
[Unit]
Description=Retrotendo boot jingle
DefaultDependencies=no
After=systemd-udevd.service sound.target
Wants=sound.target
# Plymouth (and so the animation) stays on screen while the jingle plays: without this, on a fast
# boot, Plymouth quits right after the jingle starts and the animation freezes on its first frame.
Before=plymouth-quit.service plymouth-quit-wait.service display-manager.service getty@tty1.service systemd-user-sessions.service

[Service]
Type=oneshot
TimeoutStartSec=10
Environment=LC_ALL=C
ExecStart=/usr/local/bin/retrotendo-jingle

[Install]
WantedBy=sysinit.target
UNIT

systemctl daemon-reload
systemctl enable retrotendo-jingle.service
echo
echo "Jingle installed. Test it now (it should play on the screen):"
echo "  sudo /usr/local/bin/retrotendo-jingle"
echo "After a reboot, to see what happened:"
echo "  sudo journalctl -b -u retrotendo-jingle --no-pager"
