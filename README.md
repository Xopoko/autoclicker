# AutoClicker

A Windows auto-clicker with both a Tkinter GUI and a CLI. It sends virtual
mouse clicks to a fixed screen position without moving the cursor.

![AutoClicker GUI](assets/screenshot.png)

## Features
- GUI and CLI modes
- Virtual clicks to a specific window without moving the cursor
- Configurable rate, total clicks, delay, and button selection
- Optional fail-safe: move the cursor to any screen corner to stop

## Requirements
- Windows 10/11
- Python 3.10+
- `pywin32`

## Install
```bash
pip install -r requirements.txt
```

## Download
Grab the latest `AutoClickerGUI.exe` from the GitHub Releases page.

## GUI usage
```bash
python autoclicker_gui.py
```

## CLI usage
```bash
python autoclicker.py 500 400 --rate 10 --count 100 --button left --pause 2
```

## Build the Windows executable
```bash
pip install pyinstaller
pyinstaller AutoClickerGUI.spec
```
The executable will be created at `dist/AutoClickerGUI.exe`.

## Safety
Auto-clickers can trigger unintended actions if pointed at the wrong window.
Double-check your coordinates before starting. The fail-safe stops clicking
when you move the cursor to any screen corner.

## License
MIT
