#!/usr/bin/env python3
"""FAUCUS - lock keyboard and mouse for a set time (Linux, evdev + Tk).

Run without arguments to open the GUI. The GUI starts this same file as a
root worker (via sudo) with --lock, so only one file is needed.
"""
import argparse
import json
import os
import subprocess
import sys
import time

CONFIG = os.path.expanduser("~/.config/faucus/config.json")
DEFAULTS = {
    "minutes": 60,
    "countdown": 10,
    "allowed_keys": ["KEY_SPACE", "KEY_LEFT", "KEY_RIGHT", "KEY_UP", "KEY_DOWN"],
    "exit_hold_seconds": 10,  # hold Left Ctrl + Left Alt + Esc this long to quit
}


# ---------------------------------------------------------------- worker (root)
def run_lock(minutes, key_names, hold):
    from select import select
    from evdev import InputDevice, UInput, ecodes as e, list_devices

    allowed = {getattr(e, n) for n in key_names if n.startswith("KEY_") and hasattr(e, n)}
    exit_keys = {e.KEY_LEFTCTRL, e.KEY_LEFTALT, e.KEY_ESC}

    devs = []
    for path in list_devices():
        try:
            devs.append(InputDevice(path))
        except OSError:
            pass

    def keys(d):
        return d.capabilities().get(e.EV_KEY, [])

    kbds = [d for d in devs if e.KEY_A in keys(d) and e.KEY_SPACE in keys(d)]
    mice = [d for d in devs if e.BTN_LEFT in keys(d) or e.BTN_TOUCH in keys(d)]
    if not kbds:
        sys.exit("No keyboard device found.")

    try:
        ui = UInput({e.EV_KEY: list(allowed | {e.KEY_UNKNOWN})}, name="faucus-virtual")
    except Exception as err:
        sys.exit(f"Could not create virtual keyboard ({err}). Try: sudo modprobe uinput")

    fds = {d.fd: d for d in kbds + mice}
    down, hold_start, code = set(), None, 0
    time.sleep(1)  # let the key used to launch this release first
    end = time.monotonic() + minutes * 60
    try:
        for d in fds.values():
            d.grab()
        while time.monotonic() < end and fds:
            ready, _, _ = select(list(fds), [], [], 0.2)
            for fd in ready:
                d = fds[fd]
                try:
                    events = list(d.read())
                except OSError:  # device unplugged
                    fds.pop(fd, None)
                    continue
                if d not in kbds:
                    continue  # mouse / touchpad: swallow everything
                for ev in events:
                    if ev.type != e.EV_KEY:
                        continue
                    if ev.value in (1, 2):
                        down.add(ev.code)
                    else:
                        down.discard(ev.code)
                    if exit_keys <= down:
                        if hold_start is None:
                            hold_start = time.monotonic()
                    else:
                        hold_start = None
                    if ev.code in allowed:
                        ui.write_event(ev)
                        ui.syn()
            if hold_start is not None and time.monotonic() - hold_start >= hold:
                code = 3  # emergency exit
                break
    except OSError as err:
        print(f"Input error: {err}", file=sys.stderr)
        code = 1
    finally:
        for d in fds.values():
            try:
                d.ungrab()
            except Exception:
                pass
        ui.close()
    sys.exit(code)


# ---------------------------------------------------------------------- config
def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG) as f:
            cfg.update(json.load(f))
    except FileNotFoundError:
        try:
            os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
            with open(CONFIG, "w") as f:
                json.dump(DEFAULTS, f, indent=2)
        except OSError:
            pass
    except (OSError, ValueError):
        pass
    return cfg


