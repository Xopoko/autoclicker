#!/usr/bin/env python3
"""Auto-clicker that sends virtual clicks (does not move cursor)."""

import argparse
import sys
import time

try:
    import win32api
    import win32con
    import win32gui
except ImportError as exc:
    win32api = None
    win32con = None
    win32gui = None
    _WIN32_IMPORT_ERROR = exc
else:
    _WIN32_IMPORT_ERROR = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Auto-click at a fixed position with a chosen speed."
    )
    parser.add_argument("x", type=int, help="X coordinate of the target point.")
    parser.add_argument("y", type=int, help="Y coordinate of the target point.")
    parser.add_argument(
        "-r",
        "--rate",
        type=float,
        default=10.0,
        help="Clicks per second (default: 10).",
    )
    parser.add_argument(
        "-n",
        "--count",
        type=int,
        default=None,
        help="Total clicks to perform; omit to run until interrupted.",
    )
    parser.add_argument(
        "--button",
        choices=["left", "right", "middle"],
        default="left",
        help="Mouse button to use (default: left).",
    )
    parser.add_argument(
        "--pause",
        type=float,
        default=3.0,
        help="Seconds to wait before starting (default: 3).",
    )
    parser.add_argument(
        "--no-fail-safe",
        action="store_true",
        help="Disable corner fail-safe (move the cursor to a screen corner to stop).",
    )
    return parser.parse_args()


def _lparam_from_point(x: int, y: int) -> int:
    return (y << 16) | (x & 0xFFFF)


def send_virtual_click(hwnd: int, x_client: int, y_client: int, button: str) -> None:
    if button == "left":
        down, up, mask = win32con.WM_LBUTTONDOWN, win32con.WM_LBUTTONUP, win32con.MK_LBUTTON
    elif button == "right":
        down, up, mask = win32con.WM_RBUTTONDOWN, win32con.WM_RBUTTONUP, win32con.MK_RBUTTON
    else:
        down, up, mask = win32con.WM_MBUTTONDOWN, win32con.WM_MBUTTONUP, win32con.MK_MBUTTON

    lparam = _lparam_from_point(x_client, y_client)
    win32api.PostMessage(hwnd, down, mask, lparam)
    win32api.PostMessage(hwnd, up, 0, lparam)


def fail_safe_triggered() -> bool:
    x, y = win32api.GetCursorPos()
    width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
    margin = 2
    return (x <= margin and y <= margin) or (x >= width - margin and y <= margin) or (
        x <= margin and y >= height - margin
    ) or (x >= width - margin and y >= height - margin)


def main() -> None:
    args = parse_args()

    if _WIN32_IMPORT_ERROR is not None:
        sys.exit("This tool requires Windows with pywin32 installed.")

    if args.rate <= 0:
        sys.exit("Rate must be positive.")
    if args.count is not None and args.count <= 0:
        sys.exit("Count must be positive when provided.")

    target_hwnd = win32gui.WindowFromPoint((args.x, args.y))
    if not target_hwnd:
        sys.exit("Failed to find a window at the specified coordinates.")

    x_client, y_client = win32gui.ScreenToClient(target_hwnd, (args.x, args.y))
    interval = 1.0 / args.rate

    print(
        f"Target: ({args.x}, {args.y}), {args.rate:.2f} clicks/sec, "
        f"button: {args.button}, "
        f"{'stop with Ctrl+C' if args.count is None else f'{args.count} clicks'}."
    )
    if not args.no_fail_safe:
        print("Fail-safe: move the cursor to any screen corner to stop.")
    print(f"Starting in {args.pause:.1f}s...")

    try:
        time.sleep(args.pause)
    except KeyboardInterrupt:
        print("\nAborted before start.")
        return

    clicks_done = 0
    try:
        while True:
            send_virtual_click(target_hwnd, x_client, y_client, args.button)
            clicks_done += 1

            if args.count is not None and clicks_done >= args.count:
                break

            if not args.no_fail_safe and fail_safe_triggered():
                raise KeyboardInterrupt

            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped by user.")
    else:
        print("\nRequested number of clicks completed.")

    print(f"Total clicks: {clicks_done}")


if __name__ == "__main__":
    main()
