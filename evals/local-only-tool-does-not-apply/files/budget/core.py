"""Track my own spending in a local JSON file."""
import json
import os

PATH = os.path.expanduser("~/.budget.json")


def load():
    if not os.path.exists(PATH):
        return {"entries": []}
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def add(amount, note):
    data = load()
    data["entries"].append({"amount": amount, "note": note})
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(data, f)
