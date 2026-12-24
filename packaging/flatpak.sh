#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
id=io.github.grimpfl_cloud.FozzysMediaOrganizer
version=$(PYTHONPATH=App python3 -c 'import updates;print(updates.CURRENT)')
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
base=$work/build
files=$base/files
app=$files/share/fozzys
icons=$files/share/icons/hicolor/128x128/apps
mkdir -p "$files/bin" "$files/share/applications" "$icons" "$app" "$base/export" dist
cp packaging/smoke.py App/*.py App/*.js App/ui.html App/wheels.json LICENSE THIRD_PARTY.md "$app/"
rsvg-convert -w 128 -h 128 docs/logo.svg -o "$icons/$id.png"
cat > "$files/bin/fozzys" <<'EOF'
#!/bin/sh
exec python3 -EsB /app/share/fozzys/linux.py
EOF
chmod +x "$files/bin/fozzys"
cat > "$files/share/applications/$id.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Fozzys Media Organizer
Exec=fozzys
Icon=$id
Categories=Graphics;Photography;
Terminal=false
EOF
cat > "$base/metadata" <<EOF
[Application]
name=$id
runtime=org.gnome.Platform/x86_64/50
sdk=org.gnome.Sdk/x86_64/50
command=fozzys

[Context]
shared=network;ipc;
sockets=wayland;fallback-x11;
filesystems=xdg-pictures;xdg-videos;/mnt;/media;/run/media;
EOF
mkdir -p "$base/export/share/applications" "$base/export/share/icons/hicolor/128x128/apps"
cp "$files/share/applications/$id.desktop" "$base/export/share/applications/"
cp "$icons/$id.png" "$base/export/share/icons/hicolor/128x128/apps/"
out=dist/Fozzys-Media-Organizer-$version-Linux-x86_64.flatpak
flatpak build-export --disable-sandbox --arch=x86_64 "$work/repo" "$base" beta
flatpak build-bundle --arch=x86_64 --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo "$work/repo" "$out" "$id" beta
ostree --repo="$work/verify" init --mode=archive-z2
flatpak build-import-bundle "$work/verify" "$out"
