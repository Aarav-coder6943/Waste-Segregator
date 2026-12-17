from flask import Flask, render_template, request, jsonify
import requests
import json
import re

app = Flask(__name__)

# ─────────────────────────────────────────────
# FALLBACK RULE-BASED CLASSIFIER
# ─────────────────────────────────────────────

FALLBACK_RULES = {
    "wet": {
        "keywords": [
            "banana", "peel", "food", "vegetable", "fruit", "leftover",
            "rice", "bread", "meat", "fish", "egg", "milk", "juice",
            "tea", "coffee", "leaf", "grass", "flower", "plant", "onion",
            "potato", "tomato", "mango", "apple", "orange", "waste",
            "rotten", "spoiled", "kitchen", "garden", "compost"
        ],
        "category": "Wet Waste",
        "disposal": "Compost it in a home compost bin or hand it over to municipal wet waste collectors. Can be used to make biogas or organic manure.",
        "risk": "Low",
        "reason": "This is biodegradable organic matter that decomposes naturally and can be composted to enrich soil."
    },
    "hazardous": {
        "keywords": [
            "battery", "paint", "chemical", "medicine", "pill", "tablet",
            "pesticide", "bleach", "acid", "solvent", "thinner", "bulb",
            "fluorescent", "mercury", "lead", "toxic", "poison", "expired",
            "drug", "syringe", "needle", "insecticide", "fertilizer", "aerosol",
            "lighter", "nail polish", "remover", "motor oil", "antifreeze"
        ],
        "category": "Hazardous Waste",
        "disposal": "Do NOT dispose in regular bins. Take to a certified hazardous waste collection center or designated drop-off point. Keep away from children.",
        "risk": "High",
        "reason": "This item contains toxic, corrosive, or reactive substances that pose serious risks to human health and the environment if disposed improperly."
    },
    "recyclable": {
        "keywords": [
            "plastic", "bottle", "glass", "aluminum", "can", "tin", "metal",
            "steel", "copper", "newspaper", "magazine", "carton", "tetra",
            "jar", "container", "bag", "film", "polythene", "foam",
            "styrofoam", "pvc", "pet", "hdpe", "rubber", "tyre", "wire"
        ],
        "category": "Recyclable Waste",
        "disposal": "Clean and dry the item, then place in the blue recyclable bin. Segregate by material type (plastic, glass, metal) if possible.",
        "risk": "Low",
        "reason": "This material can be processed and remanufactured into new products, reducing the need for raw materials and conserving energy."
    },
    "dry": {
        "keywords": [
            "paper", "cardboard", "cloth", "fabric", "wood", "straw",
            "tissue", "napkin", "towel", "cotton", "wool", "jute",
            "cork", "sawdust", "chalk", "book", "notebook", "envelope",
            "box", "packaging", "wrapper", "bag", "leather", "shoe"
        ],
        "category": "Dry Waste",
        "disposal": "Collect in a dry waste bag and hand over to dry waste collectors or kabadiwala. Keep dry and away from moisture to maintain recyclability.",
        "risk": "Low",
        "reason": "This is non-biodegradable but non-hazardous material that can be repurposed, upcycled, or sent to dry waste processing facilities."
    }
}

def fallback_classify(item_text):
    """Rule-based classification when Ollama is unavailable."""
    text = item_text.lower()
    scores = {key: 0 for key in FALLBACK_RULES}

    for category, data in FALLBACK_RULES.items():
        for keyword in data["keywords"]:
            if keyword in text:
                scores[category] += 1

    best = max(scores, key=scores.get)

    if scores[best] == 0:
        # Default fallback
        return {
            "category": "Dry Waste",
            "disposal": "Place in the dry waste bin. If unsure, consult your local municipal waste guidelines.",
            "risk": "Low",
            "reason": "No specific classification match found. Defaulting to dry waste — please verify with local guidelines.",
            "source": "fallback"
        }

    rule = FALLBACK_RULES[best]
    return {
        "category": rule["category"],
        "disposal": rule["disposal"],
        "risk": rule["risk"],
        "reason": rule["reason"],
        "source": "fallback"
    }


# ─────────────────────────────────────────────
# OLLAMA LLM CLASSIFIER
# ─────────────────────────────────────────────

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:14b"

PROMPT_TEMPLATE = """You are an expert environmental waste classification assistant.

Classify the given waste item into exactly one of these categories:
- Wet Wasteon
- Dry Waste
- Hazardous Waste
- Recyclable Waste

Respond ONLY in this exact format with no extra text, no markdown, no explanations outside the format:

Category: [one of the four categories above]
Disposal: [one sentence disposal recommendation]
Risk: [Low or Medium or High]
Reason: [one sentence explanation of why it belongs to this category]

Waste item: {item}"""


def parse_llm_response(text):
    """Parse structured LLM response into a dict."""
    result = {}
    patterns = {
        "category": r"Category:\s*(.+)",
        "disposal": r"Disposal:\s*(.+)",
        "risk": r"Risk:\s*(.+)",
        "reason": r"Reason:\s*(.+)"
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        result[key] = match.group(1).strip() if match else None

    valid_categories = ["Wet Waste", "Dry Waste", "Hazardous Waste", "Recyclable Waste"]
    if result.get("category") not in valid_categories:
        return None

    valid_risks = ["Low", "Medium", "High"]
    if result.get("risk") not in valid_risks:
        result["risk"] = "Low"

    return result


def classify_with_ollama(item_text):
    """Call Ollama local API for classification."""
    prompt = PROMPT_TEMPLATE.format(item=item_text)
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 200
        }
    }
    response = requests.post(OLLAMA_URL, json=payload, timeout=30)
    response.raise_for_status()
    data = response.json()
    raw_text = data.get("response", "")
    parsed = parse_llm_response(raw_text)
    if not parsed:
        return None
    parsed["source"] = "ollama"
    return parsed


# ─────────────────────────────────────────────
# FLASK ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("frontend_wasteAI.html")


@app.route("/classify", methods=["POST"])
def classify():
    data = request.get_json()
    item = data.get("item", "").strip()

    if not item:
        return jsonify({"error": "Please enter a waste item."}), 400

    if len(item) > 200:
        return jsonify({"error": "Input too long. Keep it under 200 characters."}), 400

    # Try Ollama first
    try:
        result = classify_with_ollama(item)
        if result:
            return jsonify(result)
    except Exception as e:
        print(f"[Ollama failed] {e} — switching to fallback")

    # Use fallback
    result = fallback_classify(item)
    return jsonify(result)


if __name__ == "__main__":
    print("=" * 55)
    print("  🌿  Smart Waste Segregation System")
    print("  🤖  Powered by Ollama + qwen2.5:14b")
    print("  🔗  http://127.0.0.1:5000")
    print("=" * 55)
    app.run(debug=True, port=5000)