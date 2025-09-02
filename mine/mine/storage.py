import json
import os

DATA_FILE = "storage.json"

USERS = {}
PAYMENTS = []

def load_data():
    global USERS, PAYMENTS
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                USERS = data.get("USERS", {})
                PAYMENTS = data.get("PAYMENTS", [])
                print("✅ Деректер жүктелді")
        except Exception as e:
            print(f"⚠ Деректерді оқу қатесі: {e}")

def save_data():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({"USERS": USERS, "PAYMENTS": PAYMENTS}, f, ensure_ascii=False, indent=4)
        print("💾 Деректер сақталды")
    except Exception as e:
        print(f"⚠ Деректерді сақтау қатесі: {e}")
