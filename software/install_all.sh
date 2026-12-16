#!/bin/sh
# Installs the whole Retrotendo console software in one go, on Debian 13 (GNOME):
# after a fresh install of Debian, or an update that broke something. Run it again at any time.
#
#   sudo sh install_all.sh                                    (Playback .flatpak file in playback/)
#   sudo sh install_all.sh ~/Downloads/co.epilogue.Playback.amd64.flatpak
#
# Steps:
#   1) Playback, Operators' USB access, kiosk session, automatic login   playback/install_playback.sh
#   2) Plymouth boot animation (2560 x 1440)                              boot/install_boot.sh
#   3) hidden GRUB, background = 1st frame, i915.fastboot                 boot/quiet_grub.sh
#   4) jingle at boot, in sync with the animation                         sound/install_jingle.sh
#   5) title instead of the grey screen, Playback full screen, lighter session
#                                                         kiosk/install_kiosk.sh (as the user)
set -e
[ "$(id -u)" -eq 0 ] || { echo "Run this script with sudo"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
U="${SUDO_USER:-}"
[ -n "$U" ] && [ "$U" != root ] || { echo "Run it with sudo from the console's user account, not as root"; exit 1; }

echo "=== 1/5 Playback and kiosk session";  sh "$HERE/playback/install_playback.sh" "$@"
echo "=== 2/5 boot animation";              sh "$HERE/boot/install_boot.sh"
echo "=== 3/5 hidden GRUB";                  sh "$HERE/boot/quiet_grub.sh"
echo "=== 4/5 jingle";                       sh "$HERE/sound/install_jingle.sh"
echo "=== 5/5 transition screen ($U)";       su - "$U" -c "sh '$HERE/kiosk/install_kiosk.sh'"

echo
echo "Everything is installed. Reboot the console:  sudo reboot"
