from typing import Any, Text, Dict, List
import json
import difflib
import random
from pathlib import Path

from rasa_sdk import Action, Tracker
from pathlib import Path

from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.events import SlotSet, FollowupAction, AllSlotsReset

import re

# =====================================================
# LOAD DATA
# =====================================================
BASE_DIR = Path(__file__).resolve().parent.parent

with open(BASE_DIR / "data" / "india_food.json", encoding="utf-8") as f:
    INDIA_FOOD = json.load(f)

with open(BASE_DIR / "data" / "usda_nutrients_lookup.json", encoding="utf-8") as f:
    USDA_LOOKUP = json.load(f)

INDIAN_STATES = list(INDIA_FOOD.keys())

MEALS = {
    "breakfast": ["breakfast", "bf", "brkfast", "brakfast"],
    "lunch": ["lunch"],
    "dinner": ["dinner", "diner"],
    "snacks": ["snack", "snacks"],
    "dessert": ["dessert", "sweet", "sweets"],
}

NON_VEG_KEYWORDS = {"chicken", "fish", "egg", "mutton", "prawn", "beef", "pork"}

# =====================================================
# HELPERS
# =====================================================
def fuzzy_match(word: str, choices: List[str]):
    word = "".join(c for c in word.lower() if c.isalpha())
    match = difflib.get_close_matches(word, choices, n=1, cutoff=0.7)
    return match[0] if match else None


def extract_info(text: Text) -> Dict[Text, Text]:
    text = text.lower()
    result = {}
    words = text.split()

    found_meal = False
    for meal, variants in MEALS.items():
        if any(v in text for v in variants):
            result["meal_type"] = meal
            found_meal = True
            break
            
    if not found_meal:
        for meal, variants in MEALS.items():
            for word in words:
                # only fuzzy match long words to avoid "else" -> "dessert" false positives
                if len(word) > 4 and fuzzy_match(word, variants):
                    result["meal_type"] = meal
                    found_meal = True
                    break
            if found_meal:
                break

    found_state = False
    for n in range(min(3, len(words)), 0, -1):
        for i in range(len(words) - n + 1):
            ngram = " ".join(words[i:i+n])
            match = difflib.get_close_matches(ngram, INDIAN_STATES, n=1, cutoff=0.7)
            if match:
                result["state_candidate"] = match[0]
                found_state = True
                break
        if found_state:
            break

    if "veg" in text and "non" not in text:
        result["diet"] = "veg"
    elif "non veg" in text or "non-veg" in text:
        result["diet"] = "non veg"

    # Handle 'other' or 'anything else'
    if any(k in text for k in ["other", "else", "different", "more"]):
        result["want_other"] = True

    return result


def calculate_nutrients(ingredients: List[str]) -> Dict[str, float]:
    total = {"calories": 0, "protein": 0, "carbs": 0, "fat": 0, "fiber": 0}

    for ing in ingredients:
        ing_lower = ing.lower()
        possible_keys = [k for k in USDA_LOOKUP.keys() if ing_lower in k]
        
        if not possible_keys:
            for word in ing_lower.split():
                if len(word) > 3:
                    possible_keys = [k for k in USDA_LOOKUP.keys() if word in k]
                    if possible_keys:
                        break
                        
        if possible_keys:
            best_key = min(possible_keys, key=len)
            for k in total:
                total[k] += USDA_LOOKUP[best_key].get(k, 0)
        else:
            match = difflib.get_close_matches(ing_lower, USDA_LOOKUP.keys(), n=1, cutoff=0.5)
            if match:
                for k in total:
                    total[k] += USDA_LOOKUP[match[0]].get(k, 0)
            else:
                # Absolute fallback so we don't return 0s if possible
                if any(w in ing_lower for w in ["milk", "curd"]):
                     total["calories"] += 50
                     total["protein"] += 3
                elif any(w in ing_lower for w in ["sugar", "jaggery", "sweet"]):
                     total["calories"] += 100
                     total["carbs"] += 20
                elif any(w in ing_lower for w in ["oil", "ghee", "butter", "fat"]):
                     total["calories"] += 120
                     total["fat"] += 13
                else:
                     total["calories"] += 20
                     total["carbs"] += 5

    return {k: round(v, 2) for k, v in total.items()}

