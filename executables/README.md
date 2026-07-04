# Executables

Platform-specific builds are kept here:

- `windows/ALife.exe` - build on Windows using `build_windows.bat`
- `macos/ALife.app` - macOS application bundle built using `build_macos.sh`
- `macos/ALife-macOS.zip` - zipped macOS application for easy transfer
- `build_exe.py` - shared PyInstaller builder
- `build_windows.bat` / `build_macos.sh` - platform build helpers
- `BUILD_WINDOWS.md` - Windows build and submission instructions

PyInstaller builds only for the operating system on which it runs.

For a neat submission, include this whole `executables` folder. The Windows
folder contains build instructions until `ALife.exe` is built on Windows.
