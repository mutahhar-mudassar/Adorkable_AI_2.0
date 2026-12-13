"""
Color psychology engine for Adorkable AI ("Mood Match").

The color wheel (color_theory.py) decides which colors MATCH.
This module decides which matching outfits fit how the user wants to
FEEL and BE SEEN today (confident, calm, trustworthy, ...).

Everything here is pure Python with no I/O, so it can be unit-tested
without the database, the API or the ML models.

Psychology notes (kept short on purpose; see the presentation references):
- Warm, saturated colors (reds) raise arousal and draw attention.
- Cool, soft colors (blues, greens) lower arousal and feel calming.
- Blue / navy is commonly associated with competence and trust.
- Soft warm light tones (peach, butter yellow, blush) read as friendly.
- Color meanings are partly LEARNED and differ between people and
  cultures, which is why the app also learns each user's own
  associations from end-of-day check-ins (reinforcement).
"""

from __future__ import annotations

import colorsys
from typing import Iterable, Optional

DISCLAIMER = (
    "Color effects are tendencies, not guarantees. They vary between "
    "people and cultures, so Adorkable also learns what works for you."
)

# --------------------------------------------------------------------------
# Moods: the psychological goal for the day
# --------------------------------------------------------------------------
# aggregation:
#   "mean"   -> the whole outfit should carry the feeling (calm, trust)
#   "accent" -> one strong piece is enough (confidence, energy, festivity)
MOODS: dict[str, dict] = {
    "confident": {
        "label": "Confident",
        "emoji": "💪",
        "goal": "Feel confident and hold attention",
        "colors_text": "Deep red or maroon accent with neutrals, black",
        "why": "Strong warm reds raise energy and draw attention, so you "
               "come across as bold and self-assured.",
        "accent": "#C0262D",
        "aggregation": "accent",
    },
    "calm": {
        "label": "Calm / Focused",
        "emoji": "🧘",
        "goal": "Stay calm and lower stress",
        "colors_text": "Blue, soft green, muted tones",
        "why": "Cool, soft colors lower arousal, which helps you feel "
               "relaxed and focused under pressure.",
        "accent": "#3B82C4",
        "aggregation": "mean",
    },
    "trustworthy": {
        "label": "Trustworthy",
        "emoji": "🤝",
        "goal": "Look competent and reliable",
        "colors_text": "Navy, grey, white",
        "why": "People tend to link blue and navy with competence and "
               "reliability, so you look dependable and professional.",
        "accent": "#1E3A8A",
        "aggregation": "mean",
    },
    "approachable": {
        "label": "Approachable",
        "emoji": "😊",
        "goal": "Seem friendly and open",
        "colors_text": "Peach, soft yellow, blush, light colors",
        "why": "Soft, light warm tones read as friendly and open, which "
               "makes people more comfortable approaching you.",
        "accent": "#F59E0B",
        "aggregation": "mean",
    },
    "warm": {
        "label": "Warm / Attractive",
        "emoji": "🍷",
        "goal": "Feel warm and attractive",
        "colors_text": "Burgundy, wine, warm red, dusty pink",
        "why": "Deep warm reds and pinks feel intimate and are often "
               "linked with attractiveness.",
        "accent": "#9F1239",
        "aggregation": "accent",
    },
    "uplifted": {
        "label": "Uplifted",
        "emoji": "☀️",
        "goal": "Lift your mood on a gloomy day",
        "colors_text": "One bright piece: yellow, coral, orange",
        "why": "A bright, cheerful color adds energy when the day feels "
               "grey, so one bright piece can lift your mood.",
        "accent": "#EAB308",
        "aggregation": "accent",
    },
    "festive": {
        "label": "Festive",
        "emoji": "🎉",
        "goal": "Look festive and culturally fitting",
        "colors_text": "Rich jewel tones: emerald, ruby, sapphire, gold",
        "why": "Rich, saturated jewel tones signal celebration and fit "
               "festive occasions like weddings and Eid.",
        "accent": "#7C3AED",
        "aggregation": "accent",
    },
}