# =====================================================
# MAIN BRAIN ACTION
# =====================================================
class ActionLLMFallback(Action):

    def name(self) -> Text:
        return "action_llm_fallback"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):

        text = tracker.latest_message.get("text", "")
        intent = tracker.latest_message.get("intent", {}).get("name")

        state = tracker.get_slot("state")
        state_candidate = tracker.get_slot("state_candidate")
        meal = tracker.get_slot("meal_type")
        diet = tracker.get_slot("diet")

        print(f"[DEBUG FALLBACK IN]: text='{text}', state={state}, meal={meal}")

        events = []

        # =================================================
        # 1. HANDLE CONFIRMATION
        # =================================================
        if intent == "affirm" and state_candidate:
            events.append(SlotSet("state", state_candidate))
            events.append(SlotSet("state_candidate", None))
            state = state_candidate

            if not meal:
                dispatcher.utter_message(
                    "Great 👍 Now tell me the meal — breakfast, lunch, snacks, dinner or dessert."
                )
                return events

            events.append(FollowupAction("action_suggest_food"))
            return events

        if intent == "deny" and state_candidate:
            events.append(SlotSet("state_candidate", None))
            dispatcher.utter_message(
                "Okay 👍 Please tell me the correct Indian state."
            )
            return events

        # =================================================
        # 2. EXTRACT NEW INFO
        # =================================================
        extracted = extract_info(text)

        if "meal_type" in extracted:
            meal = extracted["meal_type"]

        if "diet" in extracted:
            diet = extracted["diet"]

        if "state_candidate" in extracted:
            candidate = extracted["state_candidate"]
            if candidate != state:
                events.append(SlotSet("state_candidate", candidate))
                events.append(SlotSet("state", None))
                events.append(SlotSet("already_shown", [])) 
                state = None
                dispatcher.utter_message(
                    f"Did you mean **{candidate.title()}**? (yes / no)"
                )
                return events

        if state:
            events.append(SlotSet("state", state))
        if meal:
            events.append(SlotSet("meal_type", meal))
        if diet:
            events.append(SlotSet("diet", diet))

        print(f"[DEBUG FALLBACK MID]: extracted={extracted}, assigned_meal={meal}")

        # =================================================
        # 3. ASK WHAT IS MISSING
        # =================================================
        if not meal:
            dispatcher.utter_message(
                "Tell me the meal — breakfast, lunch, snacks, dinner or dessert."
            )
            return events

        if not state:
            dispatcher.utter_message(
                "Which Indian state should I suggest food from?"
            )
            return events

        # =================================================
        # 4. READY → SUGGEST FOOD
        # =================================================
        if "want_other" in extracted:
            events.append(SlotSet("want_other", True))
            
        events.append(FollowupAction("action_suggest_food"))
        return events


# =====================================================
# FOOD SUGGESTION ACTION
# =====================================================
class ActionSuggestFood(Action):

    def name(self) -> Text:
        return "action_suggest_food"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):

        state = tracker.get_slot("state")
        meal = tracker.get_slot("meal_type")
        diet = tracker.get_slot("diet")
        
        want_other = tracker.get_slot("want_other") or False
        already_shown = tracker.get_slot("already_shown") or []

        food_data = INDIA_FOOD.get(state.lower(), {})
        
        # fix: normalize 'snacks' to 'snack' for json lookup
        lookup_meal = meal
        if lookup_meal == "snacks":
            lookup_meal = "snack"

        if lookup_meal in ["lunch", "dinner"]:
            dishes = food_data.get("main course", [])
        else:
            dishes = food_data.get(lookup_meal, [])

        if diet == "veg":
            dishes = [
                d for d in dishes
                if not any(
                    nv in ing.lower()
                    for ing in d["ingredients"]
                    for nv in NON_VEG_KEYWORDS
                )
            ]

        if want_other:
            dishes = [d for d in dishes if d["name"] not in already_shown]
            if not dishes:
                dispatcher.utter_message("I'm sorry, I don't have any other options for this right now.")
                return [
                    SlotSet("want_other", False),
                    SlotSet("meal_type", meal),
                    SlotSet("state", state),
                    SlotSet("diet", diet)
                ]

        if not dishes:
            dispatcher.utter_message(
                f"No matching {meal} options found for {state.title()}."
            )
            return [
                SlotSet("meal_type", meal),
                SlotSet("state", state),
                SlotSet("diet", diet)
            ]
            
        # Shuffle dishes to guarantee randomness
        random.shuffle(dishes)
        
        # Pick 2
        selected_dishes = dishes[:min(2, len(dishes))]

        # Remember them 
        for d in selected_dishes:
            if d["name"] not in already_shown:
                already_shown.append(d["name"])

        reply = [f"🍽️ **{meal.title()} from {state.title()}**\n"]

        for dish in selected_dishes:
            n = calculate_nutrients(dish["ingredients"])
            reply.append(
                f"👉 **{dish['name']}**\n"
                f"Calories: {n['calories']} kcal | "
                f"Protein: {n['protein']} g | "
                f"Carbs: {n['carbs']} g | "
                f"Fat: {n['fat']} g | "
                f"Fiber: {n['fiber']} g\n"
            )

        dispatcher.utter_message("\n".join(reply))
        return [
            SlotSet("already_shown", already_shown), 
            SlotSet("want_other", False),
            SlotSet("meal_type", meal),
            SlotSet("state", state),
            SlotSet("diet", diet)
        ]


# =====================================================
# RESET
# =====================================================
class ActionResetFoodContext(Action):

    def name(self) -> Text:
        return "action_reset_food_context"

    def run(self, dispatcher, tracker, domain):
        dispatcher.utter_message(
            "Let’s start fresh 😊 What meal are you looking for?"
        )
        return [AllSlotsReset()]
