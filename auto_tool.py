# -*- coding: utf-8 -*-
"""
Auto Tool - Auto Click & Auto Key Press (+ Multi)
Giao diện tiếng Việt, dễ sử dụng.

Phím tắt toàn cục (dùng được cả khi cửa sổ không được focus):
    F6  : Bật/Tắt Auto Click
    F7  : Bật/Tắt Auto Key (nhấn phím tự động)
    F8  : Bật/Tắt Multi (chạy nhiều nhiệm vụ song song)
    Esc : Dừng tất cả

Chạy: python3 auto_tool.py
"""

import threading
import time
import random
import tkinter as tk
from tkinter import ttk, messagebox

from pynput.mouse import Controller as MouseController, Button
from pynput.keyboard import Controller as KeyboardController, Key, KeyCode
from pynput import keyboard as kb_listener


# ---------------------------------------------------------------------------
# Bộ điều khiển chuột / bàn phím
# ---------------------------------------------------------------------------
mouse = MouseController()
keyboard = KeyboardController()

# Ánh xạ tên phím đặc biệt -> pynput Key
SPECIAL_KEYS = {
    "space": Key.space, "enter": Key.enter, "return": Key.enter,
    "tab": Key.tab, "esc": Key.esc, "escape": Key.esc,
    "backspace": Key.backspace, "delete": Key.delete, "del": Key.delete,
    "up": Key.up, "down": Key.down, "left": Key.left, "right": Key.right,
    "home": Key.home, "end": Key.end, "pageup": Key.page_up, "pagedown": Key.page_down,
    "shift": Key.shift, "ctrl": Key.ctrl, "alt": Key.alt, "cmd": Key.cmd,
    "f1": Key.f1, "f2": Key.f2, "f3": Key.f3, "f4": Key.f4, "f5": Key.f5,
    "f6": Key.f6, "f7": Key.f7, "f8": Key.f8, "f9": Key.f9, "f10": Key.f10,
    "f11": Key.f11, "f12": Key.f12,
}

BUTTON_MAP = {"Trái": Button.left, "Phải": Button.right, "Giữa": Button.middle}


def parse_keys(raw: str):
    """Chuyển chuỗi phím thành danh sách phím pynput.

    Chấp nhận:
        "abcde"        -> [a, b, c, d, e]
        "a,b,c,d,e"    -> [a, b, c, d, e]
        "space,enter"  -> [space, enter]
        "a b c"        -> [a, b, c]
    """
    raw = raw.strip()
    if not raw:
        return []

    if "," in raw or " " in raw:
        tokens = [t.strip() for t in raw.replace(",", " ").split() if t.strip()]
    else:
        tokens = list(raw)

    keys = []
    for tok in tokens:
        low = tok.lower()
        if low in SPECIAL_KEYS:
            keys.append(SPECIAL_KEYS[low])
        elif len(tok) == 1:
            keys.append(tok)
        else:
            keys.append(tok[0])
    return keys


def press_key(k):
    """Nhấn (press + release) một phím."""
    try:
        keyboard.press(k)
        time.sleep(0.01)
        keyboard.release(k)
    except Exception:
        pass


def interruptible_sleep(seconds, stop_event):
    """Ngủ nhưng tỉnh dậy ngay khi stop_event bị clear."""
    slept = 0.0
    while slept < seconds and stop_event.is_set():
        step = min(0.05, seconds - slept)
        time.sleep(step)
        slept += step