# --------------------------------------------------------------------------
# Situations: what is happening today -> which mood to aim for
# --------------------------------------------------------------------------
# priority decides which situation wins when a day plan mentions several.
SITUATIONS: dict[str, dict] = {
    "wedding_eid": {"label": "Wedding / Eid", "mood": "festive", "priority": 90,
                    "cultural_rule": "avoid_white"},
    "important_meeting": {"label": "Important meeting / Interview", "mood": "trustworthy",
                          "priority": 85},
    "presentation": {"label": "Presentation / Viva", "mood": "confident", "priority": 80},
    "deadline_exam": {"label": "Deadline / Exam day", "mood": "calm", "priority": 75},
    "first_day": {"label": "First day / Meeting new people", "mood": "approachable",
                  "priority": 70},
    "party": {"label": "Party / Celebration", "mood": "festive", "priority": 65},
    "dinner_date": {"label": "Dinner / Date", "mood": "warm", "priority": 60},
    "gloomy_day": {"label": "Gloomy or rainy day", "mood": "uplifted", "priority": 10},
}

# Suggestion only: the app shows this as a hint, it never forces a mood.
OCCASION_SUGGESTED_MOOD: dict[str, str] = {
    "casual": "approachable",
    "academic": "calm",
    "formal": "trustworthy",
    "business": "trustworthy",
    "party": "festive",
    "wedding": "festive",
    "date night": "warm",
    "sports": "confident",
}

NEUTRAL_WORDS = (
    "black", "white", "gray", "grey", "beige", "cream", "ivory", "tan",
    "brown", "charcoal", "khaki", "taupe", "off-white", "off white", "nude",
    "camel", "stone", "sand",
)
WHITE_WORDS = ("white", "ivory", "off-white", "off white", "cream", "pearl", "snow")


# --------------------------------------------------------------------------
# Color helpers
# --------------------------------------------------------------------------
def hex_to_hsl(hex_color: str) -> tuple[float, float, float]:
    """'#RRGGBB' -> (hue 0-360, saturation 0-100, lightness 0-100)."""
    h = (hex_color or "#808080").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        h = "808080"
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        r = g = b = 0.5
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    return hue * 360.0, sat * 100.0, light * 100.0


def _hue_in(h: float, lo: float, hi: float) -> bool:
    """Hue range test that also handles wrap-around (e.g. 340 -> 15)."""
    return lo <= h <= hi if lo <= hi else (h >= lo or h <= hi)


def _name(name: Optional[str]) -> str:
    return (name or "").lower()


def is_neutral(hex_color: str, name: Optional[str] = None) -> bool:
    n = _name(name)
    if any(w in n for w in NEUTRAL_WORDS):
        return True
    _, s, l = hex_to_hsl(hex_color)
    return s <= 12 or l <= 10 or l >= 94


def is_white(hex_color: str, name: Optional[str] = None) -> bool:
    n = _name(name)
    if any(w in n for w in WHITE_WORDS):
        return True
    _, s, l = hex_to_hsl(hex_color)
    return l >= 88 and s <= 30


def color_family(hex_color: str, name: Optional[str] = None) -> str:
    """Coarse family label, used for learning a user's personal affinities."""
    h, s, l = hex_to_hsl(hex_color)
    n = _name(name)
    if "navy" in n or (_hue_in(h, 200, 250) and l <= 30 and s >= 20):
        return "navy"
    if l <= 12:
        return "black"
    if is_white(hex_color, name):
        return "white"
    if s <= 12:
        return "grey"
    if any(w in n for w in ("beige", "cream", "khaki", "camel", "sand", "nude", "taupe", "stone")) or (
            _hue_in(h, 20, 55) and s <= 55 and l >= 62):
        return "beige"
    if _hue_in(h, 15, 45) and l <= 40 and s <= 70:
        return "brown"
    if _hue_in(h, 345, 12):
        return "red"
    if _hue_in(h, 290, 344):
        return "pink" if l >= 55 else "purple"
    if _hue_in(h, 13, 40):
        return "orange"
    if _hue_in(h, 41, 70):
        return "yellow"
    if _hue_in(h, 71, 160):
        return "green"
    if _hue_in(h, 161, 199):
        return "teal"
    if _hue_in(h, 200, 250):
        return "blue"
    return "purple"


# --------------------------------------------------------------------------
# Per-garment mood score
# --------------------------------------------------------------------------
PREFERRED, GOOD_NEUTRAL, NEUTRAL, OTHER, AVOID = 1.0, 0.8, 0.6, 0.3, 0.0


