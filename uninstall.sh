#!/bin/bash
# Go back to the stock boot screen. Run with sudo.
set -euo pipefail
t=/usr/share/plymouth/themes/framework-fade
update-alternatives --remove default.plymouth "$t/framework-fade.plymouth"
rm -rf "$t"
update-initramfs -u -k "$(uname -r)"
