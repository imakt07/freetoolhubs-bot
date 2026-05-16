#!/usr/bin/env python3
"""
=============================================================
  AI Question Generator — FreeToolHubs Quiz Bot
  Uses Google Gemini API (FREE) to auto-generate questions
  Website: https://freetoolhubs.com
=============================================================
"""

import os
import json
import random
import asyncio
import logging
import httpx

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_HERE")
GEMINI_URL     = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

QUESTIONS_FILE = "questions.json"
GENERATED_FILE = "generated_questions.json"

TOPICS = {
    "current_affairs" : "Current Affairs India 2024-2025 (recent events, government schemes, sports, awards)",
    "history"         : "Indian History (Ancient, Medieval, Modern — freedom struggle, important events)",
    "geography"       : "Indian & World Geography (rivers, mountains, states, capitals, national parks)",
    "polity"          : "Indian Polity & Constitution (fundamental rights, articles, amendments, institutions)",
    "economy"         : "Indian Economy (GDP, RBI, banking, schemes, budget, trade)",
    "science"         : "General Science (Physics, Chemistry, Biology — basic concepts)",
    "environment"     : "Environment & Ecology (conservation, climate change, biodiversity, treaties)",
    "art_culture"     : "Indian Art, Culture & Heritage (dance forms, festivals, UNESCO sites, paintings)",
    "ssc_math"        : "SSC Mathematics (percentage, profit-loss, SI/CI, time-work, ratio, mensuration)",
    "ssc_english"     : "SSC English (synonyms, antonyms, one-word substitution, idioms, grammar)",
    "ssc_reasoning"   : "Logical Reasoning & Aptitude (series, analogies, coding-decoding, blood relations)",
    "computer"        : "Computer & IT Fundamentals (hardware, software, internet, MS Office basics)",
}

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
#  LOAD / SAVE
# ─────────────────────────────────────────────
def load_questions(filepath: str) -> dict:
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    return {t: [] for t in TOPICS}


def save_questions(data: dict, filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    logger.info(f"Saved to {filepath}")


# ─────────────────────────────────────────────
#  GEMINI API CALL
# ─────────────────────────────────────────────
async def generate_questions_for_topic(topic_key: str, topic_desc: str, count: int = 10) -> list:

    prompt = f"""You are an expert question setter for Indian competitive exams (UPSC, SSC, Railways, Banking).

Generate exactly {count} multiple-choice questions on: {topic_desc}

Rules:
- Questions must be factually accurate
- Each question must have exactly 4 options
- Only ONE option should be correct
- Include a brief explanation for the correct answer
- Mix easy, medium and hard difficulty
- Do NOT repeat similar questions
- Questions in ENGLISH only

Return ONLY a valid JSON array, no extra text, no markdown backticks:
[
  {{
    "question": "Question text here?",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "answer": 0,
    "explanation": "Brief explanation.",
    "difficulty": "easy"
  }}
]

"answer" = 0-based index of correct option (0=A, 1=B, 2=C, 3=D).
Generate {count} questions now:"""

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 4000,
        }
    }

    url = f"{GEMINI_URL}?key={GEMINI_API_KEY}"

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

            raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()

            # Strip markdown fences if present
            if "```" in raw_text:
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            raw_text = raw_text.strip()

            questions = json.loads(raw_text)
            logger.info(f"Generated {len(questions)} questions for [{topic_key}]")
            return questions

    except httpx.HTTPStatusError as e:
        logger.error(f"Gemini API error [{topic_key}]: {e.response.status_code} — {e.response.text[:200]}")
        return []
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error [{topic_key}]: {e}")
        return []
    except Exception as e:
        logger.error(f"Error [{topic_key}]: {e}")
        return []


# ─────────────────────────────────────────────
#  DEDUPLICATION
# ─────────────────────────────────────────────
def is_duplicate(new_q: dict, existing_list: list) -> bool:
    new_text = new_q.get("question", "").strip().lower()
    for q in existing_list:
        if q.get("question", "").strip().lower() == new_text:
            return True
    return False


# ─────────────────────────────────────────────
#  MAIN GENERATOR
# ─────────────────────────────────────────────
async def generate_daily_questions(questions_per_topic: int = 10):
    logger.info("Starting daily Gemini question generation...")
    existing = load_questions(GENERATED_FILE)
    generated_today = 0

    for topic_key, topic_desc in TOPICS.items():
        logger.info(f"Generating: {topic_key}...")
        new_questions = await generate_questions_for_topic(topic_key, topic_desc, count=questions_per_topic)

        if topic_key not in existing:
            existing[topic_key] = []

        added = 0
        for q in new_questions:
            if not is_duplicate(q, existing[topic_key]):
                existing[topic_key].append(q)
                added += 1

        logger.info(f"  Added {added} to [{topic_key}] (total: {len(existing[topic_key])})")
        generated_today += added
        await asyncio.sleep(1)  # polite delay between API calls

    save_questions(existing, GENERATED_FILE)
    logger.info(f"Done! {generated_today} new questions generated.")
    return generated_today


# ─────────────────────────────────────────────
#  QUESTION BANK (used by bot.py)
# ─────────────────────────────────────────────
class QuestionBank:
    def __init__(self):
        self.static    = load_questions(QUESTIONS_FILE)
        self.generated = load_questions(GENERATED_FILE)
        self.used_ids  = set()

    def reload(self):
        self.static    = load_questions(QUESTIONS_FILE)
        self.generated = load_questions(GENERATED_FILE)
        logger.info("Question bank reloaded.")

    def _all_for_topic(self, topic: str) -> list:
        return self.static.get(topic, []) + self.generated.get(topic, [])

    def get_question(self, topic: str = None) -> tuple:
        topics_to_try = [topic] if topic else list(TOPICS.keys())
        random.shuffle(topics_to_try)

        for t in topics_to_try:
            pool  = self._all_for_topic(t)
            fresh = [q for q in pool if id(q) not in self.used_ids]
            if not fresh:
                for q in pool:
                    self.used_ids.discard(id(q))
                fresh = pool
            if fresh:
                chosen = random.choice(fresh)
                self.used_ids.add(id(chosen))
                return chosen, t
        return None, topic or "general"

    def total_count(self) -> int:
        return sum(len(self._all_for_topic(t)) for t in TOPICS)

    def stats(self) -> dict:
        return {
            t: {
                "static"   : len(self.static.get(t, [])),
                "generated": len(self.generated.get(t, [])),
                "total"    : len(self._all_for_topic(t)),
            }
            for t in TOPICS
        }


# ─────────────────────────────────────────────
#  STANDALONE TEST
# ─────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    print(f"Generating {count} questions per topic using Gemini (FREE)...")
    asyncio.run(generate_daily_questions(questions_per_topic=count))
