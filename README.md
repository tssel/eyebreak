# Eye Break

A macOS menu-bar app that reminds you to look away from your screen. By default, it prompts you every 20 minutes to look at something 20 feet away for 20 seconds.

## Setup

Install Python 3 and the PyObjC Cocoa bindings, then run the app from this directory:

```sh
python3 -m pip install pyobjc-framework-Cocoa
python3 eye_break.py
```

Eye Break runs in the menu bar, not the Dock. Leave it running to receive reminders.

## Usage

Click the **Eye** menu-bar item to pause reminders, show a break, snooze for five minutes, change the reminder interval, enable or disable **Start at Login**, or quit the app.

When a break prompt appears, press **Start** to begin the 20-second countdown. You can also snooze or skip it. If you lock your Mac while a prompt is open, its countdown starts or continues automatically. If you unlock before it finishes, press **Start** to resume the remaining time. If it finishes while locked, the prompt closes.

## Tests

```sh
python3 -m unittest -v
```

## License

MIT, see [LICENSE](LICENSE).
