"""
Adorkable AI Psychology Router ("Mood Match")

Color psychology endpoints:
  GET  /psychology/moods             moods + situations for the UI (public)
  POST /psychology/detect            read a typed day plan -> situation + mood
  GET  /psychology/pending-checkins  recent outfits not yet rated
  POST /psychology/checkin           "How did you feel?" (1-5) -> learn colors
  GET  /psychology/insights          what the app has learned about the user
"""

import json
from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_current_user
from backend.database import ColorAffinity, MoodCheckin, OutfitLog, User, get_db
from backend.engine.color_psychology import (
    DISCLAIMER, MOODS, list_moods, list_situations, update_affinity,
)
from backend.engine.situation_detector import resolve_mood

router = APIRouter(prefix="/psychology", tags=["Mood Match"])

FEELING_LABELS = {1: "Bad", 2: "Not great", 3: "Okay", 4: "Good", 5: "Great"}


# =============================================================================
# Schemas
# =============================================================================

class DetectRequest(BaseModel):
    text: str = ""
    occasion: Optional[str] = None
    weather_condition: Optional[str] = None


class CheckinRequest(BaseModel):
    outfit_log_id: int
    feeling: int = Field(..., ge=1, le=5, description="1 = felt bad ... 5 = felt great")
    note: Optional[str] = Field(None, max_length=300)


# =============================================================================
# Routes
# =============================================================================

@router.get("/moods")
async def get_moods():
    """All moods and situations, with colors and the psychology behind them."""
    return {"moods": list_moods(), "situations": list_situations(), "disclaimer": DISCLAIMER}


@router.post("/detect")
async def detect_from_plan(request: DetectRequest, current_user: User = Depends(get_current_user)):
    """Detect situations and the mood to aim for from today's plan text."""
    return resolve_mood(
        day_plan=request.text,
        occasion=request.occasion,
        weather_condition=request.weather_condition,
    )


@router.get("/pending-checkins")
async def pending_checkins(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mood Match outfits from the last 7 days that haven't been rated yet."""
    since = date.today() - timedelta(days=7)
    rated = select(MoodCheckin.outfit_log_id).where(
        MoodCheckin.user_id == current_user.id, MoodCheckin.outfit_log_id.is_not(None)
    )
    result = await db.execute(
        select(OutfitLog)
        .where(
            OutfitLog.user_id == current_user.id,
            OutfitLog.mood.is_not(None),
            OutfitLog.worn_date >= since,
            OutfitLog.id.not_in(rated),
        )
        .order_by(OutfitLog.created_at.desc())
        .limit(50)
    )
    # Hide exact repeats (same day, mood and outfit): rate each look once
    logs, seen = [], set()
    for log in result.scalars().all():
        key = (log.worn_date, log.mood, log.summary)
        if key in seen:
            continue
        seen.add(key)
        logs.append(log)
    return [
        {
            "outfit_log_id": log.id,
            "date": log.worn_date.isoformat() if log.worn_date else None,
            "occasion": log.occasion,
            "mood": log.mood,
            "mood_label": MOODS.get(log.mood, {}).get("label"),
            "mood_emoji": MOODS.get(log.mood, {}).get("emoji"),
            "situation": log.situation,
            "score": log.score,
            "summary": log.summary,
            "color_families": json.loads(log.color_families or "[]"),
        }
        for log in logs[:10]
    ]


@router.post("/checkin")
async def create_checkin(
    request: CheckinRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Save how the user felt in an outfit and update their color affinities.
    A good feeling reinforces those colors for that mood; a bad one weakens them.
    Rating the same outfit again replaces the earlier rating.
    """
    log = await db.get(OutfitLog, request.outfit_log_id)
    if not log or log.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Outfit not found")
    if not log.mood:
        raise HTTPException(status_code=400, detail="This outfit wasn't made with Mood Match")

    families = json.loads(log.color_families or "[]")

    existing = (await db.execute(
        select(MoodCheckin).where(MoodCheckin.outfit_log_id == log.id)
    )).scalar_one_or_none()

    # Load current weights for this mood
    rows = (await db.execute(
        select(ColorAffinity).where(
            ColorAffinity.user_id == current_user.id, ColorAffinity.mood == log.mood
        )
    )).scalars().all()
    by_family = {r.color_family: r for r in rows}
    weights = {f: r.weight for f, r in by_family.items()}

    # Undo the earlier rating's effect before applying the new one
    if existing:
        weights = update_affinity(weights, families, 6 - existing.feeling)
    new_weights = update_affinity(weights, families, request.feeling)

    for fam, w in new_weights.items():
        if fam in by_family:
            by_family[fam].weight = w
        else:
            db.add(ColorAffinity(user_id=current_user.id, mood=log.mood, color_family=fam, weight=w))

    if existing:
        existing.feeling = request.feeling
        existing.note = request.note
    else:
        db.add(MoodCheckin(
            user_id=current_user.id,
            outfit_log_id=log.id,
            mood=log.mood,
            feeling=request.feeling,
            color_families=json.dumps(families),
            note=request.note,
        ))
    await db.commit()

    if request.feeling >= 4:
        message = "Great! We'll suggest colors like these more often for this mood."
    elif request.feeling <= 2:
        message = "Thanks for telling us. We'll suggest these colors less for this mood."
    else:
        message = "Thanks! Your color preferences stay the same."

    return {
        "message": message,
        "mood": log.mood,
        "feeling": request.feeling,
        "updated_affinity": {f: round(w, 2) for f, w in new_weights.items() if f in set(families)},
    }


@router.get("/insights")
async def get_insights(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """What Adorkable has learned: favourite and least-liked colors per mood."""
    rows = (await db.execute(
        select(ColorAffinity).where(ColorAffinity.user_id == current_user.id)
    )).scalars().all()
    checkins = (await db.execute(
        select(MoodCheckin).where(MoodCheckin.user_id == current_user.id)
    )).scalars().all()

    moods = {}
    for r in rows:
        moods.setdefault(r.mood, []).append({"color_family": r.color_family, "weight": round(r.weight, 2)})
    for mood in moods:
        moods[mood].sort(key=lambda x: x["weight"], reverse=True)

    per_mood_feeling = {}
    for c in checkins:
        per_mood_feeling.setdefault(c.mood, []).append(c.feeling)

    return {
        "total_checkins": len(checkins),
        "average_feeling": round(sum(c.feeling for c in checkins) / len(checkins), 2) if checkins else None,
        "moods": [
            {
                "mood": m,
                "label": MOODS.get(m, {}).get("label", m),
                "emoji": MOODS.get(m, {}).get("emoji", ""),
                "checkins": len(per_mood_feeling.get(m, [])),
                "average_feeling": round(sum(per_mood_feeling[m]) / len(per_mood_feeling[m]), 2)
                if per_mood_feeling.get(m) else None,
                "colors": fams,
            }
            for m, fams in moods.items()
        ],
    }
