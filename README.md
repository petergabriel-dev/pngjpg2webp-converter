# JPG/PNG to WebP Converter

Local macOS app for batch converting JPG/JPEG/PNG images to WebP.

## Build the Mac app

```bash
./scripts/build_macos_app.sh
```

The build creates:

```text
dist/WebP Converter.app
```

The script creates an isolated `.build-venv`, installs app/build deps, builds with PyInstaller, and ad-hoc signs the app when `codesign` is available.

## Install / launch

Double-click `dist/WebP Converter.app` to open the GUI.

To install it like a normal Mac app, drag or copy it to `/Applications`:

```bash
cp -R "dist/WebP Converter.app" /Applications/
```

Default icon is used for now.

## Local-only note

This build is for this Mac. It is not notarized for sharing. The app performs no network calls; it reads selected JPG/JPEG/PNG files and writes `.webp` files to the output folder you choose.

## Dev run

```bash
pip install -r requirements.txt
python3 src/app.py
```
