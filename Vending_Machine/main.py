"""Run the touchscreen vending application; simulation is the default."""
import argparse
from pathlib import Path
import sys
import signal

from config import DEFAULT_SETTINGS, load_settings
from database import Database
from dispenser import Dispenser, SimulatedBackend, GPIOBackend
from vision import DemoVision, PiVision


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--camera", action="store_true",
                       help="Real Pi Camera; simulated pumps; independent test database.")
    modes.add_argument("--hardware", action="store_true",
                       help="Enable real camera and GPIO pumps; requires calibrated settings.")
    parser.add_argument("--settings", type=Path, default=DEFAULT_SETTINGS)
    parser.add_argument("--data-dir", type=Path,
                        default=Path.home() / ".elabs-coffee",
                        help="Private directory; each mode uses a separate database.")
    parser.add_argument("--fullscreen", action="store_true")
    admin = parser.add_mutually_exclusive_group()
    admin.add_argument("--list-profiles", action="store_true")
    admin.add_argument("--delete-profile", type=int, metavar="ID")
    return parser.parse_args()


def main():
    args = parse_args()
    mode = "hardware" if args.hardware else "camera-test" if args.camera else "demo"
    settings = load_settings(args.settings)
    db = Database(args.data_dir / mode / "customers.sqlite3")
    if args.list_profiles:
        for profile, created in db.profiles():
            print(f"Profile {profile} | created {created} UTC")
        return
    if args.delete_profile is not None:
        print("Profile and history removed." if db.delete_profile(args.delete_profile)
              else "No such profile.")
        return

    if args.hardware and (args.settings.resolve() == DEFAULT_SETTINGS.resolve()
                          or not settings["hardware_calibrated"]):
        raise RuntimeError("Live pumps require a separate, verified settings file "
                           "with hardware_calibrated=true. Use demo first.")

    # Camera initialization errors never enable pumps.
    if args.hardware or args.camera:
        vision = PiVision(settings["recognition_threshold"])
    else:
        vision = DemoVision()
        db.seed_demo(settings["recipes"])

    import tkinter as tk
    from gui import CoffeeApp
    root = tk.Tk()
    dispenser = None
    app = None
    try:
        if args.hardware:
            dispenser = Dispenser(GPIOBackend(settings))
            banner = "LIVE PUMPS"
        else:
            dispenser = Dispenser(SimulatedBackend(), time_scale=0.25)
            banner = "CAMERA TEST / simulated pumps" if args.camera else "DEMO / no hardware"
        app = CoffeeApp(root, settings, db, vision, dispenser, banner, args.fullscreen)
        signal.signal(signal.SIGTERM, lambda *_: app.request_close())
        signal.signal(signal.SIGINT, lambda *_: app.request_close())
        root.mainloop()
    finally:
        if app is not None:
            app.cleanup()
        elif dispenser is not None:
            dispenser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Startup or application error: {exc}", file=sys.stderr)
        sys.exit(1)