def garment_mood_score(hex_color: str, name: Optional[str], mood: str) -> float:
    """How well ONE garment color serves the mood, 0.0-1.0."""
    h, s, l = hex_to_hsl(hex_color)
    n = _name(name)
    neutral = is_neutral(hex_color, name)

    if mood == "confident":
        if ("maroon" in n or "red" in n or "crimson" in n or "burgundy" in n) or (
                _hue_in(h, 345, 12) and s >= 45 and 18 <= l <= 60):
            return PREFERRED
        if l <= 15 or "black" in n:
            return GOOD_NEUTRAL
        if neutral:
            return NEUTRAL
        if s < 25 and l > 70:  # washed-out pastels undercut a bold look
            return AVOID
        return OTHER

    if mood == "calm":
        if _hue_in(h, 150, 260) and s <= 70 and 25 <= l <= 88:
            return PREFERRED
        if any(w in n for w in ("sage", "mint", "sky", "powder", "teal", "lavender")):
            return PREFERRED
        if neutral:
            return NEUTRAL
        if (_hue_in(h, 345, 45) and s >= 65 and 35 <= l <= 65) or "neon" in n:
            return AVOID  # loud warm colors raise arousal
        return OTHER

    if mood == "trustworthy":
        if "navy" in n or (_hue_in(h, 200, 250) and s >= 20 and l <= 60):
            return PREFERRED
        if any(w in n for w in ("gray", "grey", "charcoal", "white")) or (s <= 12 and l >= 25):
            return GOOD_NEUTRAL
        if neutral:
            return NEUTRAL
        if (s >= 80 and 40 <= l <= 65) or "neon" in n:
            return AVOID  # loud colors can look less serious
        return OTHER

    if mood == "approachable":
        if (_hue_in(h, 15, 60) and l >= 60) or (_hue_in(h, 320, 352) and l >= 65):
            return PREFERRED
        if any(w in n for w in ("peach", "blush", "butter", "coral", "light pink")):
            return PREFERRED
        if l <= 15:
            return OTHER  # all-black can feel distant, but it is not "wrong"
        if neutral:
            return GOOD_NEUTRAL if l >= 60 else NEUTRAL
        return OTHER

    if mood == "warm":
        if (_hue_in(h, 330, 20) and s >= 35 and 15 <= l <= 55) or any(
                w in n for w in ("burgundy", "wine", "maroon", "rose")):
            return PREFERRED
        if _hue_in(h, 330, 360) and 55 < l <= 82:
            return PREFERRED  # dusty pink
        if neutral:
            return NEUTRAL
        return OTHER

    if mood == "uplifted":
        if (_hue_in(h, 0, 70) and s >= 55 and 45 <= l <= 75) or any(
                w in n for w in ("yellow", "coral", "orange", "mustard", "tangerine")):
            return PREFERRED
        if s >= 55 and 45 <= l <= 75:
            return GOOD_NEUTRAL  # any bright color still helps
        if neutral:
            return NEUTRAL
        if s < 30 and l < 45:
            return AVOID  # dull dark tones add to a grey day
        return OTHER

    if mood == "festive":
        jewel = s >= 45 and 18 <= l <= 55
        gold = _hue_in(h, 38, 55) and s >= 45 and 35 <= l <= 65
        if jewel or gold or any(w in n for w in (
                "emerald", "ruby", "sapphire", "gold", "magenta", "royal", "plum")):
            return PREFERRED
        if neutral:
            return NEUTRAL
        return OTHER

    return NEUTRAL


# --------------------------------------------------------------------------
# Outfit-level mood fit
# --------------------------------------------------------------------------
def _field(g, key: str):
    """Read a field from a dict or from an ORM object (GarmentItem)."""
    if isinstance(g, dict):
        return g.get(key)
    return getattr(g, key, None)


def _garment_hex_and_name(g) -> tuple[str, Optional[str]]:
    return (_field(g, "color_hex") or _field(g, "hex") or "#808080",
            _field(g, "dominant_color") or _field(g, "color_name") or _field(g, "name"))


def cultural_flags(garments: Iterable[dict], situation: Optional[str]) -> list[str]:
    """Return human-readable cultural notes (e.g. white at a wedding)."""
    flags: list[str] = []
    rule = SITUATIONS.get(situation or "", {}).get("cultural_rule")
    if rule == "avoid_white":
        for g in garments:
            hx, nm = _garment_hex_and_name(g)
            if is_white(hx, nm) and _field(g, "category") not in ("shoes", "accessory"):
                flags.append(
                    "White is often worn at funerals in Pakistan, so we avoid it "
                    "as a main color for weddings and Eid."
                )
                break
    return flags


