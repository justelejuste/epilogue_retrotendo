#!/bin/sh
# Goes back to Debian's original boot screen.   sudo sh uninstall_boot.sh
set -e
[ "$(id -u)" -eq 0 ] || { echo "Run this script with sudo"; exit 1; }
for t in ceratopsian emerald bgrt spinner; do
  if [ -d "/usr/share/plymouth/themes/$t" ]; then plymouth-set-default-theme -R "$t"; break; fi
done
rm -rf /usr/share/plymouth/themes/retrotendo
echo "Retrotendo theme removed."