# ---------------------------------------------------------------------------
# Ứng dụng chính
# ---------------------------------------------------------------------------
class AutoToolApp:
    def __init__(self, root):
        self.root = root
        root.title("Auto Tool - Auto Click & Auto Key")
        root.geometry("520x700")
        root.minsize(520, 640)

        # Trạng thái các luồng
        self.click_running = threading.Event()
        self.key_running = threading.Event()
        self.multi_running = threading.Event()
        self.click_thread = None
        self.key_thread = None
        self.multi_threads = []

        # Danh sách nhiệm vụ multi: {iid: job_dict}
        self.jobs = {}

        self._build_ui()
        self._start_hotkeys()

        root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------------------------- Giao diện ----------------------------
    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        header = tk.Label(self.root, text="⚡ AUTO TOOL",
                          font=("Helvetica", 18, "bold"), fg="#2c7be5")
        header.pack(pady=(12, 2))
        tk.Label(self.root,
                 text="F6: Click  •  F7: Key  •  F8: Multi  •  Esc: Dừng tất cả",
                 font=("Helvetica", 10), fg="#666").pack(pady=(0, 8))

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=12, pady=4)

        self.tab_click = ttk.Frame(nb)
        self.tab_key = ttk.Frame(nb)
        self.tab_multi = ttk.Frame(nb)
        nb.add(self.tab_click, text="  🖱  Auto Click  ")
        nb.add(self.tab_key, text="  ⌨  Auto Key  ")
        nb.add(self.tab_multi, text="  🎯  Multi  ")

        self._build_click_tab()
        self._build_key_tab()
        self._build_multi_tab()

        # Thanh trạng thái
        self.status_var = tk.StringVar(value="● Sẵn sàng")
        self.status_lbl = tk.Label(self.root, textvariable=self.status_var,
                                    font=("Helvetica", 11, "bold"),
                                    fg="#00a86b", anchor="w")
        self.status_lbl.pack(fill="x", padx=14, pady=(2, 10))

    def _build_click_tab(self):
        f = self.tab_click
        pad = {"padx": 10, "pady": 5}

        box = ttk.LabelFrame(f, text="Khoảng thời gian giữa mỗi lần click")
        box.pack(fill="x", **pad)
        row = ttk.Frame(box); row.pack(pady=6)
        self.c_min = tk.StringVar(value="0")
        self.c_sec = tk.StringVar(value="0")
        self.c_ms = tk.StringVar(value="100")
        for label, var in [("Phút", self.c_min), ("Giây", self.c_sec), ("Mili-giây", self.c_ms)]:
            col = ttk.Frame(row); col.pack(side="left", padx=8)
            ttk.Label(col, text=label).pack()
            ttk.Entry(col, textvariable=var, width=7, justify="center").pack()

        box2 = ttk.LabelFrame(f, text="Tùy chọn click")
        box2.pack(fill="x", **pad)
        r1 = ttk.Frame(box2); r1.pack(fill="x", pady=4, padx=6)
        ttk.Label(r1, text="Nút chuột:").pack(side="left")
        self.c_button = tk.StringVar(value="Trái")
        ttk.Combobox(r1, textvariable=self.c_button, width=8, state="readonly",
                     values=["Trái", "Phải", "Giữa"]).pack(side="left", padx=6)
        ttk.Label(r1, text="Kiểu:").pack(side="left", padx=(12, 0))
        self.c_type = tk.StringVar(value="Đơn")
        ttk.Combobox(r1, textvariable=self.c_type, width=8, state="readonly",
                     values=["Đơn", "Đúp"]).pack(side="left", padx=6)

        box3 = ttk.LabelFrame(f, text="Số lần lặp")
        box3.pack(fill="x", **pad)
        self.c_repeat_mode = tk.StringVar(value="infinite")
        r3 = ttk.Frame(box3); r3.pack(fill="x", pady=4, padx=6)
        ttk.Radiobutton(r3, text="Vô hạn", variable=self.c_repeat_mode,
                        value="infinite").pack(side="left")
        ttk.Radiobutton(r3, text="Số lần:", variable=self.c_repeat_mode,
                        value="count").pack(side="left", padx=(12, 4))
        self.c_count = tk.StringVar(value="10")
        ttk.Entry(r3, textvariable=self.c_count, width=8).pack(side="left")

        box4 = ttk.LabelFrame(f, text="Vị trí click")
        box4.pack(fill="x", **pad)
        self.c_pos_mode = tk.StringVar(value="current")
        r4 = ttk.Frame(box4); r4.pack(fill="x", pady=4, padx=6)
        ttk.Radiobutton(r4, text="Tại con trỏ chuột", variable=self.c_pos_mode,
                        value="current").pack(side="left")
        ttk.Radiobutton(r4, text="Cố định:", variable=self.c_pos_mode,
                        value="fixed").pack(side="left", padx=(12, 4))
        self.c_x = tk.StringVar(value="0")
        self.c_y = tk.StringVar(value="0")
        ttk.Label(r4, text="X").pack(side="left")
        ttk.Entry(r4, textvariable=self.c_x, width=6).pack(side="left", padx=2)
        ttk.Label(r4, text="Y").pack(side="left")
        ttk.Entry(r4, textvariable=self.c_y, width=6).pack(side="left", padx=2)
        ttk.Button(box4, text="📍 Lấy vị trí chuột (sau 3 giây)",
                   command=lambda: self.grab_position(
                       self.c_x, self.c_y,
                       lambda: self.c_pos_mode.set("fixed"))).pack(pady=(2, 6))

        ctrl = ttk.Frame(f); ctrl.pack(pady=8)
        self.c_start_btn = tk.Button(ctrl, text="▶ Bắt đầu (F6)",
                                     bg="#00a86b", fg="white",
                                     font=("Helvetica", 12, "bold"),
                                     width=14, command=self.toggle_click,
                                     activebackground="#008f5b")
        self.c_start_btn.pack(side="left", padx=6)

    def _build_key_tab(self):
        f = self.tab_key
        pad = {"padx": 10, "pady": 5}

        box = ttk.LabelFrame(f, text="Phím cần nhấn")
        box.pack(fill="x", **pad)
        ttk.Label(box, text='Ví dụ: "abcde"  hoặc  "a,b,c,d,e"  hoặc  "space,enter"',
                  foreground="#666").pack(anchor="w", padx=8, pady=(4, 0))
        self.k_keys = tk.StringVar(value="abcde")
        ttk.Entry(box, textvariable=self.k_keys, font=("Helvetica", 13)).pack(
            fill="x", padx=8, pady=8)

        box2 = ttk.LabelFrame(f, text="Chế độ nhấn")
        box2.pack(fill="x", **pad)
        self.k_mode = tk.StringVar(value="sequence")
        for text, val, desc in [
            ("Tuần tự", "sequence", "a → b → c → d → e → a ..."),
            ("Ngẫu nhiên", "random", "chọn ngẫu nhiên trong danh sách"),
            ("Đồng thời", "all", "nhấn tất cả phím mỗi nhịp"),
        ]:
            r = ttk.Frame(box2); r.pack(fill="x", padx=6, pady=1)
            ttk.Radiobutton(r, text=text, variable=self.k_mode, value=val,
                            width=12).pack(side="left")
            ttk.Label(r, text=desc, foreground="#888").pack(side="left")

        box3 = ttk.LabelFrame(f, text="Khoảng thời gian giữa mỗi lần nhấn")
        box3.pack(fill="x", **pad)
        row = ttk.Frame(box3); row.pack(pady=6)
        self.k_sec = tk.StringVar(value="0")
        self.k_ms = tk.StringVar(value="500")
        for label, var in [("Giây", self.k_sec), ("Mili-giây", self.k_ms)]:
            col = ttk.Frame(row); col.pack(side="left", padx=10)
            ttk.Label(col, text=label).pack()
            ttk.Entry(col, textvariable=var, width=8, justify="center").pack()

        box4 = ttk.LabelFrame(f, text="Số lần lặp")
        box4.pack(fill="x", **pad)
        self.k_repeat_mode = tk.StringVar(value="infinite")
        r4 = ttk.Frame(box4); r4.pack(fill="x", pady=4, padx=6)
        ttk.Radiobutton(r4, text="Vô hạn", variable=self.k_repeat_mode,
                        value="infinite").pack(side="left")
        ttk.Radiobutton(r4, text="Số lần:", variable=self.k_repeat_mode,
                        value="count").pack(side="left", padx=(12, 4))
        self.k_count = tk.StringVar(value="50")
        ttk.Entry(r4, textvariable=self.k_count, width=8).pack(side="left")

        ctrl = ttk.Frame(f); ctrl.pack(pady=10)
        self.k_start_btn = tk.Button(ctrl, text="▶ Bắt đầu (F7)",
                                     bg="#00a86b", fg="white",
                                     font=("Helvetica", 12, "bold"),
                                     width=14, command=self.toggle_key,
                                     activebackground="#008f5b")
        self.k_start_btn.pack(side="left", padx=6)

    def _build_multi_tab(self):
        f = self.tab_multi
        pad = {"padx": 10, "pady": 4}

        tk.Label(f, text="Chạy nhiều nhiệm vụ SONG SONG, mỗi nhiệm vụ có chu kỳ riêng.",
                 fg="#666", font=("Helvetica", 10)).pack(pady=(6, 0))
        tk.Label(f, text="VD: điểm A click mỗi 0.1s  •  điểm B click mỗi 30s  •  phím R mỗi 5s",
                 fg="#888", font=("Helvetica", 9)).pack(pady=(0, 4))

        # --- Danh sách nhiệm vụ ---
        listbox = ttk.LabelFrame(f, text="Danh sách nhiệm vụ (nhấp đúp để Bật/Tắt)")
        listbox.pack(fill="both", expand=True, **pad)
        cols = ("on", "type", "target", "act", "interval")
        self.tree = ttk.Treeview(listbox, columns=cols, show="headings", height=6)
        for c, txt, w in [("on", "Bật", 40), ("type", "Loại", 55),
                          ("target", "Mục tiêu", 130), ("act", "Chi tiết", 110),
                          ("interval", "Chu kỳ", 70)]:
            self.tree.heading(c, text=txt)
            self.tree.column(c, width=w, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=6, pady=6, side="left")
        sb = ttk.Scrollbar(listbox, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<Double-1>", self._toggle_job)

        rm = ttk.Frame(f); rm.pack(fill="x", padx=10)
        ttk.Button(rm, text="🗑 Xóa nhiệm vụ đang chọn",
                   command=self._remove_job).pack(side="left")
        ttk.Button(rm, text="Xóa tất cả",
                   command=self._clear_jobs).pack(side="left", padx=6)

        # --- Form thêm điểm click ---
        addc = ttk.LabelFrame(f, text="➕ Thêm điểm CLICK")
        addc.pack(fill="x", **pad)
        r = ttk.Frame(addc); r.pack(fill="x", padx=6, pady=5)
        self.m_x = tk.StringVar(value="0")
        self.m_y = tk.StringVar(value="0")
        ttk.Label(r, text="X").pack(side="left")
        ttk.Entry(r, textvariable=self.m_x, width=6).pack(side="left", padx=2)
        ttk.Label(r, text="Y").pack(side="left")
        ttk.Entry(r, textvariable=self.m_y, width=6).pack(side="left", padx=2)
        ttk.Button(r, text="📍 Bắt (3s)",
                   command=lambda: self.grab_position(self.m_x, self.m_y)).pack(side="left", padx=4)
        self.m_button = tk.StringVar(value="Trái")
        ttk.Combobox(r, textvariable=self.m_button, width=6, state="readonly",
                     values=["Trái", "Phải", "Giữa"]).pack(side="left", padx=2)
        self.m_double = tk.BooleanVar(value=False)
        ttk.Checkbutton(r, text="Đúp", variable=self.m_double).pack(side="left")
        r2 = ttk.Frame(addc); r2.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Label(r2, text="Chu kỳ (giây):").pack(side="left")
        self.m_click_interval = tk.StringVar(value="1.0")
        ttk.Entry(r2, textvariable=self.m_click_interval, width=8).pack(side="left", padx=4)
        ttk.Button(r2, text="Thêm điểm click ➕",
                   command=self._add_click_job).pack(side="right")

        # --- Form thêm phím ---
        addk = ttk.LabelFrame(f, text="➕ Thêm PHÍM")
        addk.pack(fill="x", **pad)
        r3 = ttk.Frame(addk); r3.pack(fill="x", padx=6, pady=5)
        ttk.Label(r3, text="Phím:").pack(side="left")
        self.m_keys = tk.StringVar(value="r")
        ttk.Entry(r3, textvariable=self.m_keys, width=14).pack(side="left", padx=4)
        ttk.Label(r3, text="Chu kỳ (giây):").pack(side="left")
        self.m_key_interval = tk.StringVar(value="5.0")
        ttk.Entry(r3, textvariable=self.m_key_interval, width=8).pack(side="left", padx=4)
        ttk.Button(r3, text="Thêm phím ➕",
                   command=self._add_key_job).pack(side="right")

        # --- Nút chạy ---
        ctrl = ttk.Frame(f); ctrl.pack(pady=8)
        self.m_start_btn = tk.Button(ctrl, text="▶ Chạy tất cả (F8)",
                                     bg="#00a86b", fg="white",
                                     font=("Helvetica", 12, "bold"),
                                     width=18, command=self.toggle_multi,
                                     activebackground="#008f5b")
        self.m_start_btn.pack()

    # ---------------------------- Tiện ích ----------------------------
    def _num(self, var, default=0.0):
        try:
            return float(var.get())
        except (ValueError, tk.TclError):
            return default

    def _int(self, var, default=0):
        try:
            return int(float(var.get()))
        except (ValueError, tk.TclError):
            return default

    def set_status(self, text, color="#00a86b"):
        self.status_var.set(text)
        self.status_lbl.config(fg=color)

    def grab_position(self, xvar, yvar, on_done=None):
        """Đếm ngược 3 giây rồi ghi vị trí chuột vào xvar/yvar."""
        def countdown(n):
            if n > 0:
                self.set_status(f"⏳ Di chuột tới vị trí đích... {n}", "#e67e22")
                self.root.after(1000, countdown, n - 1)
            else:
                x, y = mouse.position
                xvar.set(str(int(x)))
                yvar.set(str(int(y)))
                if on_done:
                    on_done()
                self.set_status(f"📍 Đã lấy vị trí ({int(x)}, {int(y)})", "#2c7be5")
        countdown(3)

    # ---------------------------- Auto Click ----------------------------
    def click_interval(self):
        return self._num(self.c_min) * 60 + self._num(self.c_sec) + self._num(self.c_ms) / 1000.0

    def toggle_click(self):
        self.stop_click() if self.click_running.is_set() else self.start_click()

    def start_click(self):
        if self.click_running.is_set():
            return
        interval = max(self.click_interval(), 0.001)
        button = BUTTON_MAP[self.c_button.get()]
        clicks = 2 if self.c_type.get() == "Đúp" else 1
        infinite = self.c_repeat_mode.get() == "infinite"
        total = self._int(self.c_count, 1)
        fixed = self.c_pos_mode.get() == "fixed"
        pos = (self._int(self.c_x), self._int(self.c_y)) if fixed else None

        self.click_running.set()
        self.c_start_btn.config(text="■ Dừng (F6)", bg="#e74c3c", activebackground="#c0392b")
        self.set_status("🖱 Auto Click đang chạy...", "#e74c3c")

        def worker():
            count = 0
            while self.click_running.is_set():
                if pos is not None:
                    mouse.position = pos
                mouse.click(button, clicks)
                count += 1
                if not infinite and count >= total:
                    break
                interruptible_sleep(interval, self.click_running)
            self.click_running.clear()
            self.root.after(0, self._reset_click_btn)

        self.click_thread = threading.Thread(target=worker, daemon=True)
        self.click_thread.start()

    def stop_click(self):
        self.click_running.clear()
        self._reset_click_btn()

    def _reset_click_btn(self):
        self.c_start_btn.config(text="▶ Bắt đầu (F6)", bg="#00a86b", activebackground="#008f5b")
        self._maybe_ready()

    # ---------------------------- Auto Key ----------------------------
    def key_interval(self):
        return self._num(self.k_sec) + self._num(self.k_ms) / 1000.0

    def toggle_key(self):
        self.stop_key() if self.key_running.is_set() else self.start_key()

    def start_key(self):
        if self.key_running.is_set():
            return
        keys = parse_keys(self.k_keys.get())
        if not keys:
            messagebox.showwarning("Thiếu phím", "Vui lòng nhập ít nhất một phím.")
            return
        interval = max(self.key_interval(), 0.001)
        mode = self.k_mode.get()
        infinite = self.k_repeat_mode.get() == "infinite"
        total = self._int(self.k_count, 1)

        self.key_running.set()
        self.k_start_btn.config(text="■ Dừng (F7)", bg="#e74c3c", activebackground="#c0392b")
        self.set_status("⌨ Auto Key đang chạy...", "#e74c3c")

        def worker():
            count = 0
            idx = 0
            while self.key_running.is_set():
                if mode == "sequence":
                    press_key(keys[idx % len(keys)]); idx += 1
                elif mode == "random":
                    press_key(random.choice(keys))
                else:
                    for k in keys:
                        if not self.key_running.is_set():
                            break
                        press_key(k)
                count += 1
                if not infinite and count >= total:
                    break
                interruptible_sleep(interval, self.key_running)
            self.key_running.clear()
            self.root.after(0, self._reset_key_btn)

        self.key_thread = threading.Thread(target=worker, daemon=True)
        self.key_thread.start()

    def stop_key(self):
        self.key_running.clear()
        self._reset_key_btn()

    def _reset_key_btn(self):
        self.k_start_btn.config(text="▶ Bắt đầu (F7)", bg="#00a86b", activebackground="#008f5b")
        self._maybe_ready()

    # ---------------------------- Multi ----------------------------
    def _refresh_row(self, iid):
        job = self.jobs[iid]
        on = "✅" if job["enabled"] else "⬜"
        if job["type"] == "click":
            target = f"({job['pos'][0]}, {job['pos'][1]})"
            act = f"{job['button_name']}/{'Đúp' if job['double'] else 'Đơn'}"
        else:
            target = job["keys_raw"]
            act = "phím"
        self.tree.item(iid, values=(on, "Click" if job["type"] == "click" else "Phím",
                                    target, act, f"{job['interval']:g}s"))

    def _add_click_job(self):
        interval = self._num(self.m_click_interval, 1.0)
        if interval <= 0:
            interval = 0.001
        job = {
            "type": "click", "enabled": True, "interval": interval,
            "pos": (self._int(self.m_x), self._int(self.m_y)),
            "button": BUTTON_MAP[self.m_button.get()],
            "button_name": self.m_button.get(),
            "double": self.m_double.get(),
        }
        iid = self.tree.insert("", "end")
        self.jobs[iid] = job
        self._refresh_row(iid)
        self.set_status(f"➕ Đã thêm điểm click {job['pos']} mỗi {interval:g}s", "#2c7be5")

    def _add_key_job(self):
        keys = parse_keys(self.m_keys.get())
        if not keys:
            messagebox.showwarning("Thiếu phím", "Vui lòng nhập phím cho nhiệm vụ.")
            return
        interval = self._num(self.m_key_interval, 5.0)
        if interval <= 0:
            interval = 0.001
        job = {
            "type": "key", "enabled": True, "interval": interval,
            "keys": keys, "keys_raw": self.m_keys.get().strip(),
        }
        iid = self.tree.insert("", "end")
        self.jobs[iid] = job
        self._refresh_row(iid)
        self.set_status(f"➕ Đã thêm phím '{job['keys_raw']}' mỗi {interval:g}s", "#2c7be5")

    def _toggle_job(self, event):
        iid = self.tree.identify_row(event.y)
        if iid and iid in self.jobs:
            self.jobs[iid]["enabled"] = not self.jobs[iid]["enabled"]
            self._refresh_row(iid)

    def _remove_job(self):
        for iid in self.tree.selection():
            self.tree.delete(iid)
            self.jobs.pop(iid, None)

    def _clear_jobs(self):
        if self.multi_running.is_set():
            return
        for iid in list(self.jobs):
            self.tree.delete(iid)
        self.jobs.clear()

    def toggle_multi(self):
        self.stop_multi() if self.multi_running.is_set() else self.start_multi()

    def start_multi(self):
        if self.multi_running.is_set():
            return
        active = [j for j in self.jobs.values() if j["enabled"]]
        if not active:
            messagebox.showwarning("Chưa có nhiệm vụ",
                                   "Hãy thêm ít nhất 1 nhiệm vụ (và bật ✅) trước khi chạy.")
            return

        self.multi_running.set()
        self.multi_threads = []
        self.m_start_btn.config(text="■ Dừng tất cả (F8)", bg="#e74c3c", activebackground="#c0392b")
        self.set_status(f"🎯 Multi đang chạy {len(active)} nhiệm vụ song song...", "#e74c3c")

        for job in active:
            t = threading.Thread(target=self._multi_worker, args=(job,), daemon=True)
            t.start()
            self.multi_threads.append(t)

    def _multi_worker(self, job):
        idx = 0
        while self.multi_running.is_set():
            if job["type"] == "click":
                mouse.position = job["pos"]
                mouse.click(job["button"], 2 if job["double"] else 1)
            else:
                keys = job["keys"]
                press_key(keys[idx % len(keys)]); idx += 1
            interruptible_sleep(job["interval"], self.multi_running)

    def stop_multi(self):
        self.multi_running.clear()
        self._reset_multi_btn()

    def _reset_multi_btn(self):
        self.m_start_btn.config(text="▶ Chạy tất cả (F8)", bg="#00a86b", activebackground="#008f5b")
        self._maybe_ready()

    # ---------------------------- Chung ----------------------------
    def _maybe_ready(self):
        if not (self.click_running.is_set() or self.key_running.is_set()
                or self.multi_running.is_set()):
            self.set_status("● Sẵn sàng", "#00a86b")

    # ---------------------------- Phím tắt toàn cục ----------------------------
    def _start_hotkeys(self):
        def on_press(key):
            try:
                if key == Key.f6:
                    self.root.after(0, self.toggle_click)
                elif key == Key.f7:
                    self.root.after(0, self.toggle_key)
                elif key == Key.f8:
                    self.root.after(0, self.toggle_multi)
                elif key == Key.esc:
                    self.root.after(0, self.stop_all)
            except Exception:
                pass

        self.listener = kb_listener.Listener(on_press=on_press)
        self.listener.daemon = True
        self.listener.start()

    def stop_all(self):
        self.stop_click()
        self.stop_key()
        self.stop_multi()
        self.set_status("● Đã dừng tất cả", "#00a86b")

    def on_close(self):
        self.stop_all()
        try:
            self.listener.stop()
        except Exception:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    AutoToolApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
