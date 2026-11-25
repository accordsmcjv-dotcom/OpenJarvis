import os
import sys
import json
import time

BASE = os.path.dirname(os.path.abspath(__file__))
OPTIONS_FILE = os.path.join(BASE, "snooze_options.json")
SNOOZES_FILE = os.path.join(BASE, "snoozes.json")


def read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def write_json(path, data):
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    os.replace(temp, path)


try:
    if len(sys.argv) != 3:
        raise ValueError("अवैध सूचना")

    token = sys.argv[1]
    minutes = int(sys.argv[2])

    if minutes not in (5, 10, 15):
        raise ValueError("अवैध Snooze वेळ")

    options = read_json(OPTIONS_FILE, {})
    if not isinstance(options, dict) or token not in options:
        raise ValueError("Token सापडला नाही किंवा आधी वापरला आहे")

    message = str(options[token])[:1000]
    snoozes = read_json(SNOOZES_FILE, [])

    if not isinstance(snoozes, list):
        snoozes = []

    snoozes.append({
        "text": message,
        "due": time.time() + minutes * 60
    })

    options.pop(token)
    write_json(SNOOZES_FILE, snoozes)
    write_json(OPTIONS_FILE, options)

    os.system("termux-toast 'SHIVAM: Snooze लावला'")

except Exception as e:
    print("Snooze Error:", str(e))
    os.system("termux-toast 'SHIVAM: Snooze त्रुटी'")
