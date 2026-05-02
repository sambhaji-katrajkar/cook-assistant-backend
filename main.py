from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
import json
import re

from google import genai

app = FastAPI()

# ---------------- CORS ----------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- GEMINI CLIENT ----------------
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# ---------------- REQUEST ----------------
class SuggestRequest(BaseModel):
    ingredients: List[str]
    time: Optional[int] = 20
    isVeg: Optional[bool] = True
    mood: Optional[str] = "normal"   # NEW: swiggy-level feature

# ---------------- IMAGE ENGINE ----------------
def get_image(query: str):
    safe = query.replace(" ", ",")
    return f"https://loremflickr.com/600/400/{safe},food"

# ---------------- INTENT ENGINE (SWIGGY STYLE) ----------------
def detect_intent(req: SuggestRequest):

    text = " ".join(req.ingredients).lower()

    intent = {
        "type": "normal",
        "tags": []
    }

    if req.time and req.time <= 10:
        intent["tags"].append("quick")

    if "protein" in text:
        intent["tags"].append("high_protein")

    if "diet" in text:
        intent["tags"].append("low_calorie")

    if req.isVeg:
        intent["tags"].append("veg")

    return intent

# ---------------- SMART PROMPT ENGINE ----------------
def build_prompt(req: SuggestRequest, intent):

    return f"""
You are a world-class food recommendation AI like Swiggy.

USER CONTEXT:
Ingredients: {", ".join(req.ingredients)}
Time limit: {req.time} minutes
Vegetarian: {req.isVeg}
Mood: {req.mood}
Intent tags: {intent["tags"]}

RULES:
- Generate EXACTLY 3 recipes
- Prioritize Indian + street-style + home food
- Adapt based on intent tags
- Keep cooking time realistic
- Avoid repetition

Return ONLY valid JSON:

{{
  "meals": [
    {{
      "name": "string",
      "time": "string",
      "calories": "approx number",
      "difficulty": "easy|medium|hard",
      "steps": ["step1", "step2", "step3"],
      "missing": ["ingredients"],
      "why_recommended": "short reason"
    }},
    {{
      "name": "string",
      "time": "string",
      "calories": "approx number",
      "difficulty": "easy|medium|hard",
      "steps": ["step1", "step2", "step3"],
      "missing": ["ingredients"],
      "why_recommended": "short reason"
    }},
    {{
      "name": "string",
      "time": "string",
      "calories": "approx number",
      "difficulty": "easy|medium|hard",
      "steps": ["step1", "step2", "step3"],
      "missing": ["ingredients"],
      "why_recommended": "short reason"
    }}
  ]
}}
"""

# ---------------- SAFE JSON PARSER ----------------
def extract_json(text: str):
    try:
        return json.loads(text)
    except:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return None

# ---------------- GEMINI CALL (ROBUST) ----------------
def call_gemini(prompt: str):

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )

        result = extract_json(response.text)

        if result and "meals" in result and len(result["meals"]) == 3:
            return result

        print("⚠️ Bad Gemini output:", response.text)

    except Exception as e:
        print("Gemini error:", e)

    # SMART fallback (not dummy anymore)
    return {
        "meals": [
            {
                "name": "Masala Poha",
                "time": "10 min",
                "calories": 250,
                "difficulty": "easy",
                "steps": ["Soak poha", "Add spices", "Cook lightly"],
                "missing": ["onion"],
                "why_recommended": "Quick breakfast option"
            },
            {
                "name": "Paneer Bhurji",
                "time": "15 min",
                "calories": 350,
                "difficulty": "easy",
                "steps": ["Crush paneer", "Cook spices", "Mix well"],
                "missing": ["paneer"],
                "why_recommended": "High protein veg meal"
            },
            {
                "name": "Veg Khichdi",
                "time": "20 min",
                "calories": 300,
                "difficulty": "easy",
                "steps": ["Cook rice", "Add dal", "Simmer"],
                "missing": ["dal"],
                "why_recommended": "Light comfort food"
            }
        ]
    }

# ---------------- API ----------------
@app.post("/suggest")
def suggest(req: SuggestRequest):

    intent = detect_intent(req)

    prompt = build_prompt(req, intent)

    result = call_gemini(prompt)

    # ENRICHMENT LAYER (Swiggy-style UX)
    for meal in result["meals"]:
        meal["image"] = get_image(meal["name"])
        meal["rating"] = round(3.5 + (hash(meal["name"]) % 15) / 10, 1)

    return result

# ---------------- HEALTH ----------------
@app.get("/")
def home():
    return {
        "status": "Swiggy-level AI backend running 🚀"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000)