"""
Mood Match tests: the re-ranking layer and the API end to end.

Uses its own temporary SQLite database (via a get_db override), so it
never touches adorkable.db.
"""

import asyncio
import os
import tempfile
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.database import Base, GarmentItem, get_db
from backend.engine.mood_match import apply_mood, pick_hijab_for_mood
from backend.main import app


# ---------------------------------------------------------------------------
# Re-ranking layer (no database)
# ---------------------------------------------------------------------------

def _g(hex_, name, cat="top"):
    return SimpleNamespace(color_hex=hex_, dominant_color=name, category=cat)


NAVY_OUTFIT = {"score": 70.0, "garments": [_g("#1F2A44", "Navy Blue"), _g("#D8C3A5", "Beige", "bottom")]}
NEON_OUTFIT = {"score": 74.0, "garments": [_g("#FF3D00", "Neon Orange"), _g("#D8C3A5", "Beige", "bottom")]}


def test_no_mood_changes_nothing():
    cands = [NAVY_OUTFIT, NEON_OUTFIT]
    assert apply_mood(cands, None) is cands


def test_mood_can_reorder_outfits():
    ranked = apply_mood([NEON_OUTFIT, NAVY_OUTFIT], "trustworthy")
    assert ranked[0]["garments"][0].dominant_color == "Navy Blue"
    assert ranked[0]["base_score"] == 70.0
    assert all(0 <= r["score"] <= 105 for r in ranked)


def test_max_score_stays_within_105():
    perfect = {"score": 105.0, "garments": [_g("#1F2A44", "Navy Blue")]}
    assert apply_mood([perfect], "trustworthy")[0]["score"] <= 105


def test_wedding_white_penalty():
    white = {"score": 80.0, "garments": [_g("#FAFAFA", "White", "traditional_top")]}
    emerald = {"score": 75.0, "garments": [_g("#0F7A4D", "Emerald", "traditional_top")]}
    ranked = apply_mood([white, emerald], "festive", situation="wedding_eid")
    assert ranked[0]["garments"][0].dominant_color == "Emerald"
    assert [r for r in ranked if r["cultural_flags"]]


def test_pick_hijab_for_mood():
    hijabs = [_g("#FAFAFA", "White", "hijab"), _g("#1F2A44", "Navy", "hijab")]
    assert pick_hijab_for_mood(hijabs, "trustworthy").dominant_color == "Navy"
    assert pick_hijab_for_mood(hijabs, None, fallback="x") == "x"


# ---------------------------------------------------------------------------
# API end to end
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp.name}")
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async def _setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_setup())

    async def _get_db():
        async with maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _get_db
    c = TestClient(app)
    c.maker = maker
    yield c
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())
    os.unlink(tmp.name)


WARDROBE = [
    ("top", "western", "Navy Blue", "#1F2A44", ["Formal", "Casual"]),
    ("top", "western", "Maroon", "#7A1F2B", ["Casual", "Formal"]),
    ("top", "western", "Sky Blue", "#9CC3E6", ["Casual", "Academic"]),
    ("top", "western", "Neon Orange", "#FF3D00", ["Casual"]),
    ("bottom", "western", "Beige", "#D8C3A5", ["Casual", "Formal", "Academic"]),
    ("bottom", "western", "Charcoal", "#3A3A3A", ["Formal", "Casual"]),
    ("outerwear", "formal", "Grey", "#8A8A8A", ["Formal"]),
    ("hijab", "western", "White", "#FAFAFA", ["Casual"]),
    ("hijab", "western", "Navy Blue", "#1F2A44", ["Casual"]),
]


def _register(client, email, gender="female"):
    r = client.post("/api/v1/auth/register",
                    json={"email": email, "password": "password123", "gender": gender, "city": ""})
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    user_id = client.get("/api/v1/auth/me", headers=headers).json()["id"]

    async def _seed():
        async with client.maker() as s:
            for cat, style, name, hx, occ in WARDROBE:
                g = GarmentItem(user_id=user_id, image_path="x.png", category=cat, style=style,
                                dominant_color=name, color_hex=hx, fabric_weight="medium")
                g.set_occasion_tags_list(occ)
                s.add(g)
            await s.commit()

    asyncio.run(_seed())
    return headers


def test_moods_endpoint_is_public(client):
    r = client.get("/api/v1/psychology/moods")
    assert r.status_code == 200
    body = r.json()
    assert len(body["moods"]) == 7 and body["situations"] and body["disclaimer"]


def test_daily_without_mood_is_unchanged(client):
    h = _register(client, "plain@test.com")
    r = client.post("/api/v1/recommend/daily", headers=h,
                    json={"occasion": "Casual", "style_pref": "Western", "weather_override": 22})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mood"] is None and body["mood_fit"] is None
    assert body["outfit_log_id"]
    assert body["suggested_mood"] == "approachable"  # hint only


