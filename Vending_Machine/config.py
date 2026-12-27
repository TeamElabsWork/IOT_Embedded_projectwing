"""Validate example configuration; pump times are seconds, not volumes."""
import json
import math
from pathlib import Path

PUMPS = ("water", "coffee", "milk")
MAX_STEP_SECONDS = 10.0
MAX_RECIPE_SECONDS = 25.0
DEFAULT_SETTINGS = Path(__file__).with_name("settings.example.json")


def load_settings(path=DEFAULT_SETTINGS):
    with open(path, encoding="utf-8") as f:
        return validate_settings(json.load(f))


def validate_recipe(recipe):
    if not isinstance(recipe, dict) or not recipe:
        raise ValueError("A recipe must contain at least one pump.")
    if not set(recipe).issubset(PUMPS):
        raise ValueError("Unknown pump name.")
    for seconds in recipe.values():
        if (type(seconds) not in (float, int) or not math.isfinite(seconds)
                or not 0 < seconds <= MAX_STEP_SECONDS):
            raise ValueError("Each pump time must be between 0 and 10 seconds.")
    if sum(recipe.values()) > MAX_RECIPE_SECONDS:
        raise ValueError("Recipe exceeds total run-time limit.")
    return dict(recipe)


def validate_settings(settings):
    if not isinstance(settings, dict):
        raise ValueError("Settings must be a JSON object.")
    if type(settings["hardware_calibrated"]) is not bool:
        raise ValueError("hardware_calibrated must be true or false.")
    pins = settings["pump_pins"]
    if not isinstance(pins, dict) or set(pins) != set(PUMPS):
        raise ValueError("Assign all three pump GPIOs.")
    values = list(pins.values()) + [settings["cup_pin"], settings["safety_pin"]]
    if any(type(pin) is not int or pin not in range(4, 28) for pin in values):
        raise ValueError("Use valid BCM GPIO numbers from 4 through 27.")
    if len(set(values)) != len(values):
        raise ValueError("GPIO pin assignments must be unique.")
    threshold = settings["recognition_threshold"]
    if (type(threshold) not in (int, float) or not math.isfinite(threshold)
            or not 0 < threshold <= 100):
        raise ValueError("Recognition threshold must be positive and at most 100.")
    recipes = settings["recipes"]
    if not isinstance(recipes, dict) or not recipes:
        raise ValueError("Configure at least one recipe.")
    if any(not isinstance(name, str) or not name.strip() for name in recipes):
        raise ValueError("Recipe names must not be empty.")
    for recipe in recipes.values():
        validate_recipe(recipe)
    return settings
