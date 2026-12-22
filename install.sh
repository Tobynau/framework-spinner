#!/bin/bash
# Install the framework-fade boot theme. Undo with: sudo bash uninstall.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
dst=/usr/share/plymouth/themes/framework-fade
link=/usr/share/plymouth/themes/default.plymouth
kver=$(uname -r)
img=/boot/initrd.img-$kver
bak=/var/backups/initrd.img-$kver.before-framework-fade

[ -e "$bak" ] || cp -p "$img" "$bak"
restore() {
    echo "FAILED: restoring the previous boot image and theme"
    update-alternatives --remove default.plymouth "$dst/framework-fade.plymouth" || true
    cp -p "$bak" "$img"
}
trap restore ERR

install -d -m755 "$dst"
rm -f "$dst"/*.png
install -m644 "$here"/framework-fade/* "$dst"/
update-alternatives --install "$link" default.plymouth "$dst/framework-fade.plymouth" 210
update-alternatives --set default.plymouth "$dst/framework-fade.plymouth"

# Only the running kernel's image is rebuilt; the older kernel stays as a fallback.
update-initramfs -u -k "$kver"

echo "--- checks"
new=$(lsinitrd "$img"); old=$(lsinitrd "$bak")
grep -q 'themes/framework-fade/in-83.png' <<<"$new"
grep -q 'themes/framework-fade/out-71.png' <<<"$new"
grep -q 'themes/framework-fade/framework-fade.plymouth' <<<"$new"
grep -q 'framework-fade/framework-fade.script' <<<"$new"
grep -q 'framework-fade/spin-59.png' <<<"$new"
grep -q 'plymouth/script.so' <<<"$new"
grep -q 'plymouth/label-pango.so' <<<"$new"
for f in systemd-cryptsetup cryptsetup dm-crypt etc/crypttab sbin/lvm; do
    if grep -q "$f" <<<"$old"; then grep -q "$f" <<<"$new"; echo "ok: $f"; fi
done
echo "theme: $(readlink -f "$link")"
echo "ALL OK"