# ------------------------------------------------------------------------- GUI
def run_gui():
    import tkinter as tk
    from tkinter import messagebox, simpledialog

    cfg = load_config()
    root = tk.Tk(className="faucus")
    here = os.path.dirname(os.path.abspath(__file__))
    for icon in ("/usr/share/icons/hicolor/256x256/apps/faucus.png", os.path.join(here, "faucus.png")):
        if os.path.exists(icon):
            try:
                root._icon = tk.PhotoImage(file=icon)  # keep a reference
                root.iconphoto(True, root._icon)
            except tk.TclError:
                pass
            break
    root.title("FAUCUS")
    root.resizable(False, False)
    pad = {"padx": 12, "pady": 6}

    tk.Label(root, text="FAUCUS", font=("sans-serif", 18, "bold")).grid(
        row=0, column=0, columnspan=2, pady=(14, 4))
    tk.Label(root, text="Minutes to lock:").grid(row=1, column=0, sticky="e", **pad)
    mins_var = tk.StringVar(value=str(cfg["minutes"]))
    tk.Spinbox(root, from_=1, to=480, textvariable=mins_var, width=6).grid(row=1, column=1, sticky="w", **pad)
    tk.Label(root, text="Countdown (seconds):").grid(row=2, column=0, sticky="e", **pad)
    cd_var = tk.StringVar(value=str(cfg["countdown"]))
    tk.Spinbox(root, from_=3, to=120, textvariable=cd_var, width=6).grid(row=2, column=1, sticky="w", **pad)

    allowed_txt = ", ".join(k.replace("KEY_", "").title() for k in cfg["allowed_keys"])
    tk.Label(root, justify="left", fg="#555", wraplength=300,
             text=f"Allowed keys: {allowed_txt}\nMouse is fully blocked.\n"
                  f"Emergency exit: hold Left Ctrl + Left Alt + Esc for "
                  f"{cfg['exit_hold_seconds']} s.").grid(row=3, column=0, columnspan=2, **pad)

    state = {}

    def countdown(n, done):
        win = tk.Toplevel(root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg="#111111")
        w, h = 420, 340
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")
        num = tk.Label(win, text=str(n), font=("sans-serif", 180, "bold"), fg="white", bg="#111111")
        num.pack(expand=True)
        tk.Label(win, text="FAUCUS starting - open your window now", font=("sans-serif", 14),
                 fg="#aaaaaa", bg="#111111").pack(pady=(0, 20))

        def tick(i):
            if i <= 0:
                win.destroy()
                done()
                return
            num.config(text=str(i))
            win.after(1000, tick, i - 1)
        tick(n)

    def launch(mins, pw):
        cmd = ["sudo", "-S", "-p", "", "-k", sys.executable, os.path.abspath(__file__),
               "--lock", str(mins), "--allow", ",".join(cfg["allowed_keys"]),
               "--hold", str(cfg["exit_hold_seconds"])]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        proc.stdin.write(pw + "\n")
        proc.stdin.flush()
        proc.stdin.close()
        end = time.monotonic() + mins * 60

        timer = tk.Toplevel(root)
        timer.overrideredirect(True)
        timer.attributes("-topmost", True)
        timer.attributes("-alpha", 0.85)
        timer.configure(bg="#111111")
        lbl = tk.Label(timer, font=("monospace", 16, "bold"), fg="white", bg="#111111", padx=12, pady=6)
        lbl.pack()
        timer.geometry(f"+{timer.winfo_screenwidth() - 170}+10")

        def update():
            if proc.poll() is not None:
                timer.destroy()
                err = (proc.stderr.read() or "").strip()
                root.deiconify()
                if proc.returncode == 0:
                    messagebox.showinfo("FAUCUS", "Session complete. Well done!")
                elif proc.returncode == 3:
                    messagebox.showinfo("FAUCUS", "Session ended by emergency exit.")
                else:
                    messagebox.showerror("FAUCUS", err or f"Lock failed (code {proc.returncode}).")
                return
            rem = max(0, int(end - time.monotonic()))
            lbl.config(text=f"Focus {rem // 60:02d}:{rem % 60:02d}")
            root.after(500, update)
        update()

    def start():
        try:
            mins = float(mins_var.get())
            cd = int(cd_var.get())
        except ValueError:
            messagebox.showerror("FAUCUS", "Enter numbers for minutes and countdown.")
            return
        if not 0.5 <= mins <= 480 or not 3 <= cd <= 120:
            messagebox.showerror("FAUCUS", "Minutes: 0.5-480. Countdown: 3-120 seconds.")
            return
        pw = simpledialog.askstring("FAUCUS", "sudo password (needed to lock input):",
                                    show="*", parent=root)
        if not pw:
            return
        check = subprocess.run(["sudo", "-S", "-p", "", "-k", "true"], input=pw + "\n",
                               text=True, capture_output=True)
        if check.returncode != 0:
            messagebox.showerror("FAUCUS", "Wrong sudo password.")
            return
        root.withdraw()
        countdown(cd, lambda: launch(mins, pw))

    tk.Button(root, text="Start focus", font=("sans-serif", 12, "bold"), command=start).grid(
        row=4, column=0, columnspan=2, pady=(6, 16), ipadx=16, ipady=4)
    root.mainloop()


# ------------------------------------------------------------------------ main
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock", type=float, help="(internal) lock for N minutes, needs root")
    ap.add_argument("--allow", default="")
    ap.add_argument("--hold", type=float, default=10)
    args = ap.parse_args()
    if args.lock is not None:
        if os.geteuid() != 0:
            sys.exit("--lock needs root. Start the app without arguments instead.")
        run_lock(args.lock, [k for k in args.allow.split(",") if k], args.hold)
    else:
        run_gui()
