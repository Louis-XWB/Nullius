"""AppleScript execution for application-level automation."""

import subprocess


def run_applescript(script: str) -> str:
    """Execute an AppleScript and return its output."""
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(f"AppleScript error: {result.stderr.strip()}")
    return result.stdout.strip()


def open_application(app_name: str) -> None:
    """Open an application by name."""
    run_applescript(f'tell application "{app_name}" to activate')


def quit_application(app_name: str) -> None:
    """Quit an application by name."""
    run_applescript(f'tell application "{app_name}" to quit')


def get_frontmost_app() -> str:
    """Get the name of the frontmost application."""
    return run_applescript(
        'tell application "System Events" to get name of first application '
        "process whose frontmost is true"
    )


def get_window_position(app_name: str) -> tuple[int, int, int, int]:
    """Get the position and size of the frontmost window of an app.

    Returns (x, y, width, height).
    """
    pos = run_applescript(
        f'tell application "System Events" to tell process "{app_name}" '
        f"to get position of window 1"
    )
    size = run_applescript(
        f'tell application "System Events" to tell process "{app_name}" '
        f"to get size of window 1"
    )
    x, y = (int(v.strip()) for v in pos.split(","))
    w, h = (int(v.strip()) for v in size.split(","))
    return x, y, w, h


def list_running_apps() -> list[str]:
    """List all running application names."""
    output = run_applescript(
        'tell application "System Events" to get name of every application '
        "process whose visible is true"
    )
    return [name.strip() for name in output.split(",")]
