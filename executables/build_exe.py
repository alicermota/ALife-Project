"""Build the graphical ALife application with PyInstaller.

For the required Windows executable, run this file with Python 3.11 on Windows:

    py -3.11 -m pip install pygame pyinstaller
    py -3.11 executables\build_exe.py

PyInstaller builds for the operating system on which it runs. It cannot create
a Windows .exe when this script is run on macOS or Linux.
"""

from importlib.util import find_spec
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys


BUILD_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BUILD_DIR.parent
ENTRY_POINT = PROJECT_DIR / "visual.py"
APP_NAME = "ALife"

# These file types are bundled automatically if they are added to the project.
ASSET_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".ico",
    ".wav", ".ogg", ".mp3", ".ttf", ".otf",
}
IGNORED_ASSET_DIRS = {
    "build", "dist", "executables", "__pycache__", ".git", ".venv", "venv",
    ".pyinstaller-cache",
}


def fail(message):
    print(f"\nBUILD ERROR: {message}")
    raise SystemExit(1)


def check_requirements():
    """Give clear setup instructions instead of an import traceback."""
    if sys.version_info[:2] != (3, 11):
        print(
            f"WARNING: this build is using Python {sys.version_info.major}."
            f"{sys.version_info.minor}; Python 3.11 is recommended."
        )
    if find_spec("PyInstaller") is None:
        fail(
            "PyInstaller is not installed.\n"
            "Install it with: py -3.11 -m pip install pyinstaller"
        )
    if find_spec("pygame") is None:
        fail(
            "Pygame is not installed.\n"
            "Install it with: py -3.11 -m pip install pygame"
        )
    if not ENTRY_POINT.exists():
        fail(f"Graphical entry point not found: {ENTRY_POINT}")


def find_assets():
    """Find optional interface assets while ignoring generated build folders."""
    assets = []
    for path in PROJECT_DIR.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in ASSET_EXTENSIONS:
            continue
        if any(part in IGNORED_ASSET_DIRS for part in path.relative_to(PROJECT_DIR).parts):
            continue
        assets.append(path)
    return sorted(assets)


def build_command(assets):
    output_dir = executable_directory()
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        str(ENTRY_POINT),
        "--name",
        APP_NAME,
        "--windowed",
        "--noconfirm",
        "--clean",
        "--collect-all",
        "pygame",
        "--distpath",
        str(output_dir),
        "--workpath",
        str(PROJECT_DIR / "build"),
        "--specpath",
        str(BUILD_DIR),
    ]
    # Windows submission uses one executable file. A macOS application is
    # correctly packaged as an .app bundle, for which PyInstaller uses onedir.
    if platform.system() != "Darwin":
        command.append("--onefile")

    for asset in assets:
        relative_parent = asset.relative_to(PROJECT_DIR).parent
        destination = "." if relative_parent == Path(".") else str(relative_parent)
        # os.pathsep becomes ";" on Windows, which is PyInstaller's required
        # --add-data separator for a Windows build.
        command.extend(["--add-data", f"{asset}{os.pathsep}{destination}"])

    icon = next((asset for asset in assets if asset.suffix.lower() == ".ico"), None)
    if icon is not None:
        command.extend(["--icon", str(icon)])
    return command


def expected_output():
    system = platform.system()
    if system == "Windows":
        return executable_directory() / f"{APP_NAME}.exe"
    if system == "Darwin":
        return executable_directory() / f"{APP_NAME}.app"
    return executable_directory() / APP_NAME


def executable_directory():
    system = platform.system()
    folder = {"Windows": "windows", "Darwin": "macos"}.get(system, system.lower())
    return BUILD_DIR / folder


def clean_generated_build_files():
    """Keep only the final platform-specific application after building."""
    for path in (
        PROJECT_DIR / "build",
        BUILD_DIR / f"{APP_NAME}.spec",
        PROJECT_DIR / ".pyinstaller-cache",
        PROJECT_DIR / "__pycache__",
    ):
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()

    # The macOS .app bundle is self-contained, so remove PyInstaller's extra
    # companion directory to keep the executables folder neat.
    macos_companion = executable_directory() / APP_NAME
    if platform.system() == "Darwin" and macos_companion.is_dir():
        shutil.rmtree(macos_companion)


def main():
    print("ALife graphical executable builder")
    print(f"Platform: {platform.system()} {platform.machine()}")
    print(f"Entry point: {ENTRY_POINT.relative_to(PROJECT_DIR)}")
    check_requirements()

    assets = find_assets()
    if assets:
        print("Including assets:")
        for asset in assets:
            print(f"  - {asset.relative_to(PROJECT_DIR)}")
    else:
        print("No runtime image, audio, font, or icon assets were found.")

    if platform.system() != "Windows":
        print("This run creates a macOS/Linux build. Run it on Windows for ALife.exe.")

    environment = dict(os.environ)
    environment["PYINSTALLER_CONFIG_DIR"] = str(PROJECT_DIR / ".pyinstaller-cache")
    subprocess.run(
        build_command(assets),
        cwd=PROJECT_DIR,
        env=environment,
        check=True,
    )

    output = expected_output()
    if not output.exists():
        fail(f"PyInstaller finished, but the expected output was not found: {output}")

    clean_generated_build_files()
    print("\nBUILD SUCCESSFUL")
    print(f"Executable created at: {output}")
    if platform.system() == "Windows":
        print("Windows executable: executables\\windows\\ALife.exe")
    elif platform.system() == "Darwin":
        print("macOS application: executables/macos/ALife.app")


if __name__ == "__main__":
    main()
