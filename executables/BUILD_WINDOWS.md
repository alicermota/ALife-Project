# Building the Windows Executable

PyInstaller must run on Windows to create `ALife.exe`. It cannot create a
Windows executable from macOS or Linux.

## Required Windows setup

Install 64-bit Python 3.11, then open Command Prompt in the project folder and
run:

```bat
py -3.11 -m pip install pygame pyinstaller
py -3.11 executables\build_exe.py
```

The builder uses `visual.py`, creates a one-file graphical application without
a console window, and automatically includes supported image, audio, font, and
icon assets if they exist.

Expected output:

```text
executables\windows\ALife.exe
```

Test `executables\windows\ALife.exe` on a Windows computer before submission.

## Submission folder

Submit:

- `executables\` containing `windows\ALife.exe` and optionally `macos\ALife.app`
- `Alife-Report.pdf`
- `README.md`
- `visual.py`
- `core.py`
- `neural_network.py`
- `ga.py`
- `statistics.py`
- `main.py`
- `executables\build_exe.py`
- Any runtime assets, if later added

The `build\` folder, `ALife.spec`, `__pycache__`, and tests
are not required for the final submission.