def test_daily_with_situation(client):
    h = _register(client, "meeting@test.com")
    r = client.post("/api/v1/recommend/daily", headers=h, json={
        "occasion": "Formal", "style_pref": "Western", "weather_override": 22,
        "situation": "important_meeting"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mood"] == "trustworthy" and body["mood_source"] == "chosen_situation"
    assert 0 <= body["mood_fit"] <= 1 and body["score"] <= 105
    assert body["psychology_explanation"]
    assert body["hijab"]["dominant_color"] == "Navy Blue"  # best hijab for trust
    assert body["ui_accent"].startswith("#")


def test_daily_from_typed_plan(client):
    h = _register(client, "plan@test.com")
    r = client.post("/api/v1/recommend/daily", headers=h, json={
        "occasion": "Academic", "style_pref": "Western", "weather_override": 22,
        "day_plan": "Viva at 10am, then dinner with family at 8pm"})
    body = r.json()
    assert body["situation"] == "presentation" and body["mood"] == "confident"
    assert len(body["detected_situations"]) == 2


def test_detect_endpoint(client):
    h = _register(client, "detect@test.com")
    r = client.post("/api/v1/psychology/detect", headers=h,
                    json={"text": "cousin ki shaadi tonight"})
    assert r.json()["mood"] == "festive"


def test_checkin_learning_loop(client):
    h = _register(client, "checkin@test.com")
    out = client.post("/api/v1/recommend/daily", headers=h, json={
        "occasion": "Academic", "style_pref": "Western", "weather_override": 22,
        "mood": "calm"}).json()
    log_id = out["outfit_log_id"]

    pending = client.get("/api/v1/psychology/pending-checkins", headers=h).json()
    assert [p["outfit_log_id"] for p in pending] == [log_id]

    r = client.post("/api/v1/psychology/checkin", headers=h, json={"outfit_log_id": log_id, "feeling": 5})
    assert r.status_code == 200, r.text
    assert all(w > 0 for w in r.json()["updated_affinity"].values())

    insights = client.get("/api/v1/psychology/insights", headers=h).json()
    assert insights["total_checkins"] == 1 and insights["moods"][0]["mood"] == "calm"

    # Re-rating replaces the earlier rating instead of stacking it
    r = client.post("/api/v1/psychology/checkin", headers=h, json={"outfit_log_id": log_id, "feeling": 1})
    assert all(w < 0 for w in r.json()["updated_affinity"].values())
    assert client.get("/api/v1/psychology/insights", headers=h).json()["total_checkins"] == 1
    assert client.get("/api/v1/psychology/pending-checkins", headers=h).json() == []


def test_checkin_rejects_non_mood_outfit_and_bad_feeling(client):
    h = _register(client, "nomood@test.com")
    out = client.post("/api/v1/recommend/daily", headers=h, json={
        "occasion": "Casual", "style_pref": "Western", "weather_override": 22}).json()
    r = client.post("/api/v1/psychology/checkin", headers=h,
                    json={"outfit_log_id": out["outfit_log_id"], "feeling": 4})
    assert r.status_code == 400
    r = client.post("/api/v1/psychology/checkin", headers=h,
                    json={"outfit_log_id": out["outfit_log_id"], "feeling": 9})
    assert r.status_code == 422


def test_weekly_plan_with_situations(client):
    h = _register(client, "weekly@test.com")
    r = client.post("/api/v1/plan/weekly", headers=h, json={
        "occasions": ["Academic", "Formal", "Casual", "Casual", "Casual", "Casual", "Casual"],
        "style_pref": "Western",
        "situations": ["deadline_exam", "important_meeting", None, None, None, None, None]})
    assert r.status_code == 200, r.text
    plan = r.json()["plan"]
    assert plan[0]["mood"] == "calm" and plan[1]["mood"] == "trustworthy"
    assert plan[2]["mood"] is None


def test_combo_with_mood(client):
    h = _register(client, "combo@test.com")
    items = client.get("/api/v1/wardrobe/", headers=h).json()
    items = items.get("items", items) if isinstance(items, dict) else items
    navy = next(i for i in items if i["dominant_color"] == "Navy Blue" and i["category"] == "top")
    r = client.get(f"/api/v1/combo/{navy['id']}", headers=h,
                   params={"occasion": "Formal", "weather_override": 22, "mood": "trustworthy"})
    assert r.status_code == 200, r.text
    combos = r.json()["combos"]
    assert combos and combos[0]["mood"] == "trustworthy" and combos[0]["mood_fit"] is not None


def test_pending_checkins_hides_exact_repeats(client):
    h = _register(client, "repeat@test.com")
    body = {"occasion": "Academic", "style_pref": "Western", "weather_override": 22,
            "mood": "calm", "reimagine_step": 1}  # step>0 is deterministic -> same outfit
    for _ in range(3):
        client.post("/api/v1/recommend/daily", headers=h, json=body)
    assert len(client.get("/api/v1/psychology/pending-checkins", headers=h).json()) == 1


def test_style_preference_keeps_outfits_in_style():
    from backend.engine.outfit_constraints import generate_wardrobe_outfit_candidates

    def g(i, cat, style, name, hx):
        return SimpleNamespace(id=i, category=cat, style=style, dominant_color=name, color_hex=hx,
                               fabric_weight="medium", get_occasion_tags_list=lambda: ["Formal"])

    wardrobe = [
        g(1, "top", "formal", "Navy Blue", "#1F2A44"),
        g(2, "traditional_top", "traditional_eastern", "Navy Blue", "#1F2A44"),
        g(3, "bottom", "formal", "Charcoal", "#3A3A3A"),
        g(4, "traditional_bottom", "traditional_eastern", "White", "#F5F3EE"),
        g(5, "dress", "formal", "Burgundy", "#6D1A36"),
    ]
    weather = {"temp_c": 22, "condition": "Clear", "humidity": 50}
    west = generate_wardrobe_outfit_candidates(wardrobe, None, weather, "Formal", "Western", min_score=0)
    assert west and all("traditional" not in x.category for c in west for x in c["garments"])
    east = generate_wardrobe_outfit_candidates(wardrobe, None, weather, "Formal", "Eastern", min_score=0)
    assert east and all(x.category != "dress" for c in east for x in c["garments"])
    # Only Western clothes but Eastern chosen -> still get outfits (styles mixed)
    only_west = [w for w in wardrobe if "traditional" not in w.category]
    assert generate_wardrobe_outfit_candidates(only_west, None, weather, "Formal", "Eastern", min_score=0)
