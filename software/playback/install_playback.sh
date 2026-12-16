#!/bin/sh
# Turns a fresh Debian 13 (GNOME) into the console: boots straight into Epilogue Playback, full screen.
#  1) installs Playback from the Flatpak bundle downloaded from epilogue.co (Linux version)
#  2) USB access to the GB Operator and SN Operator (udev rules, dialout group)
#  3) GNOME Kiosk session whose only program is Playback (restarted if it closes)
#  4) GDM logs the console's user in automatically, straight into that session
#
# Usage, in the "playback" folder copied to the console, with both Operators plugged in:
#   sudo sh install_playback.sh                                  (uses the .flatpak file found in this folder)
#   sudo sh install_playback.sh ~/Downloads/co.epilogue.Playback.amd64.flatpak
# To undo (back to the normal GNOME desktop, Playback stays installed):
#   sudo sh install_playback.sh --remove
set -e
[ "$(id -u)" -eq 0 ] || { echo "Run this script with sudo"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
U="${SUDO_USER:-}"
[ -n "$U" ] && [ "$U" != root ] || { echo "Run it with sudo from the console's user account, not as root"; exit 1; }
HOME_U=$(getent passwd "$U" | cut -d: -f6)
APP=co.epilogue.Playback
GDM=/etc/gdm3/daemon.conf
ACCOUNT=/var/lib/AccountsService/users/$U
KIOSK="$HOME_U/.local/bin/gnome-kiosk-script"

set_session() {   # set_session NAME: session GDM opens for the user
  mkdir -p "$(dirname "$ACCOUNT")"
  [ -f "$ACCOUNT" ] || echo "[User]" > "$ACCOUNT"
  for key in Session XSession; do
    if grep -q "^$key=" "$ACCOUNT"; then sed -i "s|^$key=.*|$key=$1|" "$ACCOUNT"; else sed -i "/^\[User\]/a $key=$1" "$ACCOUNT"; fi
  done
}

if [ "$1" = "--remove" ]; then
  [ -e "$GDM.before-retrotendo" ] && cp "$GDM.before-retrotendo" "$GDM"
  set_session gnome
  echo "Automatic login and kiosk session removed: the normal GNOME desktop is back after a reboot."
  echo "Playback stays installed (flatpak uninstall $APP to remove it)."
  exit 0
fi

echo "1/4  Playback"
apt-get install -y flatpak
flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo   # its runtime
BUNDLE="$1"
[ -n "$BUNDLE" ] || BUNDLE=$(ls "$HERE"/*.flatpak 2>/dev/null | head -1 || true)
if [ -n "$BUNDLE" ]; then
  flatpak install -y --system "$BUNDLE"
elif flatpak info "$APP" >/dev/null 2>&1; then
  echo "   already installed"
else
  echo "   Download the Linux version (Flatpak) of Playback from epilogue.co, put the .flatpak file"
  echo "   in this folder (or give its path), and run this script again."
  exit 1
fi

echo "2/4  USB access to the Operators"
# GB Operator: IDs from Epilogue's Linux guide. Other Epilogue devices plugged in now (SN Operator) are added too.
IDS="123b 123c $(lsusb 2>/dev/null | sed -n 's/.*ID 16d0:\([0-9a-f]\{4\}\).*/\1/p' | tr '\n' ' ')"
RULES=/etc/udev/rules.d/99-epilogue.rules
echo "# Epilogue GB Operator / SN Operator (Retrotendo, install_playback.sh)" > "$RULES"
for id in $(echo "$IDS" | tr ' ' '\n' | sort -u); do
  echo "SUBSYSTEM==\"usb\", ATTRS{idVendor}==\"16d0\", ATTRS{idProduct}==\"$id\", MODE=\"0666\"" >> "$RULES"
done
cat "$RULES"
udevadm control --reload-rules && udevadm trigger
usermod -aG dialout "$U"

echo "3/4  Kiosk session: Playback only, full screen"
apt-get install -y gnome-kiosk gnome-kiosk-script-session
mkdir -p "$(dirname "$KIOSK")"
if [ -f "$KIOSK" ] && ! grep -q "$APP" "$KIOSK"; then cp "$KIOSK" "$KIOSK.before-playback"; fi
if [ ! -f "$KIOSK" ] || ! grep -q "$APP" "$KIOSK"; then
  cat > "$KIOSK" <<SCRIPT
#!/bin/sh
# Started by the GNOME Kiosk session at login: Playback full screen; if it closes, it starts again.
flatpak run $APP
sleep 1
exec "\$0" "\$@"
SCRIPT
fi
chmod +x "$KIOSK"
chown -R "$U": "$HOME_U/.local"
mkdir -p "$HOME_U/.config/gnome-kiosk"
cp "$HERE/../kiosk/window-config.ini" "$HOME_U/.config/gnome-kiosk/window-config.ini" 2>/dev/null || true
chown -R "$U": "$HOME_U/.config/gnome-kiosk"

echo "4/4  Automatic login into the kiosk session"
SESSION=$(ls /usr/share/wayland-sessions/ 2>/dev/null | grep -m1 'kiosk-script' | sed 's/\.desktop$//')
[ -n "$SESSION" ] || { echo "   GNOME Kiosk script session not found in /usr/share/wayland-sessions"; exit 1; }
set_session "$SESSION"
[ -e "$GDM.before-retrotendo" ] || cp "$GDM" "$GDM.before-retrotendo"
sed -i '/^[# ]*AutomaticLoginEnable *=/d; /^[# ]*AutomaticLogin *=/d' "$GDM"
sed -i "/^\[daemon\]/a AutomaticLogin=$U" "$GDM"
sed -i "/^\[daemon\]/a AutomaticLoginEnable=true" "$GDM"

echo
echo "Done: at the next boot, $U is logged in automatically into Playback, full screen ($SESSION)."
echo "Then run the boot animation scripts (../install_all.sh does everything), and reboot."
