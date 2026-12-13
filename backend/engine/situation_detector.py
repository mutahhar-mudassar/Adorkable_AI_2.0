"""
Situation detector for Adorkable AI ("Mood Match").

The user types or pastes today's plan, e.g.
    "Viva at 10am, then dinner with family at 8pm"
and we pick out the situations (presentation, dinner/date, ...) and the
mood the outfit should aim for. Works with English and common Roman Urdu
words (shaadi, mehndi, dawat, ...). No network calls, no ML.
"""

from __future__ import annotations

import re
from typing import Optional

from .color_psychology import MOODS, OCCASION_SUGGESTED_MOOD, SITUATIONS

KEYWORDS: dict[str, list[str]] = {
    "wedding_eid": [
        r"wedding", r"shaadi", r"shadi", r"mehndi", r"mehendi", r"mayun", r"baraat",
        r"barat", r"walima", r"valima", r"nikkah", r"nikah", r"dholki", r"eid",
    ],
    "important_meeting": [
        r"interview", r"meeting", r"client", r"boss", r"supervisor",
        r"appointment", r"hr\b", r"meet(?:ing)? (?:with )?(?:the )?(?:teacher|professor|sir|ma'?am|miss)",
    ],
    "presentation": [
        r"presentation", r"present(?:ing)?", r"viva", r"pitch", r"demo", r"speech",
        r"defen[cs]e", r"debate", r"seminar",
    ],
    "deadline_exam": [
        r"exams?", r"paper", r"quiz", r"tests?", r"mid ?terms?", r"finals?",
        r"deadline", r"submission", r"due",
    ],
    "first_day": [
        r"first day", r"orientation", r"new job", r"meet(?:ing)? new", r"introduction",
        r"welcome party", r"induction",
    ],
    "party": [r"party", r"birthday", r"celebration", r"farewell", r"concert"],
    "dinner_date": [
        r"dinner", r"(?<!due )(?<!submission )(?<!last )(?<!deadline )date",
        r"lunch with", r"dawat", r"daawat", r"hangout", r"family get ?together",
    ],
    "gloomy_day": [r"feeling low", r"sad day", r"tired", r"gloomy", r"rainy day"],
}

_COMPILED = {
    sit: [re.compile(rf"\b{p}\b", re.IGNORECASE) for p in pats]
    for sit, pats in KEYWORDS.items()
}

_SPLIT = re.compile(r"[,\n;]|\bthen\b|\band then\b|\balso\b|\.\s", re.IGNORECASE)
_TIME = re.compile(
    r"(?:\b(at|by)\s*|(@)\s*)?\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?(?![\w:])",
    re.IGNORECASE,
)

GLOOMY_WEATHER = ("rain", "drizzle", "thunderstorm", "shower", "cloud", "mist",
                  "fog", "haze", "smoke", "overcast")


def _find_time(segment: str) -> Optional[str]:
    for m in _TIME.finditer(segment):
        prep = m.group(1) or m.group(2)
        hour, minute, ampm = m.group(3), m.group(4), m.group(5)
        # Need a time signal, so "3 slides" or "2 chapters" are ignored
        if not (prep or minute or ampm):
            continue
        h = int(hour)
        if h > 23:
            continue
        t = f"{h}:{minute or '00'}"
        if ampm:
            t += " " + ampm.replace(".", "").lower()
        return t
    return None


def detect_situations(text: str) -> list[dict]:
    """
    Return every situation found in the text, highest priority first.
    Each item: {"situation", "label", "mood", "time", "matched", "segment"}
    """
    if not text or not text.strip():
        return []
    found: dict[str, dict] = {}
    segments = [s.strip() for s in _SPLIT.split(text) if s and s.strip()]
    for order, seg in enumerate(segments):
        for sit, patterns in _COMPILED.items():
            for pat in patterns:
                m = pat.search(seg)
                if m and sit not in found:
                    found[sit] = {
                        "situation": sit,
                        "label": SITUATIONS[sit]["label"],
                        "mood": SITUATIONS[sit]["mood"],
                        "time": _find_time(seg),
                        "matched": m.group(0),
                        "segment": seg,
                        "_order": order,
                    }
                    break
    results = sorted(found.values(),
                     key=lambda d: (-SITUATIONS[d["situation"]]["priority"], d["_order"]))
    for r in results:
        r.pop("_order", None)
    return results


def is_gloomy_weather(condition: Optional[str]) -> bool:
    c = (condition or "").lower()
    return any(w in c for w in GLOOMY_WEATHER)


def resolve_mood(
    mood: Optional[str] = None,
    situation: Optional[str] = None,
    day_plan: Optional[str] = None,
    occasion: Optional[str] = None,
    weather_condition: Optional[str] = None,
) -> dict:
    """
    Decide which mood to use for scoring.

    Order: explicit mood > chosen situation > detected from day plan.
    Occasion and gloomy weather only produce a SUGGESTION; they never
    switch Mood Match on by themselves, so the app behaves exactly as
    before unless the user opts in.
    """
    mood = (mood or "").strip().lower() or None
    situation = (situation or "").strip().lower() or None
    detected = detect_situations(day_plan or "")

    result = {"mood": None, "situation": None, "source": None,
              "detected": detected, "suggested_mood": None, "suggestion_reason": None}

    if mood in MOODS:
        result.update(mood=mood, situation=situation if situation in SITUATIONS else None,
                      source="chosen_mood")
    elif situation in SITUATIONS:
        result.update(mood=SITUATIONS[situation]["mood"], situation=situation,
                      source="chosen_situation")
    elif detected:
        top = detected[0]
        result.update(mood=top["mood"], situation=top["situation"], source="day_plan")

    if result["mood"] is None:
        if is_gloomy_weather(weather_condition):
            result.update(suggested_mood="uplifted",
                          suggestion_reason="It's a grey day, so one bright piece could lift your mood.")
        elif occasion and occasion.lower() in OCCASION_SUGGESTED_MOOD:
            sm = OCCASION_SUGGESTED_MOOD[occasion.lower()]
            result.update(suggested_mood=sm,
                          suggestion_reason=f"For a {occasion} day, try '{MOODS[sm]['label']}'.")
    return result
