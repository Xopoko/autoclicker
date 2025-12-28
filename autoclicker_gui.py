#!/usr/bin/env python3
"""GUI auto-clicker for Windows using Tkinter and virtual (non-moving) clicks."""

import threading
import tkinter as tk
from typing import Optional
from tkinter import messagebox, ttk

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


class AutoClickerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AutoClicker")
        self.root.resizable(False, False)

        self.stop_event = threading.Event()
        self.worker: Optional[threading.Thread] = None

        self.x_var = tk.StringVar(value="500")
        self.y_var = tk.StringVar(value="400")
        self.rate_var = tk.StringVar(value="10")
        self.count_var = tk.StringVar(value="")
        self.delay_var = tk.StringVar(value="2")
        self.button_var = tk.StringVar(value="left")
        self.fail_safe_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Waiting to start.")

        main = ttk.Frame(root, padding=12)
        main.grid(row=0, column=0, sticky="nsew")

        # Coord row
        ttk.Label(main, text="X:").grid(row=0, column=0, sticky="e", padx=4, pady=4)
        ttk.Entry(main, width=9, textvariable=self.x_var).grid(
            row=0, column=1, sticky="w", padx=4, pady=4
        )
        ttk.Label(main, text="Y:").grid(row=0, column=2, sticky="e", padx=4, pady=4)
        ttk.Entry(main, width=9, textvariable=self.y_var).grid(
            row=0, column=3, sticky="w", padx=4, pady=4
        )
        self.capture_btn = ttk.Button(
            main, text="Use current position", command=self.capture_position
        )
        self.capture_btn.grid(row=0, column=4, sticky="w", padx=4, pady=4)

        # Rate / count
        ttk.Label(main, text="Clicks per second:").grid(
            row=1, column=0, columnspan=2, sticky="e", padx=4, pady=4
        )
        ttk.Entry(main, width=9, textvariable=self.rate_var).grid(
            row=1, column=2, sticky="w", padx=4, pady=4
        )
        ttk.Label(main, text="Count (blank = infinite):").grid(
            row=1, column=3, sticky="e", padx=4, pady=4
        )
        ttk.Entry(main, width=9, textvariable=self.count_var).grid(
            row=1, column=4, sticky="w", padx=4, pady=4
        )

        # Delay / button
        ttk.Label(main, text="Start delay (sec):").grid(
            row=2, column=0, columnspan=2, sticky="e", padx=4, pady=4
        )
        ttk.Entry(main, width=9, textvariable=self.delay_var).grid(
            row=2, column=2, sticky="w", padx=4, pady=4
        )
        ttk.Label(main, text="Button:").grid(
            row=2, column=3, sticky="e", padx=4, pady=4
        )
        ttk.Combobox(
            main,
            width=8,
            textvariable=self.button_var,
            values=["left", "right", "middle"],
            state="readonly",
        ).grid(row=2, column=4, sticky="w", padx=4, pady=4)

        ttk.Checkbutton(
            main, text="Fail-safe (corner = stop)", variable=self.fail_safe_var
        ).grid(row=3, column=0, columnspan=5, sticky="w", padx=4, pady=4)

        btns = ttk.Frame(main)
        btns.grid(row=4, column=0, columnspan=5, sticky="ew", padx=4, pady=8)
        self.start_btn = ttk.Button(btns, text="Start", command=self.start_clicking)
        self.start_btn.pack(side="left", padx=4)
        self.stop_btn = ttk.Button(
            btns, text="Stop", command=self.stop_clicking, state="disabled"
        )
        self.stop_btn.pack(side="left", padx=4)

        ttk.Label(main, textvariable=self.status_var, wraplength=380).grid(
            row=5, column=0, columnspan=5, sticky="w", padx=4, pady=(4, 0)
        )

        if _WIN32_IMPORT_ERROR is not None:
            self.start_btn.config(state="disabled")
            self.capture_btn.config(state="disabled")
            self.status_var.set("Windows with pywin32 is required to start clicking.")

        root.protocol("WM_DELETE_WINDOW", self.on_close)

    def capture_position(self) -> None:
        if _WIN32_IMPORT_ERROR is not None:
            messagebox.showerror(
                "Unsupported platform",
                "AutoClicker requires Windows with pywin32 installed.",
            )
            return

        x, y = win32api.GetCursorPos()
        self.x_var.set(str(x))
        self.y_var.set(str(y))
        self.status_var.set(f"Set current coordinates: {x}, {y}.")

    def start_clicking(self) -> None:
        if _WIN32_IMPORT_ERROR is not None:
            messagebox.showerror(
                "Unsupported platform",
                "AutoClicker requires Windows with pywin32 installed.",
            )
            return

        try:
            x = int(self.x_var.get())
            y = int(self.y_var.get())
            rate = float(self.rate_var.get())
            delay = float(self.delay_var.get())
        except ValueError:
            messagebox.showerror(
                "Invalid input", "Enter numbers for X, Y, rate, and delay."
            )
            return

        try:
            count = int(self.count_var.get()) if self.count_var.get().strip() else None
        except ValueError:
            messagebox.showerror("Invalid input", "Click count must be an integer.")
            return

        if rate <= 0:
            messagebox.showerror("Invalid input", "Rate must be greater than 0.")
            return
        if count is not None and count <= 0:
            messagebox.showerror("Invalid input", "Click count must be greater than 0.")
            return
        if delay < 0:
            messagebox.showerror("Invalid input", "Delay cannot be negative.")
            return

        self.toggle_running(True)
        self.status_var.set(
            f"Target: ({x}, {y}), {rate:.2f} clicks/sec, "
            f"{'until stopped' if count is None else f'{count} clicks'}. "
            f"Starting in {delay:.1f} sec."
        )

        self.stop_event.clear()
        target_button = self.button_var.get()
        target_fail_safe = self.fail_safe_var.get()

        def worker():
            self._run_clicks(x, y, rate, count, delay, target_button, target_fail_safe)

        self.worker = threading.Thread(target=worker, daemon=True)
        self.worker.start()

    def stop_clicking(self) -> None:
        self.stop_event.set()
        self.status_var.set("Stopping...")

    def _run_clicks(
        self,
        x: int,
        y: int,
        rate: float,
        count: Optional[int],
        delay: float,
        button: str,
        fail_safe: bool,
    ) -> None:
        hwnd = win32gui.WindowFromPoint((x, y))
        if not hwnd:
            self._on_finished("No window found at the specified coordinates.")
            return

        if self.stop_event.wait(delay):
            self._on_finished("Stopped before start.")
            return

        interval = 1.0 / rate
        clicks_done = 0

        try:
            x_client, y_client = win32gui.ScreenToClient(hwnd, (x, y))
        except win32gui.error:
            self._on_finished("Failed to get client coordinates.")
            return

        while not self.stop_event.is_set():
            send_virtual_click(hwnd, x_client, y_client, button)
            clicks_done += 1

            if count is not None and clicks_done >= count:
                self._on_finished(f"Done: {clicks_done} clicks.")
                return

            if fail_safe and fail_safe_triggered():
                self._on_finished("Fail-safe: cursor in corner, stopping.")
                return

            if self.stop_event.wait(interval):
                break

        self._on_finished(f"Stopped. Clicks performed: {clicks_done}.")

    def _on_finished(self, msg: str) -> None:
        self.root.after(0, self._finish_ui, msg)

    def _finish_ui(self, msg: str) -> None:
        self.status_var.set(msg)
        self.toggle_running(False)

    def toggle_running(self, running: bool) -> None:
        self.start_btn.config(state="disabled" if running else "normal")
        self.stop_btn.config(state="normal" if running else "disabled")

    def on_close(self) -> None:
        self.stop_event.set()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    AutoClickerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
