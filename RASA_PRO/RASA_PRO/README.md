# 🍽️ Indian Food Chatbot — Rasa AI Assistant

A conversational AI chatbot built with **Rasa Open Source** that suggests authentic Indian dishes based on the user's **state**, **meal type**, and **dietary preference** (veg / non-veg). It also provides estimated nutritional information for each dish.

---

## 🚀 Features

- 🗺️ Suggests food from **25+ Indian states**
- 🥣 Covers meal types: **Breakfast, Lunch, Dinner, Snacks, Dessert**
- 🥗 Filters by **vegetarian** or **non-vegetarian** preference
- 📊 Displays **Calories, Protein, Carbs, Fat & Fiber** for each dish
- 🔁 Supports **"anything else"** to get alternate food suggestions
- 🧠 Uses a **custom fallback action** with fuzzy NLU extraction to handle free-form text
- ✅ State name **confirmation flow** (Did you mean...?) to handle typos

---

## 🗂️ Project Structure

```
RASA_PRO/
├── actions/
│   └── actions.py          # Custom actions (LLM fallback, food suggestion, reset)
├── data/
│   ├── nlu.yml             # NLU training data (intents & examples)
│   ├── rules.yml           # Conversation rules
│   ├── stories.yml         # Conversation stories
│   ├── india_food.json     # Indian food data by state and meal type
│   └── usda_nutrients_lookup.json  # Nutritional data for ingredients
├── config.yml              # Rasa pipeline & policy config
├── domain.yml              # Intents, entities, slots, responses & actions
├── credentials.yml         # Channel credentials
└── endpoints.yml           # Action server endpoint
```

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.9+
- Rasa 3.x (`pip install rasa`)
- Rasa SDK (`pip install rasa-sdk`)

### 1. Clone the repository
```bash
git clone https://github.com/your-username/your-repo-name.git
cd your-repo-name
```

### 2. Create and activate a virtual environment
```bash
python -m venv rasa_env

# Windows (PowerShell)
.\rasa_env\Scripts\Activate.ps1

# macOS / Linux
source rasa_env/bin/activate
```

### 3. Install dependencies
```bash
pip install rasa rasa-sdk
```

### 4. Train the model
```bash
rasa train
```

### 5. Start the Action Server
Open a **new terminal** and run:
```bash
rasa run actions
```

### 6. Talk to the bot
```bash
rasa shell
```

---

## 💬 Example Conversations

```
You:  hi
Bot:  Hi 👋 I can suggest Indian food based on your state, meal, and diet.

You:  veg dinner in Kerala
Bot:  Did you mean Kerala? (yes / no)

You:  yes
Bot:  🍽️ Dinner from Kerala
      👉 Avial
      Calories: 180 kcal | Protein: 4 g | Carbs: 15 g | Fat: 9 g | Fiber: 3 g

You:  anything else
Bot:  👉 Olan
      Calories: 120 kcal | Protein: 3 g | Carbs: 14 g | Fat: 5 g | Fiber: 2 g
```

---

## 🧩 Supported Intents

| Intent | Example |
|---|---|
| `greet` | "hi", "hello" |
| `ask_food_suggestion` | "suggest food", "anything else" |
| `provide_meal_type` | "breakfast", "lunch", "dinner" |
| `provide_location` | "Kerala", "I'm from Punjab" |
| `provide_diet` | "veg", "non veg" |
| `affirm` | "yes", "correct" |
| `deny` | "no", "wrong" |
| `goodbye` | "bye", "exit" |

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Conversational AI | [Rasa Open Source 3.x](https://rasa.com/) |
| NLU Pipeline | DIETClassifier + FallbackClassifier |
| Dialogue Management | RulePolicy + TEDPolicy |
| Custom Actions | Python (Rasa SDK) |
| Food Data | Custom `india_food.json` |
| Nutrition Data | USDA Nutrient Lookup (custom JSON) |

---

## 📝 Notes

- The chatbot uses **fuzzy matching** to handle spelling mistakes in state and meal names.
- The **`action_llm_fallback`** handles free-form user input not captured by standard intents.
- You can reset the conversation at any time by saying **"reset"** or **"start over"**.

---

## 📄 License

This project is for educational purposes. Feel free to fork and extend it!
