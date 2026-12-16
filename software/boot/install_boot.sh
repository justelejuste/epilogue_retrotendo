#!/bin/sh
# Installs the Retrotendo boot animation (Plymouth theme) on Debian 13 (Trixie).
# Usage, in the "boot" folder copied to the console:   sudo sh install_boot.sh
set -e

if [ "$(id -u)" -ne 0 ]; then
  echo "Run this script with sudo:  sudo sh install_boot.sh"
  exit 1
fi

HERE="$(cd "$(dirname "$0")" && pwd)"
DEST=/usr/share/plymouth/themes/retrotendo

echo "1/5  Installing Plymouth"
apt-get install -y plymouth plymouth-themes

echo "2/5  Copying the theme to $DEST"
rm -rf "$DEST"
mkdir -p "$DEST"
cp "$HERE"/retrotendo/* "$DEST"/

echo "3/5  Retrotendo becomes the default theme"
plymouth-set-default-theme retrotendo

echo "4/5  Kernel options: quiet splash (boot without text)"
if [ -f /etc/default/grub ]; then
  [ -e /etc/default/grub.before-retrotendo ] || cp /etc/default/grub /etc/default/grub.before-retrotendo
  for opt in quiet splash; do
    if ! grep -q "^GRUB_CMDLINE_LINUX_DEFAULT=.*\b$opt\b" /etc/default/grub; then
      sed -i "s/^GRUB_CMDLINE_LINUX_DEFAULT=\"\(.*\)\"/GRUB_CMDLINE_LINUX_DEFAULT=\"\1 $opt\"/" /etc/default/grub
    fi
  done
  sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=" /GRUB_CMDLINE_LINUX_DEFAULT="/' /etc/default/grub
  update-grub
else
  echo "   GRUB not found: add 'quiet splash' to the kernel options yourself."
fi

echo "5/5  Updating the initramfs (the theme must be in it to show early)"
update-initramfs -u

echo
echo "Done. Reboot to see the animation."
echo "To test it without rebooting (from a text console, Ctrl+Alt+F3):"
echo "  sudo plymouthd ; sudo plymouth --show-splash ; sleep 8 ; sudo plymouth quit"
