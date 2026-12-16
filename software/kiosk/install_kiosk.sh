#!/bin/sh
# Removes the grey screen between the boot animation and Playback (GNOME Kiosk session started by GDM).
#  1) the very first thing the kiosk script does: show the last frame of the animation (the title)
#  2) Playback full screen (window-config.ini)
#  3) desktop programs that are useless in a kiosk no longer start (Playback loads faster)
# Requires the kiosk session made by ../playback/install_playback.sh (~/.local/bin/gnome-kiosk-script).
# Usage, in the "kiosk" folder copied to the console, WITHOUT sudo:   sh install_kiosk.sh
# To undo:                                                            sh install_kiosk.sh --remove
set -e
[ "$(id -u)" -ne 0 ] || { echo "Run this script without sudo, as the console's user"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
KIOSK="$HOME/.local/bin/gnome-kiosk-script"
DATA="$HOME/.local/share/retrotendo"
AUTO="$HOME/.config/autostart"
CFG="$HOME/.config/gnome-kiosk/window-config.ini"
MARK="# retrotendo: hides the grey background"
LINE='python3 "$HOME/.local/share/retrotendo/retrotendo-screen.py" &   '"$MARK"
OLD_MARK="# retrotendo : cache le fond gris"         # earlier, French version of this script

if [ "$1" = "--remove" ]; then
  sed -i "/$MARK/d; /$OLD_MARK/d" "$KIOSK"
  grep -l "^X-Retrotendo=" "$AUTO"/*.desktop 2>/dev/null | xargs -r rm -f
  rm -f "$HOME/.config/systemd/user/localsearch-3.service"          # = systemctl --user unmask
  rm -rf "$DATA"
  if grep -q "Retrotendo" "$CFG" 2>/dev/null; then
    rm -f "$CFG"
    [ -e "$CFG.before-retrotendo" ] && mv "$CFG.before-retrotendo" "$CFG"
  fi
  echo "Removed. Reboot to check."; exit 0
fi

[ -f "$KIOSK" ] || { echo "Not found: $KIOSK  (run ../playback/install_playback.sh first)"; exit 1; }

# --- 1) transition screen
mkdir -p "$DATA"
rm -f "$DATA/retrotendo-ecran.py" "$DATA/fond.png"                  # files of the earlier version
cp "$HERE/retrotendo-screen.py" "$DATA/"
cp "$HERE/background.png" "$DATA/background.png"
[ -e "$KIOSK.before-retrotendo" ] || cp "$KIOSK" "$KIOSK.before-retrotendo"
sed -i "/$OLD_MARK/d" "$KIOSK"
if ! grep -q "$MARK" "$KIOSK"; then
  if head -1 "$KIOSK" | grep -q '^#!'; then
    sed -i "1a $LINE" "$KIOSK"
  else
    sed -i "1i $LINE" "$KIOSK"
  fi
fi

# --- 2) full screen: Playback keeps the full screen, the transition screen just covers the whole screen
mkdir -p "$HOME/.config/gnome-kiosk"
if [ -e "$CFG" ] && ! grep -q "Retrotendo" "$CFG" && [ ! -e "$CFG.before-retrotendo" ]; then cp "$CFG" "$CFG.before-retrotendo"; fi
cp "$HERE/window-config.ini" "$CFG"

# --- 3) autostart programs that are useless in a kiosk
mkdir -p "$AUTO"
for f in /etc/xdg/autostart/*.desktop; do
  [ -e "$f" ] || continue
  name=$(basename "$f")
  case "$name" in
    org.gnome.Software.desktop|org.gnome.Evolution-alarm-notify.desktop|im-launch.desktop|*DiskUtilityNotify*|localsearch-3.desktop)
      { echo "[Desktop Entry]"; grep -m1 "^Type=" "$f" || echo "Type=Application"
        grep -m1 "^Name=" "$f" || echo "Name=$name"
        echo "Hidden=true"; echo "X-Retrotendo=masked"; } > "$AUTO/$name"
      echo "  no longer starts: $name" ;;
  esac
done
# file indexing is started by a systemd user service, not by autostart
# (same as "systemctl --user mask", but also works outside a graphical session, from install_all.sh)
mkdir -p "$HOME/.config/systemd/user"
ln -sf /dev/null "$HOME/.config/systemd/user/localsearch-3.service" && echo "  no longer starts: localsearch-3.service"

echo
echo "Installed. The kiosk script now starts with:"
sed -n 1,3p "$KIOSK"
echo "Reboot the console to see the result."
