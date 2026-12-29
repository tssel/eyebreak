# Eye Break

A macOS menu-bar app that reminds you to look away from your screen. By default, it prompts you every 20 minutes to look at something 20 feet away for 20 seconds.

## Download

1. Download `Eye-Break-1.0.0.zip` from the [latest release](../../releases/latest).
2. Double-click the zip to unzip it, then drag **Eye Break** into your **Applications** folder.
3. Open it. The first time, macOS will block it because the app is not notarised:
   - Click **Done** (not Move to Bin), then open **System Settings > Privacy & Security**.
   - Scroll down, click **Open Anyway** next to "Eye Break", and enter your password.
   - Or in Terminal: `xattr -dr com.apple.quarantine "/Applications/Eye Break.app"`, then open it again.

Eye Break appears in the menu bar only (no Dock icon). It runs on Apple silicon and Intel Macs. Use **Start at Login** in its menu to launch it automatically.

## Run from source

Install Python 3 and the PyObjC Cocoa bindings, then run the app from this directory:

```sh
python3 -m pip install pyobjc-framework-Cocoa
python3 eye_break.py
```

Eye Break runs in the menu bar, not the Dock. Leave it running to receive reminders.

## Usage

Click the **Eye** menu-bar item to pause reminders, show a break, snooze for five minutes, change the reminder interval, enable or disable **Start at Login**, or quit the app.

When a break prompt appears, press **Start** to begin the 20-second countdown. You can also snooze or skip it. If you lock your Mac while a prompt is open, its countdown starts or continues automatically. If you unlock before it finishes, press **Start** to resume the remaining time. If it finishes while locked, the prompt closes.

## Build the app

```sh
python3 -m venv .venv
.venv/bin/pip install py2app pyobjc-framework-Cocoa
.venv/bin/python setup.py py2app
xattr -cr "dist/Eye Break.app"
codesign --force --deep --sign - "dist/Eye Break.app"
ditto -c -k --keepParent "dist/Eye Break.app" Eye-Break-1.0.0.zip
```

Use the python.org Python 3.13 (universal2) so the app runs on both Apple silicon and Intel.

## Tests

```sh
python3 -m unittest -v
```

## License

MIT, see [LICENSE](LICENSE).
