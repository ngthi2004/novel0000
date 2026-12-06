"""
focus_guard.py - Giám sát cửa sổ Windows (Win32 API) & Chế độ Ép buộc đạt mục tiêu khi bị phân tâm quá lâu.
"""

import ctypes
import os
import sys
import tkinter as tk
from tkinter import messagebox


def get_active_window_info() -> tuple[int | None, str]:
    """Trả về (pid, window_title) của cửa sổ đang active trên Windows."""
    if sys.platform != "win32":
        return os.getpid(), "NovelForge"
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None, ""
        length = user32.GetWindowTextLengthW(hwnd)
        buff = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buff, length + 1)
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value, buff.value
    except Exception:
        return None, ""


class FocusGuardController:
    def __init__(self, root: tk.Tk, storage, theme_getter, on_return_to_write):
        self.root = root
        self.storage = storage
        self.theme_getter = theme_getter
        self.on_return_to_write = on_return_to_write

        self.enabled = False
        self.strict_mode = True
        self.distracted_seconds = 0
        self.cooldown_seconds = 0
        self.modal_open = False
        self.our_pid = os.getpid()

        self.pomodoro_running = False
        self.pomodoro_remaining = 25 * 60
        self._tick_job = None

    def start(self):
        self.enabled = True
        self.distracted_seconds = 0
        self.cooldown_seconds = 0
        if self._tick_job is None:
            self._schedule_tick()

    def stop(self):
        self.enabled = False
        self.distracted_seconds = 0

    def start_pomodoro(self, minutes: int = 25):
        self.pomodoro_remaining = max(1, minutes) * 60
        self.pomodoro_running = True
        if not self.enabled:
            self.start()

    def _schedule_tick(self):
        self._tick_job = self.root.after(1000, self._tick)

    def _tick(self):
        self._tick_job = None
        if self.pomodoro_running and self.pomodoro_remaining > 0:
            self.pomodoro_remaining -= 1
            if self.pomodoro_remaining == 0:
                self.pomodoro_running = False
                self._show_pomodoro_done()

        if self.enabled and not self.modal_open:
            if self.cooldown_seconds > 0:
                self.cooldown_seconds -= 1
            else:
                pid, title = get_active_window_info()
                if pid is not None and pid != self.our_pid:
                    self.distracted_seconds += 1
                    threshold = int(self.storage.data.get("settings", {}).get("distraction_seconds", 45))
                    today_words = self.storage.get_today_words()
                    goal = int(self.storage.data.get("settings", {}).get("daily_word_goal", 500))
                    if self.distracted_seconds >= threshold and today_words < goal:
                        self._trigger_enforcement_modal(title or "Ứng dụng khác", goal - today_words)
                else:
                    self.distracted_seconds = 0

        if self.enabled or self.pomodoro_running:
            self._schedule_tick()

    def _show_pomodoro_done(self):
        t = self.theme_getter()
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self.root.attributes("-topmost", False)
        messagebox.showinfo(
            "Hoàn thành phiên Pomodoro!",
            "Bạn đã hoàn thành 1 phiên tập trung viết truyện! Hãy nghỉ ngơi 5 phút hoặc tiếp tục chặng mới.",
            parent=self.root,
        )

    def _trigger_enforcement_modal(self, foreign_app_title: str, remaining_words: int):
        self.modal_open = True
        t = self.theme_getter()

        modal = tk.Toplevel(self.root)
        modal.title("Cảnh báo Tập trung — NovelForge")
        modal.geometry("540x360")
        modal.configure(bg=t["bg"])
        modal.attributes("-topmost", True)
        modal.resizable(False, False)
        modal.protocol("WM_DELETE_WINDOW", lambda: None)  # Chặn đóng ngang ở chế độ ép buộc

        # Center on screen
        modal.update_idletasks()
        sw = modal.winfo_screenwidth()
        sh = modal.winfo_screenheight()
        modal.geometry(f"540x360+{(sw - 540) // 2}+{(sh - 360) // 2}")

        header = tk.Frame(modal, bg=t["danger"], pady=12, padx=16)
        header.pack(fill="x")
        tk.Label(
            header,
            text="⚠️ BẠN ĐANG BỊ PHÂN TÂM QUÁ LÂU!",
            font=("Segoe UI", 13, "bold"),
            bg=t["danger"],
            fg="#FFFFFF",
        ).pack(anchor="w")

        body = tk.Frame(modal, bg=t["bg"], padx=20, pady=16)
        body.pack(fill="both", expand=True)

        msg = (
            f"Bạn đã rời khỏi trang viết {self.distracted_seconds} giây\n"
            f"(Đang mở: {foreign_app_title[:60]})\n\n"
            f"Mục tiêu hôm nay còn {remaining_words} chữ nữa.\n"
            f"Bạn có tiếp tục muốn viết truyện không?"
        )
        tk.Label(
            body,
            text=msg,
            font=("Segoe UI", 11),
            bg=t["bg"],
            fg=t["fg"],
            justify="left",
            wraplength=490,
        ).pack(anchor="w", pady=(0, 12))

        strict = self.storage.data.get("settings", {}).get("strict_mode", True)
        commit_var = tk.StringVar()
        if strict:
            tk.Label(
                body,
                text="Chế độ Ép buộc đang BẬT. Nếu muốn xin nghỉ 5 phút, hãy gõ: Tôi sẽ quay lại viết",
                font=("Segoe UI", 9, "italic"),
                bg=t["bg"],
                fg=t["warning"],
            ).pack(anchor="w", pady=(0, 4))
            tk.Entry(
                body,
                textvariable=commit_var,
                bg=t["editor_bg"],
                fg=t["fg"],
                insertbackground=t["fg"],
            ).pack(fill="x", ipady=4, pady=(0, 10))

        def back_to_write():
            self.distracted_seconds = 0
            self.modal_open = False
            modal.destroy()
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
            self.on_return_to_write()

        def take_break():
            if strict and commit_var.get().strip().lower() != "tôi sẽ quay lại viết":
                messagebox.showwarning(
                    "Chế độ Ép buộc",
                    "Hãy gõ chính xác câu 'Tôi sẽ quay lại viết' để xin tạm nghỉ 5 phút, hoặc bấm quay lại viết ngay!",
                    parent=modal,
                )
                return
            self.distracted_seconds = 0
            self.cooldown_seconds = 300
            self.modal_open = False
            modal.destroy()

        def stop_session():
            self.enabled = False
            self.distracted_seconds = 0
            self.modal_open = False
            modal.destroy()

        btn_row = tk.Frame(body, bg=t["bg"])
        btn_row.pack(fill="x", pady=(6, 0))

        tk.Button(
            btn_row,
            text="Có, quay lại viết ngay!",
            command=back_to_write,
            bg=t["success"],
            fg="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
        ).pack(side="left")

        tk.Button(
            btn_row,
            text="Xin nghỉ 5 phút",
            command=take_break,
            bg=t["panel_bg"],
            fg=t["fg"],
            font=("Segoe UI", 9),
            relief="flat",
            padx=10,
            pady=8,
            cursor="hand2",
        ).pack(side="left", padx=8)

        tk.Button(
            btn_row,
            text="Dừng giám sát",
            command=stop_session,
            bg=t["sidebar_bg"],
            fg=t["fg_muted"],
            font=("Segoe UI", 9),
            relief="flat",
            padx=10,
            pady=8,
            cursor="hand2",
        ).pack(side="right")

        modal.grab_set()
        modal.focus_force()
