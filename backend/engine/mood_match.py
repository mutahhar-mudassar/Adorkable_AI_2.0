"""
Mood Match integration layer.

Takes the outfits the existing engine already produced (each scored 0-105
by outfit_scorer.score_outfit) and re-ranks them for the user's mood.

Scoring when a mood is active:
    final = existing_score x 0.80  +  mood_fit x 20  -  cultural penalty

So the other factors (color harmony, skin tone, body shape, weather,
occasion) still count for 80% and Mood Fit adds up to 20 points. The
maximum stays at 105 (0.80 x 105 + 20 = 104), so every gauge, log and
chart in the app keeps working. With no mood, nothing changes at all.
"""

from __future__ import annotations

import json
from typing import Dict, List, Optional

from backend.engine.color_psychology import (
    DISCLAIMER, MOODS, SITUATIONS, color_family, garment_mood_score, mood_fit_score,
)

MOOD_WEIGHT = 20.0
OTHER_FACTORS_SHARE = 0.80
CULTURAL_PENALTY = 10.0


def outfit_garments(outfit: Dict, hijab=None) -> List:
    """All visible garments of a scored outfit (plus hijab when present)."""
    pieces = list(outfit.get("garments") or [])
    if not pieces:
        pieces = [outfit.get(k) for k in ("top", "bottom", "dress", "outerwear") if outfit.get(k)]
    if hijab is not None:
        pieces.append(hijab)
    return pieces


def outfit_color_families(outfit: Dict, hijab=None) -> List[str]:
    fams = []
    for g in outfit_garments(outfit, hijab):
        fams.append(color_family(getattr(g, "color_hex", None) or "#808080",
                                 getattr(g, "dominant_color", None)))
    return fams


def apply_mood(
    candidates: List[Dict],
    mood: Optional[str],
    situation: Optional[str] = None,
    affinity: Optional[Dict[str, float]] = None,
) -> List[Dict]:
    """
    Return candidates re-scored for the mood, best first.
    Each outfit gets: mood, mood_fit, psychology_explanation, cultural_flags,
    base_score (the score before Mood Match).
    """
    if not mood or mood not in MOODS:
        return candidates

    rescored: List[Dict] = []
    for c in candidates:
        fit = mood_fit_score(outfit_garments(c), mood, situation, affinity)
        base = float(c.get("score", 0))
        new_score = base * OTHER_FACTORS_SHARE + fit["score"] * MOOD_WEIGHT
        if fit["cultural_flags"]:
            new_score -= CULTURAL_PENALTY
        new_score = max(0.0, min(105.0, new_score))

        out = dict(c)
        out.update(
            base_score=round(base, 1),
            score=round(new_score, 1),
            mood=mood,
            situation=situation,
            mood_fit=fit["score"],
            psychology_explanation=fit["explanation"],
            cultural_flags=fit["cultural_flags"],
            personal_boost=fit["personal_boost"],
        )
        rescored.append(out)

    rescored.sort(key=lambda x: x["score"], reverse=True)
    return rescored


def pick_hijab_for_mood(hijabs: List, mood: Optional[str], fallback=None):
    """Among the user's hijabs, choose the one whose color best fits the mood."""
    if not hijabs:
        return fallback
    if not mood or mood not in MOODS:
        return fallback
    return max(hijabs, key=lambda h: garment_mood_score(
        getattr(h, "color_hex", None) or "#808080", getattr(h, "dominant_color", None), mood))


def mood_response_fields(selected: Dict, resolved: Dict) -> Dict:
    """Extra fields added to API responses when Mood Match is involved."""
    mood = selected.get("mood") or resolved.get("mood")
    info = MOODS.get(mood or "", {})
    sit = selected.get("situation") or resolved.get("situation")
    return {
        "mood": mood,
        "mood_label": info.get("label"),
        "mood_emoji": info.get("emoji"),
        "mood_goal": info.get("goal"),
        "situation": sit,
        "situation_label": SITUATIONS.get(sit or "", {}).get("label"),
        "mood_fit": selected.get("mood_fit"),
        "base_score": selected.get("base_score"),
        "psychology_explanation": selected.get("psychology_explanation"),
        "cultural_flags": selected.get("cultural_flags") or [],
        "ui_accent": info.get("accent"),
        "mood_source": resolved.get("source"),
        "suggested_mood": resolved.get("suggested_mood"),
        "suggestion_reason": resolved.get("suggestion_reason"),
        "detected_situations": resolved.get("detected") or [],
        "disclaimer": DISCLAIMER if mood else None,
    }


def families_json(outfit: Dict, hijab=None) -> str:
    return json.dumps(outfit_color_families(outfit, hijab))
