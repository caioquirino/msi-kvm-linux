#!/bin/bash
set -e

# Version from setup.py (simple extraction, assuming standard format)
VERSION=$(grep 'version=' setup.py | cut -d'"' -f2)
ARCH="all"

echo "Building packages for version $VERSION..."

# Create a staging directory
STAGING_DIR="pkg_stage"
rm -rf "$STAGING_DIR"
mkdir -p "$STAGING_DIR"

# Install to staging directory
python3 setup.py install --root="$STAGING_DIR" --prefix=/usr --optimize=1

# --- Build .deb ---
echo "Building .deb package..."
fpm -s dir -t deb \
    -n msi-kvm \
    -v "$VERSION" \
    -a "$ARCH" \
    -m "Caio Quirino <your.email@example.com>" \
    --description "Control input switching for MSI MPG 321URX QD-OLED monitors via DDC/CI" \
    --url "https://github.com/caioquirino/msi-kvm-linux" \
    --license "MIT" \
    --depends "python3" \
    --depends "ddcutil" \
    --depends "python3-gi" \
    --depends "gir1.2-gtk-3.0" \
    --depends "gir1.2-handy-1" \
    --depends "gir1.2-ayatanaappindicator3-0.1" \
    --force \
    --chdir "$STAGING_DIR" \
    usr

# --- Build .rpm ---
echo "Building .rpm package..."
fpm -s dir -t rpm \
    -n msi-kvm \
    -v "$VERSION" \
    -a "noarch" \
    -m "Caio Quirino <your.email@example.com>" \
    --description "Control input switching for MSI MPG 321URX QD-OLED monitors via DDC/CI" \
    --url "https://github.com/caioquirino/msi-kvm-linux" \
    --license "MIT" \
    --depends "python3" \
    --depends "ddcutil" \
    --depends "python3-gobject" \
    --depends "gtk3" \
    --depends "libhandy" \
    --depends "libayatana-appindicator-gtk3" \
    --force \
    --chdir "$STAGING_DIR" \
    usr

echo "Packages built successfully."
ls -lh *.deb *.rpm