def mood_fit_score(
    garments: list[dict],
    mood: str,
    situation: Optional[str] = None,
    affinity: Optional[dict[str, float]] = None,
) -> dict:
    """
    Score how well an outfit's colors fit the chosen mood.

    garments : list of dicts with at least `color_hex` (and ideally
               `dominant_color`, `category`). Hijab colors count too,
               because a hijab is a visible part of the look.
    affinity : the user's learned {color_family: weight in [-1, 1]} for
               this mood (from check-ins). Optional.

    Returns {"score": 0..1, "garment_scores": [...], "cultural_flags": [...],
             "personal_boost": float, "explanation": str}
    """
    if mood not in MOODS or not garments:
        return {"score": 0.5, "garment_scores": [], "cultural_flags": [],
                "personal_boost": 0.0, "explanation": ""}

    scores = []
    families = []
    for g in garments:
        hx, nm = _garment_hex_and_name(g)
        scores.append(garment_mood_score(hx, nm, mood))
        families.append(color_family(hx, nm))

    mean = sum(scores) / len(scores)
    if MOODS[mood]["aggregation"] == "accent":
        base = 0.6 * max(scores) + 0.4 * mean
    else:
        base = mean

    personal = 0.0
    if affinity:
        weights = [affinity.get(f, 0.0) for f in families]
        personal = 0.15 * (sum(weights) / len(weights))

    score = max(0.0, min(1.0, base + personal))
    flags = cultural_flags(garments, situation)

    return {
        "score": round(score, 3),
        "garment_scores": [round(x, 2) for x in scores],
        "families": families,
        "cultural_flags": flags,
        "personal_boost": round(personal, 3),
        "explanation": build_explanation(garments, mood, scores, flags, personal),
    }


def build_explanation(garments: list[dict], mood: str, scores: list[float],
                      flags: list[str], personal: float = 0.0) -> str:
    """One or two plain sentences for the 'Why these colors' box."""
    info = MOODS[mood]
    label = info["label"].lower()
    article = "an" if label[:1] in "aeiou" else "a"
    best_idx = max(range(len(scores)), key=lambda i: scores[i]) if scores else None
    parts = []
    if best_idx is not None and scores[best_idx] >= GOOD_NEUTRAL:
        _, nm = _garment_hex_and_name(garments[best_idx])
        piece = (_field(garments[best_idx], "category") or "piece").replace("_", " ")
        piece = piece.replace("traditional ", "").replace("ethnic ", "")
        color_txt = (nm or "This color").strip()
        parts.append(f"{color_txt} {piece} supports {article} {label} look.")
        parts.append(info["why"])
    else:
        # Nothing in this outfit carries the mood strongly: be honest and give a tip
        parts.append(f"This is your best match from what you own, but for {article} stronger "
                     f"{label} look, add {info['colors_text'].lower()}.")
        parts.append(info["why"])
    if personal > 0.02:
        parts.append("You've felt good in these colors before, so we ranked them higher.")
    elif personal < -0.02:
        parts.append("You haven't felt great in some of these colors before, so we ranked them a bit lower.")
    # Cultural flags are returned separately (shown as their own warning in the UI)
    return " ".join(parts)


# --------------------------------------------------------------------------
# Reinforcement: learning personal color associations from check-ins
# --------------------------------------------------------------------------
def update_affinity(weights: dict[str, float], families: Iterable[str],
                    feeling: int, lr: float = 0.2) -> dict[str, float]:
    """
    feeling: 1 (felt bad) .. 5 (felt great). 3 is neutral and changes nothing.
    A good feeling is positive reinforcement for those color families;
    a bad one weakens them. Weights stay within [-1, 1].
    """
    feeling = max(1, min(5, int(feeling)))
    delta = lr * (feeling - 3) / 2.0
    new = dict(weights)
    for fam in set(families):
        new[fam] = max(-1.0, min(1.0, new.get(fam, 0.0) + delta))
    return new


def list_moods() -> list[dict]:
    return [{"key": k, **{f: v[f] for f in ("label", "emoji", "goal", "colors_text", "why", "accent")}}
            for k, v in MOODS.items()]


def list_situations() -> list[dict]:
    return [{"key": k, "label": v["label"], "mood": v["mood"]} for k, v in SITUATIONS.items()]
