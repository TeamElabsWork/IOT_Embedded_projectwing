"""Tkinter touchscreen interface. All hardware work runs off the UI thread."""
import queue
import threading
import tkinter as tk
from tkinter import messagebox
import time
from concurrent.futures import ThreadPoolExecutor

from dispenser import DispenseStopped

BG = "#182321"
PANEL = "#263633"
WHITE = "#f8f5ef"
MUTED = "#bdccc6"
ACCENT = "#d9b57c"
DARK = "#172323"


class CoffeeApp:
    def __init__(self, root, settings, database, vision, dispenser, mode, fullscreen=False):
        self.root = root
        self.settings = settings
        self.db = database
        self.vision = vision
        self.dispenser = dispenser
        self.mode = mode
        self.profile = None
        self.selected = None
        self.busy = False
        self.closing = False
        self.cancel = threading.Event()
        self.messages = queue.Queue()
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.last_activity = time.monotonic()
        self.actions = []
        root.title("ELabs | Smart Coffee")
        root.geometry("900x540")
        root.minsize(800, 480)
        root.configure(bg=BG)
        root.attributes("-fullscreen", fullscreen)
        root.bind("<Escape>", lambda _: root.attributes("-fullscreen", False))
        root.bind_all("<Button-1>", self.touch, add="+")
        root.protocol("WM_DELETE_WINDOW", self.request_close)
        self.build()
        self.reset_session()
        root.after(75, self.poll)

    def touch(self, _event=None):
        self.last_activity = time.monotonic()

    def make_button(self, parent, text, action, accent=False, managed=True):
        button = tk.Button(
            parent, text=text, command=action, font=("TkDefaultFont", 14, "bold"),
            bg=ACCENT if accent else PANEL, fg=DARK if accent else WHITE,
            activebackground="#c4aa82", activeforeground=DARK, relief="flat",
            padx=12, pady=10, disabledforeground="#969d98"
        )
        if managed:
            self.actions.append(button)
        return button

    def build(self):
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill="x", padx=22, pady=(12, 4))
        tk.Label(top, text="ELabs  /  Smart Coffee", font=("TkDefaultFont", 22, "bold"),
                 bg=BG, fg=WHITE).pack(side="left")
        tk.Label(top, text=self.mode, font=("TkDefaultFont", 12, "bold"),
                 bg=BG, fg=ACCENT).pack(side="right")

        self.welcome = tk.StringVar()
        self.suggestion = tk.StringVar()
        self.status = tk.StringVar()
        self.selection = tk.StringVar()
        tk.Label(self.root, textvariable=self.welcome, font=("TkDefaultFont", 16),
                 bg=BG, fg=WHITE).pack(pady=(4, 2))
        tk.Label(self.root, textvariable=self.suggestion, font=("TkDefaultFont", 13),
                 bg=BG, fg=ACCENT, wraplength=760).pack(pady=(0, 8))

        identity = tk.Frame(self.root, bg=BG)
        identity.pack(fill="x", padx=22, pady=3)
        for text, fn in [("Recognize me", self.recognize),
                         ("Create profile", self.enroll),
                         ("Order as guest", self.reset_session)]:
            self.make_button(identity, text, fn).pack(side="left", expand=True, fill="x", padx=3)

        menu = tk.Frame(self.root, bg=BG)
        menu.pack(fill="both", expand=True, padx=22, pady=8)
        tk.Label(menu, text="Choose your coffee", bg=BG, fg=MUTED,
                 font=("TkDefaultFont", 12, "bold")).pack(anchor="w", padx=4)
        buttons = tk.Frame(menu, bg=BG)
        buttons.pack(fill="both", expand=True, pady=5)
        self.drink_buttons = {}
        for i, drink in enumerate(self.settings["recipes"]):
            row, col = divmod(i, 3)
            btn = self.make_button(buttons, drink, lambda d=drink: self.choose(d))
            btn.config(wraplength=195)
            btn.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)
            buttons.columnconfigure(col, weight=1, uniform="drinks")
            buttons.rowconfigure(row, weight=1)
            self.drink_buttons[drink] = btn

        tk.Label(self.root, textvariable=self.selection, bg=BG, fg=WHITE,
                 font=("TkDefaultFont", 14, "bold")).pack()
        controls = tk.Frame(self.root, bg=BG)
        controls.pack(fill="x", padx=22, pady=6)
        self.confirm = self.make_button(controls, "Confirm & dispense", self.order, accent=True)
        self.confirm.pack(side="left", fill="x", expand=True, padx=3)
        self.stop = self.make_button(controls, "STOP", self.cancel_operation, managed=False)
        self.stop.config(bg="#9e3838", fg=WHITE)
        self.stop.pack(side="left", padx=3)
        self.exit = self.make_button(controls, "Exit", self.request_close, managed=False)
        self.exit.pack(side="right", padx=3)
        tk.Label(self.root, textvariable=self.status, bg=BG, fg=MUTED,
                 font=("TkDefaultFont", 12), wraplength=760).pack(padx=18, pady=(2, 10))

    def controls(self):
        for btn in self.actions:
            btn.configure(state="disabled" if self.busy or self.closing else "normal")
        if self.selected is None or self.busy or self.closing:
            self.confirm.configure(state="disabled")
        self.stop.configure(state="normal" if self.busy and not self.closing else "disabled")

    def choose(self, beverage):
        if self.busy:
            return
        self.selected = beverage
        self.selection.set(f"Selected: {beverage}" if beverage else "No beverage selected")
        for name, btn in self.drink_buttons.items():
            btn.configure(bg=ACCENT if name == beverage else PANEL,
                          fg=DARK if name == beverage else WHITE)
        self.touch()
        self.controls()

    def reset_session(self, message="Ready. Select a beverage or use your profile."):
        if self.busy:
            return
        self.profile = None
        self.welcome.set("Welcome! How do you take your coffee?")
        self.suggestion.set("Facial recognition is optional. You may order as a guest.")
        self.choose(None)
        self.status.set(message)

    def apply_profile(self, profile, enrolled=False):
        if profile is None:
            self.reset_session("No reliable match. You can order as a guest.")
            return
        self.profile = profile
        self.welcome.set("Profile created." if enrolled else "Welcome back!")
        recommended = self.db.predict_order(profile, self.settings["recipes"])
        self.suggestion.set(f"Suggested for you: {recommended}" if recommended else
                            "No order history yet. Choose your first beverage.")
        self.choose(recommended)
        self.status.set("Choose or confirm your beverage. Nothing dispenses automatically.")

    def start_job(self, kind, fn):
        if self.busy or self.closing:
            return
        self.cancel.clear()
        self.busy = True
        self.controls()
        self.status.set("Starting...")

        def report(message):
            self.messages.put(("progress", message))

        def run():
            try:
                result = fn(self.cancel, report)
                self.messages.put(("done", kind, result, None))
            except Exception as exc:
                self.messages.put(("done", kind, None, exc))

        self.executor.submit(run)

    def recognize(self):
        if not messagebox.askyesno("Optional facial recognition",
            "Use the camera now to find a previously enrolled profile? "
            "You can also order without facial recognition.", parent=self.root):
            return
        self.reset_session()
        self.start_job("recognize", lambda cancel, report:
                       self.vision.recognize(self.db, cancel, report))

    def enroll(self):
        if not messagebox.askyesno("Consent to create a profile",
            "Store 15 cropped face images locally with an anonymous profile ID "
            "and save your completed orders for future suggestions? "
            "This is optional. Ask the operator to delete your profile using your ID. "
            "Stand alone in front of the camera. Continue?", parent=self.root):
            return
        self.reset_session()
        self.start_job("enroll", lambda cancel, report:
                       self.vision.enroll(self.db, cancel, report))

    def order(self):
        if self.busy or self.selected is None:
            return
        drink, profile = self.selected, self.profile
        if not messagebox.askyesno("Confirm order",
                                   f"Dispense {drink}? Place a cup first.",
                                   parent=self.root):
            self.touch()
            return

        def work(cancel, report):
            self.dispenser.dispense(self.settings["recipes"][drink], cancel, report)
            # The dispensing cycle is complete. Do not retry if history fails.
            try:
                self.db.record_order(profile, drink)
            except Exception:
                return f"{drink}: cycle completed, but order history was not saved."
            return f"{drink}: cycle completed. Thank you!"

        self.start_job("order", work)

    def cancel_operation(self):
        if self.busy:
            self.cancel.set()
            self.status.set("Stopping...")

    def finish(self, kind, result, error):
        self.busy = False
        if self.closing:
            return
        self.controls()
        if error:
            if isinstance(error, (InterruptedError, DispenseStopped)):
                self.reset_session(str(error) + " Start a new order.")
            else:
                self.reset_session(f"Operation failed: {error}")
            return
        if kind == "order":
            self.reset_session(result)
        elif self.cancel.is_set():
            if kind == "enroll" and result is not None:
                try:
                    self.db.delete_profile(result)
                    self.reset_session("Enrollment cancelled and profile removed.")
                except Exception:
                    self.reset_session(f"Ask the operator to remove profile {result}.")
            else:
                self.reset_session("Operation cancelled.")
        else:
            try:
                self.apply_profile(result, enrolled=(kind == "enroll"))
                if kind == "enroll" and result is not None:
                    messagebox.showinfo("Your profile ID",
                        f"Your anonymous profile ID is {result}. "
                        "Keep this number and use it to request deletion.",
                        parent=self.root)
                    self.touch()
            except Exception as exc:
                self.reset_session(f"Could not load preference: {exc}")

    def poll(self):
        while True:
            try:
                item = self.messages.get_nowait()
            except queue.Empty:
                break
            if item[0] == "progress":
                if not self.cancel.is_set():
                    self.status.set(item[1])
            else:
                self.finish(*item[1:])
        if self.closing and not self.busy:
            self.root.destroy()
            return
        if not self.busy and (self.profile is not None or self.selected is not None):
            if time.monotonic() - self.last_activity > 60:
                self.reset_session("Session expired. Start a new order.")
        self.root.after(75, self.poll)

    def request_close(self):
        self.closing = True
        self.cancel.set()
        self.controls()
        self.status.set("Closing safely. Waiting for active operation to stop...")

    def cleanup(self):
        self.cancel.set()
        self.executor.shutdown(wait=True, cancel_futures=True)
        self.dispenser.close()
