import urllib.request
import json

data = {
    "next_action": "action_llm_fallback",
    "sender_id": "test",
    "tracker": {
        "sender_id": "test",
        "slots": {
            "meal_type": "snack",
            "state": "maharashtra",
            "diet": "veg"
        },
        "latest_message": {
            "text": "anything else",
            "intent": {"name": "ask_food_suggestion"}
        }
    }
}

req = urllib.request.Request(
    'http://localhost:5055/webhook', 
    data=json.dumps(data).encode('utf-8'), 
    headers={'Content-Type': 'application/json'}
)

try:
    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode('utf-8'))
        print("ACTION RESULT:")
        print(json.dumps(result, indent=2))
except Exception as e:
    print("ERROR:", e)
