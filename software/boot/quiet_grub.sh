#!/bin/sh
# Makes GRUB invisible so that the Retrotendo animation follows the motherboard logo directly.
#  - GRUB menu hidden (timeout 0); to show it anyway: hold Shift or press Esc at boot
#  - GRUB background = first frame of the animation (no black screen or text in between)
#  - graphics mode kept until Plymouth, kernel messages and cursor hidden
# Usage, in the "boot" folder copied to the console:   sudo sh quiet_grub.sh
# To undo:   sudo cp /etc/default/grub.before-quiet-grub /etc/default/grub && sudo update-grub
set -e
[ "$(id -u)" -eq 0 ] || { echo "Run this script with sudo"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
G=/etc/default/grub

[ -e "$G.before-quiet-grub" ] || cp "$G" "$G.before-quiet-grub"   # keeps the original, even when run again
cp "$HERE/retrotendo/boot-0.png" /boot/grub/retrotendo.png

set_key() {   # set_key KEY VALUE: replaces the line if it exists, otherwise adds it
  if grep -q "^#\?$1=" "$G"; then sed -i "s|^#\?$1=.*|$1=$2|" "$G"; else echo "$1=$2" >> "$G"; fi
}
set_key GRUB_TIMEOUT 0
set_key GRUB_TIMEOUT_STYLE hidden
set_key GRUB_RECORDFAIL_TIMEOUT 0
set_key GRUB_BACKGROUND /boot/grub/retrotendo.png
set_key GRUB_GFXMODE 2560x1440,1920x1080,auto
set_key GRUB_GFXPAYLOAD_LINUX keep
set_key GRUB_TERMINAL_OUTPUT gfxterm

for opt in quiet splash loglevel=3 rd.udev.log_level=3 vt.global_cursor_default=0 i915.fastboot=1; do
  if ! grep -q "^GRUB_CMDLINE_LINUX_DEFAULT=.*$opt" "$G"; then
    sed -i "s/^GRUB_CMDLINE_LINUX_DEFAULT=\"\(.*\)\"/GRUB_CMDLINE_LINUX_DEFAULT=\"\1 $opt\"/" "$G"
  fi
done
sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=" /GRUB_CMDLINE_LINUX_DEFAULT="/' "$G"

update-grub
echo
echo "GRUB is now hidden. Reboot to see it."
echo "To undo:  sudo cp $G.before-quiet-grub $G && sudo update-grub"
