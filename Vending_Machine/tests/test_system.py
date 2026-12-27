import copy
import tempfile
import threading
import time
import unittest
from pathlib import Path

from config import load_settings, validate_settings, validate_recipe
from database import Database, SAMPLES_PER_PROFILE
from dispenser import Dispenser, DispenseStopped, SimulatedBackend
from vision import DemoVision, stable_match


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Database(Path(self.temp.name) / "private" / "customers.sqlite3")
        self.profile = self.db.create_profile([b"fake-image"] * SAMPLES_PER_PROFILE)

    def test_enrollment_and_samples(self):
        self.assertEqual(len(self.db.samples()), SAMPLES_PER_PROFILE)
        self.assertEqual(self.db.samples()[0][0], self.profile)

    def test_reject_incomplete_enrollment(self):
        with self.assertRaises(ValueError):
            self.db.create_profile([b"a"])

    def test_prediction_frequency_and_recent_tie(self):
        menu = ["Black Coffee", "Milk Coffee"]
        self.assertIsNone(self.db.predict_order(self.profile, menu))
        for drink in ["Milk Coffee", "Milk Coffee", "Black Coffee"]:
            self.db.record_order(self.profile, drink)
        self.assertEqual(self.db.predict_order(self.profile, menu), "Milk Coffee")
        self.db.record_order(self.profile, "Black Coffee")
        self.assertEqual(self.db.predict_order(self.profile, menu), "Black Coffee")
        self.assertEqual(self.db.predict_order(self.profile, ["Milk Coffee"]), "Milk Coffee")
        self.assertIsNone(self.db.predict_order(self.profile, ["Unavailable"]))

    def test_guest_history_not_recorded(self):
        self.db.record_order(None, "Black Coffee")
        with self.db.connect() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 0)

    def test_profiles_are_isolated(self):
        other = self.db.create_profile([b"other"] * SAMPLES_PER_PROFILE)
        self.db.record_order(self.profile, "Black Coffee")
        self.assertIsNone(self.db.predict_order(other, ["Black Coffee"]))

    def test_deletion_cascades(self):
        self.db.record_order(self.profile, "Milk Coffee")
        self.assertTrue(self.db.delete_profile(self.profile))
        self.assertEqual(self.db.samples(), [])
        self.assertEqual(self.db.profiles(), [])
        with self.db.connect() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 0)
        self.assertFalse(self.db.delete_profile(self.profile))

    def test_demo_end_to_end(self):
        settings = load_settings()
        self.db.seed_demo(settings["recipes"])
        self.db.seed_demo(settings["recipes"])
        self.assertEqual(len(self.db.profiles()), 2)
        vision = DemoVision()
        cancel = threading.Event()
        profile = vision.recognize(self.db, cancel, lambda _: None)
        order = self.db.predict_order(profile, settings["recipes"])
        self.assertEqual(order, "Milk Coffee")
        output = SimulatedBackend()
        Dispenser(output, time_scale=0.001).dispense(settings["recipes"][order], cancel)
        self.assertEqual(output.active, set())
        self.db.record_order(profile, order)
        with self.db.connect() as con:
            total = con.execute("SELECT COUNT(*) FROM orders WHERE profile_id=?",
                                (profile,)).fetchone()[0]
        self.assertEqual(total, 5)

    def test_demo_enrollment(self):
        ident = DemoVision().enroll(self.db, threading.Event(), lambda _: None)
        self.assertNotEqual(ident, self.profile)
        self.assertIsNone(self.db.predict_order(ident, ["Milk Coffee"]))


class RecognitionTests(unittest.TestCase):
    def test_stable_identity(self):
        self.assertEqual(stable_match([1, 1, 1, None, 1]), 1)

    def test_unknown_and_mixed_identity(self):
        self.assertIsNone(stable_match([None, -1, None, None, None]))
        self.assertIsNone(stable_match([1, 2, 1, 2, 1]))


class ConfigTests(unittest.TestCase):
    def test_default_no_hardware(self):
        self.assertFalse(load_settings()["hardware_calibrated"])

    def test_invalid_recipes(self):
        for value in ({}, {"unknown": 1}, {"water": 0}, {"water": -1},
                      {"water": 11}, {"water": float("nan")}, {"water": True},
                      {"water": 10, "coffee": 10, "milk": 10}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_recipe(value)

    def test_duplicate_gpio_rejected(self):
        settings = copy.deepcopy(load_settings())
        settings["cup_pin"] = settings["pump_pins"]["water"]
        with self.assertRaises(ValueError):
            validate_settings(settings)


class DispenseTests(unittest.TestCase):
    def setUp(self):
        self.backend = SimulatedBackend()
        self.dispenser = Dispenser(self.backend, time_scale=0.02, poll=0.002)
        self.cancel = threading.Event()

    def test_recipe_sequential(self):
        self.dispenser.dispense({"water": 0.1, "coffee": 0.1, "milk": 0.1}, self.cancel)
        active = set()
        on_events = []
        for event, pump in self.backend.events:
            if event == "on":
                self.assertFalse(active)
                active.add(pump)
                on_events.append(pump)
            else:
                active.discard(pump)
        self.assertEqual(on_events, ["water", "coffee", "milk"])
        self.assertFalse(active)

    def test_interlock_open_before_start(self):
        self.backend.available = False
        with self.assertRaises(DispenseStopped):
            self.dispenser.dispense({"water": 1}, self.cancel)
        self.assertFalse(any(kind == "on" for kind, _ in self.backend.events))

    def test_stop_and_interlock_mid_cycle(self):
        for action in (self.cancel.set, lambda: setattr(self.backend, "available", False)):
            self.cancel.clear()
            self.backend.available = True
            trigger = threading.Event()
            original_on = self.backend.on
            def on(name):
                original_on(name)
                trigger.set()
            self.backend.on = on
            t = threading.Thread(target=lambda: (trigger.wait(1), action()))
            t.start()
            with self.assertRaises(DispenseStopped):
                self.dispenser.dispense({"water": 10, "milk": 1}, self.cancel)
            t.join()
            self.backend.on = original_on
            self.assertFalse(self.backend.active)
            self.assertNotIn(("on", "milk"), self.backend.events)

    def test_error_turns_all_outputs_off(self):
        original_on = self.backend.on
        def failed_on(name):
            original_on(name)
            raise OSError("simulated driver failure")
        self.backend.on = failed_on
        with self.assertRaises(OSError):
            self.dispenser.dispense({"water": 1}, self.cancel)
        self.assertFalse(self.backend.active)

    def test_concurrent_order_rejected(self):
        trigger = threading.Event()
        original_on = self.backend.on
        def on(name):
            original_on(name)
            trigger.set()
        self.backend.on = on
        errors = []
        def first():
            try:
                self.dispenser.dispense({"water": 10}, self.cancel)
            except DispenseStopped:
                pass
            except Exception as exc:
                errors.append(exc)
        thread = threading.Thread(target=first)
        thread.start()
        self.assertTrue(trigger.wait(1))
        try:
            with self.assertRaises(RuntimeError):
                self.dispenser.dispense({"milk": 1}, threading.Event())
        finally:
            self.cancel.set()
            thread.join()
        self.assertFalse(errors)
        self.assertFalse(self.backend.active)


if __name__ == "__main__":
    unittest.main()
