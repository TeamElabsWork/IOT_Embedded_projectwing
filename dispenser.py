"""Low-voltage pump control. Not a safety-certified control system."""
from threading import Lock
import time
from config import PUMPS, validate_recipe


class DispenseStopped(Exception):
    pass


class SimulatedBackend:
    def __init__(self):
        self.active = set()
        self.available = True
        self.events = []

    def ready(self):
        return self.available

    def on(self, name):
        self.active.add(name)
        self.events.append(("on", name))

    def off(self, name):
        self.active.discard(name)
        self.events.append(("off", name))

    def close(self):
        self.active.clear()


class GPIOBackend:
    """BCM active-high driver signals; interlock inputs grounded when safe."""
    def __init__(self, settings):
        from gpiozero import OutputDevice, Button
        self.outputs = {}
        self.inputs = []
        try:
            for name, pin in settings["pump_pins"].items():
                self.outputs[name] = OutputDevice(pin, active_high=True, initial_value=False)
            self.cup = Button(settings["cup_pin"], pull_up=True)
            self.inputs.append(self.cup)
            self.safety = Button(settings["safety_pin"], pull_up=True)
            self.inputs.append(self.safety)
        except BaseException:
            self.close()
            raise

    def ready(self):
        return self.cup.is_pressed and self.safety.is_pressed

    def on(self, name):
        self.outputs[name].on()

    def off(self, name):
        self.outputs[name].off()

    def close(self):
        errors = []
        for output in self.outputs.values():
            for action in (output.off, output.close):
                try:
                    action()
                except Exception as exc:
                    errors.append(exc)
        for input_device in self.inputs:
            try:
                input_device.close()
            except Exception as exc:
                errors.append(exc)
        if errors:
            raise RuntimeError("GPIO cleanup failed; cut pump power.") from errors[0]


class Dispenser:
    def __init__(self, backend, time_scale=1.0, poll=0.05):
        self.backend = backend
        self.time_scale = time_scale
        self.poll = poll
        self.lock = Lock()

    def _all_off(self):
        errors = []
        for name in PUMPS:
            try:
                self.backend.off(name)
            except Exception as exc:
                errors.append(exc)
        if errors:
            raise RuntimeError("Could not verify all outputs off; cut pump power.") from errors[0]

    def _check(self, cancel):
        if cancel.is_set():
            raise DispenseStopped("Dispensing cancelled.")
        if not self.backend.ready():
            raise DispenseStopped("Cup or safety interlock is not ready.")

    def dispense(self, recipe, cancel, report=lambda _: None):
        recipe = validate_recipe(recipe)
        if not self.lock.acquire(blocking=False):
            raise RuntimeError("Another dispensing cycle is already active.")
        try:
            self._all_off()
            self._check(cancel)
            for name, seconds in recipe.items():
                self._check(cancel)
                report(f"Dispensing {name}...")
                # A separate hardware timer/cutoff is still required.
                try:
                    self.backend.on(name)
                    until = time.monotonic() + seconds * self.time_scale
                    while True:
                        self._check(cancel)
                        remaining = until - time.monotonic()
                        if remaining <= 0:
                            break
                        cancel.wait(min(self.poll, remaining))
                finally:
                    self.backend.off(name)
            self._check(cancel)
        finally:
            try:
                self._all_off()
            finally:
                self.lock.release()

    def close(self):
        try:
            self._all_off()
        finally:
            self.backend.close()
