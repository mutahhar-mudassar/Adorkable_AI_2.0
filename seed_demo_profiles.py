"""
Create ready-to-present demo accounts for Adorkable AI.

    python seed_demo_profiles.py          # create them (skips accounts that already exist)
    python seed_demo_profiles.py --reset  # delete the demo accounts and create them again

Which accounts? The first of these that exists is used:
    1. the DEMO_ACCOUNTS environment variable / Hugging Face secret (JSON, same format as below)
    2. demo_accounts.json next to this script (ignored by git, so passwords stay off GitHub)
    3. built-in defaults: ayesha@adorkable.demo and ali@adorkable.demo, password Adorkable123

demo_accounts.json looks like:
    [
      {"email": "someone@gmail.com", "password": "secret", "gender": "female"},
      {"email": "someone.else@gmail.com", "password": "secret2", "gender": "male"}
    ]

"gender" picks the wardrobe: female (60 pieces, Eastern + Western, hijabs) or male (18 pieces).
Each account gets a filled-in profile, the wardrobe (simple garment drawings in real colors,
made on the spot), and four days of Mood Match history with evening check-ins.

Run it from the project folder (the one that contains backend/ and frontend/).
It only touches the demo accounts. --reset refuses to delete an account that has your
own uploaded photos in it.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
from datetime import date, datetime, timedelta

from PIL import Image, ImageDraw
from sqlalchemy import delete, select

from backend.auth import hash_password
from backend.config import BASE_DIR, UPLOAD_DIR
from backend.database import (
    ColorAffinity, GarmentItem, MoodCheckin, OutfitLog, User, UserProfile,
    async_session_maker, create_all_tables,
)
from backend.engine.color_psychology import MOODS, color_family, update_affinity

# (category, style, color name, hex, occasions, fabric weight, shape)
FEMALE_WARDROBE = [
    # Tops (18)
    ("top", "formal", "Navy Blue", "#1F2A44", ["Formal", "Business", "Academic", "Casual"], "medium", "shirt"),
    ("top", "casual", "Maroon", "#7A1F2B", ["Casual", "Formal", "Party"], "medium", "tee"),
    ("top", "casual", "Sky Blue", "#9CC3E6", ["Casual", "Academic"], "light-medium", "tee"),
    ("top", "casual", "Peach", "#F7C6A3", ["Casual", "Academic"], "light-medium", "tee"),
    ("top", "casual", "Mustard Yellow", "#E1AD21", ["Casual"], "medium", "tee"),
    ("top", "formal", "Black", "#151515", ["Casual", "Formal", "Party"], "medium", "shirt"),
    ("top", "formal", "White", "#F4F4F2", ["Formal", "Business", "Academic"], "light-medium", "shirt"),
    ("top", "formal", "Powder Blue", "#B9D3EE", ["Formal", "Business", "Academic"], "light-medium", "shirt"),
    ("top", "casual", "Sage Green", "#A3B899", ["Casual", "Academic"], "light-medium", "tee"),
    ("top", "casual", "Lavender", "#C7B8E6", ["Casual", "Academic"], "light-medium", "tee"),
    ("top", "casual", "Blush Pink", "#F2C4CE", ["Casual", "Academic", "Date Night"], "light-medium", "tee"),
    ("top", "casual", "Butter Yellow", "#F6E3A1", ["Casual"], "light-medium", "tee"),
    ("top", "casual", "Coral", "#F2786B", ["Casual", "Party"], "light-medium", "tee"),
    ("top", "formal", "Crimson Red", "#B3122E", ["Formal", "Party"], "medium", "shirt"),
    ("top", "formal", "Charcoal Grey", "#4A4A4A", ["Formal", "Business"], "medium", "shirt"),
    ("top", "casual", "Teal", "#2A8C8C", ["Casual"], "medium", "tee"),
    ("top", "casual", "Mint", "#BFE6D2", ["Casual", "Academic"], "light-medium", "tee"),
    ("top", "casual", "Plum", "#6B2D5C", ["Casual", "Party"], "medium", "tee"),
    # Bottoms (10)
    ("bottom", "formal", "Beige", "#D8C3A5", ["Casual", "Formal", "Academic"], "medium", "trousers"),
    ("bottom", "formal", "Charcoal", "#3A3A3A", ["Formal", "Business", "Casual"], "medium", "trousers"),
    ("bottom", "casual", "Light Denim", "#8FA9C9", ["Casual", "Academic"], "medium", "trousers"),
    ("bottom", "formal", "Black", "#1A1A1A", ["Formal", "Business", "Party"], "medium", "trousers"),
    ("bottom", "formal", "Navy Blue", "#22304F", ["Formal", "Business", "Academic"], "medium", "trousers"),
    ("bottom", "casual", "White", "#F2F0EA", ["Casual"], "light-medium", "trousers"),
    ("bottom", "casual", "Olive", "#6B6B3A", ["Casual"], "medium", "trousers"),
    ("bottom", "casual", "Dark Denim", "#2E3F5C", ["Casual", "Academic"], "medium-heavy", "trousers"),
    ("bottom", "casual", "Camel", "#C19A6B", ["Casual", "Formal"], "medium", "skirt"),
    ("bottom", "formal", "Grey", "#8C8C8C", ["Formal", "Business"], "medium", "skirt"),
    # Dresses (6)
    ("dress", "formal", "Burgundy", "#6D1A36", ["Date Night", "Party", "Formal"], "medium", "dress"),
    ("dress", "casual", "Sky Blue", "#A7C7E7", ["Casual"], "light", "dress"),
    ("dress", "formal", "Red", "#C0262D", ["Party", "Date Night"], "medium", "dress"),
    ("dress", "formal", "Navy Blue", "#1F2A44", ["Formal", "Business"], "medium", "dress"),
    ("dress", "casual", "Peach", "#F5BFA0", ["Casual", "Date Night"], "light", "dress"),
    ("dress", "formal", "Emerald", "#0F7A4D", ["Party", "Formal"], "medium", "dress"),
    # Outer layers (4)
    ("outerwear", "formal", "Grey", "#8A8A8A", ["Formal", "Business"], "medium", "blazer"),
    ("outerwear", "formal", "Navy Blue", "#22304F", ["Formal", "Business"], "medium", "blazer"),
    ("outerwear", "casual", "Camel", "#B8875A", ["Casual", "Formal"], "medium-heavy", "blazer"),
    ("outerwear", "formal", "Black", "#151515", ["Formal", "Party"], "medium", "blazer"),
    # Kurtas (9)
    ("traditional_top", "traditional_eastern", "Emerald", "#0F7A4D", ["Wedding", "Party", "Formal"], "light-medium", "kurta"),
    ("traditional_top", "traditional_eastern", "White", "#F5F3EE", ["Casual", "Wedding"], "light", "kurta"),
    ("traditional_top", "traditional_eastern", "Royal Blue", "#1D4E9E", ["Wedding", "Formal"], "light-medium", "kurta"),
    ("traditional_top", "traditional_eastern", "Ruby", "#9B111E", ["Wedding", "Party"], "light-medium", "kurta"),
    ("traditional_top", "traditional_eastern", "Mustard", "#D4A017", ["Wedding", "Party"], "light-medium", "kurta"),
    ("traditional_top", "traditional_eastern", "Blush Pink", "#E8B4BC", ["Casual", "Wedding"], "light", "kurta"),
    ("traditional_top", "traditional_eastern", "Sky Blue", "#9CC3E6", ["Casual", "Academic"], "light", "kurta"),
    ("traditional_top", "traditional_eastern", "Black", "#151515", ["Formal", "Party"], "light-medium", "kurta"),
    ("traditional_top", "traditional_eastern", "Peach", "#F4B998", ["Casual"], "light", "kurta"),
    # Shalwars / trousers (6)
    ("traditional_bottom", "traditional_eastern", "Gold", "#C9A646", ["Wedding", "Party"], "light-medium", "shalwar"),
    ("traditional_bottom", "traditional_eastern", "Off White", "#EEE8DC", ["Casual", "Wedding"], "light", "shalwar"),
    ("traditional_bottom", "traditional_eastern", "White", "#F5F5F0", ["Casual", "Formal"], "light", "shalwar"),
    ("traditional_bottom", "traditional_eastern", "Black", "#1A1A1A", ["Formal", "Party"], "light-medium", "shalwar"),
    ("traditional_bottom", "traditional_eastern", "Maroon", "#6E1B2A", ["Wedding", "Party"], "light-medium", "shalwar"),
    ("traditional_bottom", "traditional_eastern", "Beige", "#D8C3A5", ["Casual", "Academic"], "light", "shalwar"),
    # Hijabs (7)
    ("hijab", "casual", "Navy Blue", "#1F2A44", ["Casual", "Formal"], "light", "hijab"),
    ("hijab", "casual", "White", "#FAFAFA", ["Casual"], "light", "hijab"),
    ("hijab", "casual", "Dusty Pink", "#D8A1A8", ["Casual"], "light", "hijab"),
    ("hijab", "casual", "Emerald", "#0F7A4D", ["Casual", "Wedding"], "light", "hijab"),
    ("hijab", "casual", "Sky Blue", "#A9C8E8", ["Casual"], "light", "hijab"),
    ("hijab", "casual", "Black", "#151515", ["Formal", "Party"], "light", "hijab"),
    ("hijab", "casual", "Beige", "#D8C3A5", ["Casual", "Academic"], "light", "hijab"),
]

MALE_WARDROBE = [
    ("top", "formal", "Navy Blue", "#1F2A44", ["Formal", "Business", "Academic", "Casual"], "medium", "shirt"),
    ("top", "formal", "White", "#F4F4F2", ["Formal", "Business", "Academic"], "light-medium", "shirt"),
    ("top", "casual", "Sky Blue", "#9CC3E6", ["Casual", "Academic", "Formal"], "light-medium", "shirt"),
    ("top", "casual", "Maroon", "#7A1F2B", ["Casual", "Party", "Formal"], "medium", "tee"),
    ("top", "casual", "Mustard Yellow", "#E1AD21", ["Casual"], "medium", "tee"),
    ("top", "casual", "Peach", "#F2BFA0", ["Casual", "Academic"], "light-medium", "tee"),
    ("top", "casual", "Black", "#151515", ["Casual", "Party"], "medium", "tee"),
    ("bottom", "formal", "Charcoal", "#3A3A3A", ["Formal", "Business", "Casual"], "medium", "trousers"),
    ("bottom", "casual", "Beige", "#D8C3A5", ["Casual", "Academic", "Formal"], "medium", "trousers"),
    ("bottom", "casual", "Dark Denim", "#2E3F5C", ["Casual", "Academic"], "medium-heavy", "trousers"),
    ("bottom", "formal", "Black", "#1A1A1A", ["Formal", "Party", "Business"], "medium", "trousers"),
    ("outerwear", "formal", "Navy Blue", "#22304F", ["Formal", "Business"], "medium", "blazer"),
    ("outerwear", "formal", "Grey", "#8A8A8A", ["Formal", "Business", "Academic"], "medium", "blazer"),
    ("traditional_top", "traditional_eastern", "White", "#F5F3EE", ["Casual", "Wedding"], "light", "kurta"),
    ("traditional_top", "traditional_eastern", "Maroon", "#6E1B2A", ["Wedding", "Party", "Formal"], "light-medium", "kurta"),
    ("traditional_top", "traditional_eastern", "Navy Blue", "#1F2A44", ["Formal", "Wedding"], "light-medium", "kurta"),
    ("traditional_bottom", "traditional_eastern", "White", "#F5F3EE", ["Casual", "Wedding"], "light", "shalwar"),
    ("traditional_bottom", "traditional_eastern", "Off White", "#EEE8DC", ["Casual", "Wedding", "Formal"], "light", "shalwar"),
]

# Past Mood Match days: (days ago, mood, situation, [(color, category)...], feeling 1-5)
FEMALE_HISTORY = [
    (4, "calm", "deadline_exam", [("Sky Blue", "top"), ("Light Denim", "bottom"), ("Sky Blue", "hijab")], 5),
    (3, "trustworthy", "important_meeting", [("Navy Blue", "top"), ("Charcoal", "bottom"), ("Navy Blue", "hijab")], 4),
    (2, "confident", "presentation", [("Maroon", "top"), ("Charcoal", "bottom"), ("White", "hijab")], 5),
    (1, "festive", "wedding_eid", [("Emerald", "traditional_top"), ("Gold", "traditional_bottom"), ("Emerald", "hijab")], 4),
]
MALE_HISTORY = [
    (4, "trustworthy", "important_meeting", [("Navy Blue", "top"), ("Charcoal", "bottom"), ("Grey", "outerwear")], 5),
    (3, "calm", "deadline_exam", [("Sky Blue", "top"), ("Beige", "bottom")], 4),
    (2, "confident", "presentation", [("Maroon", "top"), ("Black", "bottom")], 3),
    (1, "uplifted", "gloomy_day", [("Mustard Yellow", "top"), ("Dark Denim", "bottom")], 4),
]

TEMPLATES = {
    "female": {
        "profile": {"skin_tone": "Light Medium", "skin_undertone": "Warm", "body_shape": "Hourglass"},
        "wardrobe": FEMALE_WARDROBE, "history": FEMALE_HISTORY,
    },
    "male": {
        "profile": {"skin_tone": "Medium", "skin_undertone": "Warm", "body_shape": "Rectangle"},
        "wardrobe": MALE_WARDROBE, "history": MALE_HISTORY,
    },
}

DEFAULT_ACCOUNTS = [
    {"email": "ayesha@adorkable.demo", "password": "Adorkable123", "gender": "female"},
    {"email": "ali@adorkable.demo", "password": "Adorkable123", "gender": "male"},
]

ACCOUNTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_accounts.json")


def load_accounts() -> tuple[list[dict], str]:
    """Demo accounts from the DEMO_ACCOUNTS secret, demo_accounts.json, or the defaults."""
    raw, source = os.getenv("DEMO_ACCOUNTS", "").strip(), "DEMO_ACCOUNTS secret"
    if not raw and os.path.exists(ACCOUNTS_FILE):
        with open(ACCOUNTS_FILE, encoding="utf-8") as f:
            raw, source = f.read(), "demo_accounts.json"
    if not raw:
        return DEFAULT_ACCOUNTS, "built-in defaults"
    try:
        accounts = json.loads(raw)
    except json.JSONDecodeError as e:
        raise SystemExit(f"{source} is not valid JSON: {e}")
    out = []
    for a in accounts:
        email, pw = (a.get("email") or "").strip().lower(), a.get("password") or ""
        gender = (a.get("gender") or "").strip().lower()
        if not email or not pw or gender not in TEMPLATES:
            raise SystemExit(f"{source}: each account needs email, password and gender "
                             f"(female or male). Problem with: {a}")
        out.append({"email": email, "password": pw, "gender": gender, "city": a.get("city") or "Islamabad"})
    return out, source


def build_spec(account: dict) -> dict:
    t = TEMPLATES[account["gender"]]
    return {**account, "city": account.get("city", "Islamabad"), **t}



# --------------------------------------------------------------------------
# Simple garment drawings (flat shapes in the garment's real color)
# --------------------------------------------------------------------------
BG = "#EDEBE7"
EDGE = "#55505A"


def draw_garment(shape: str, color: str, path: str) -> None:
    img = Image.new("RGB", (480, 480), BG)
    d = ImageDraw.Draw(img)
    if shape in ("tee", "shirt"):
        d.polygon([(156, 72), (204, 60), (240, 90), (276, 60), (324, 72), (420, 156), (378, 204),
                   (336, 168), (336, 396), (144, 396), (144, 168), (102, 204), (60, 156)], fill=color, outline=EDGE)
        if shape == "shirt":
            d.polygon([(204, 60), (240, 112), (222, 128), (188, 76)], fill=color, outline=EDGE)
            d.polygon([(276, 60), (240, 112), (258, 128), (292, 76)], fill=color, outline=EDGE)
            d.line([(240, 112), (240, 396)], fill=EDGE, width=2)
            for y in (160, 210, 260, 310, 360):
                d.ellipse([235, y - 5, 245, y + 5], outline=EDGE, width=2)
    elif shape == "kurta":
        d.polygon([(168, 64), (210, 54), (240, 80), (270, 54), (312, 64), (400, 150), (362, 192),
                   (330, 160), (344, 450), (136, 450), (150, 160), (118, 192), (80, 150)], fill=color, outline=EDGE)
        d.line([(240, 80), (240, 190)], fill=EDGE, width=2)
    elif shape == "dress":
        d.polygon([(186, 60), (240, 92), (294, 60), (318, 76), (300, 200), (390, 440), (90, 440),
                   (180, 200), (162, 76)], fill=color, outline=EDGE)
        d.line([(178, 206), (302, 206)], fill=EDGE, width=2)
    elif shape == "trousers":
        d.polygon([(156, 48), (324, 48), (348, 444), (258, 444), (240, 180), (222, 444), (132, 444)],
                  fill=color, outline=EDGE)
    elif shape == "skirt":
        d.polygon([(168, 70), (312, 70), (384, 410), (96, 410)], fill=color, outline=EDGE)
        d.rectangle([168, 62, 312, 84], fill=color, outline=EDGE)
    elif shape == "shalwar":
        d.polygon([(150, 48), (330, 48), (390, 400), (372, 444), (264, 444), (240, 200), (216, 444),
                   (108, 444), (90, 400)], fill=color, outline=EDGE)
        d.line([(150, 70), (330, 70)], fill=EDGE, width=2)
    elif shape == "blazer":
        d.polygon([(144, 66), (240, 150), (336, 66), (426, 156), (390, 432), (90, 432), (54, 156)],
                  fill=color, outline=EDGE)
        d.polygon([(144, 66), (240, 150), (214, 230), (180, 110)], fill=color, outline=EDGE)
        d.polygon([(336, 66), (240, 150), (266, 230), (300, 110)], fill=color, outline=EDGE)
        d.line([(240, 150), (240, 432)], fill=EDGE, width=2)
    elif shape == "hijab":
        d.ellipse([132, 72, 348, 300], fill=color, outline=EDGE)
        d.polygon([(132, 192), (348, 192), (396, 432), (84, 432)], fill=color, outline=EDGE)
        d.ellipse([180, 126, 300, 258], fill=BG)
    img.save(path)


# --------------------------------------------------------------------------
# Seeding
# --------------------------------------------------------------------------
async def is_demo_account(session, user: User) -> bool:
    """True if every garment came from this script and no personal photos were uploaded."""
    garments = (await session.execute(select(GarmentItem).where(GarmentItem.user_id == user.id))).scalars().all()
    if any(not os.path.basename(g.image_path or "").startswith("demo_") for g in garments):
        return False
    prof = (await session.execute(select(UserProfile).where(UserProfile.user_id == user.id))).scalar_one_or_none()
    return not (prof and (prof.selfie_path or prof.body_photo_path))


async def remove_user(session, user: User) -> None:
    uid = user.id
    for model in (MoodCheckin, ColorAffinity, OutfitLog, GarmentItem, UserProfile):
        await session.execute(delete(model).where(model.user_id == uid))
    await session.delete(user)
    await session.commit()
    folder = os.path.join(UPLOAD_DIR, str(uid))
    if os.path.isdir(folder):
        shutil.rmtree(folder)


async def seed_user(session, spec: dict) -> str:
    existing = (await session.execute(select(User).where(User.email == spec["email"]))).scalar_one_or_none()
    if existing:
        return f"  {spec['email']}: already exists (use --reset to rebuild it)"

    user = User(email=spec["email"], hashed_password=hash_password(spec["password"]),
                gender=spec["gender"], city=spec["city"])
    session.add(user)
    await session.flush()
    session.add(UserProfile(user_id=user.id, **spec["profile"]))

    folder = os.path.join(UPLOAD_DIR, str(user.id), "garments")
    os.makedirs(folder, exist_ok=True)
    by_key = {}
    for i, (cat, style, name, hx, occ, fabric, shape) in enumerate(spec["wardrobe"]):
        filename = f"demo_{i:02d}_{name.lower().replace(' ', '_')}_{cat}.png"
        abs_path = os.path.join(folder, filename)
        draw_garment(shape, hx, abs_path)
        g = GarmentItem(
            user_id=user.id,
            image_path=os.path.relpath(abs_path, BASE_DIR).replace("\\", "/"),
            category=cat, style=style, dominant_color=name, color_hex=hx,
            fabric_weight=fabric, occasion_tags=json.dumps(occ), gender_fit=spec["gender"],
        )
        session.add(g)
        by_key.setdefault((name, cat), g)
    await session.flush()

    # Mood Match history + check-ins -> learned color preferences
    weights: dict[str, dict[str, float]] = {}
    for days_ago, mood, situation, pieces, feeling in spec["history"]:
        garments = [by_key[p] for p in pieces]
        families = [color_family(g.color_hex, g.dominant_color) for g in garments]
        slot = {g.category: g for g in garments}
        when = date.today() - timedelta(days=days_ago)
        log = OutfitLog(
            user_id=user.id,
            top_id=getattr(slot.get("top") or slot.get("traditional_top"), "id", None),
            bottom_id=getattr(slot.get("bottom") or slot.get("traditional_bottom"), "id", None),
            outerwear_id=getattr(slot.get("outerwear"), "id", None),
            occasion="Formal" if mood in ("trustworthy", "confident") else "Casual",
            score=80.0, trending_badge=False, worn_date=when,
            created_at=datetime.combine(when, datetime.min.time()) + timedelta(hours=9),
            mood=mood, situation=situation, color_families=json.dumps(families),
            summary=", ".join(f"{g.dominant_color} {g.category.replace('_', ' ')}" for g in garments),
        )
        session.add(log)
        await session.flush()
        session.add(MoodCheckin(user_id=user.id, outfit_log_id=log.id, mood=mood, feeling=feeling,
                                color_families=json.dumps(families)))
        weights[mood] = update_affinity(weights.get(mood, {}), families, feeling)

    for mood, fams in weights.items():
        for fam, w in fams.items():
            session.add(ColorAffinity(user_id=user.id, mood=mood, color_family=fam, weight=w))

    await session.commit()
    return (f"  {spec['email']}: created ({len(spec['wardrobe'])} garments, "
            f"{len(spec['history'])} past Mood Match days)")


async def main(reset: bool) -> None:
    accounts, source = load_accounts()
    specs = [build_spec(a) for a in accounts]
    await create_all_tables()
    async with async_session_maker() as session:
        print(f"Adorkable AI demo accounts (from {source})")
        protected = set()
        if reset:
            for spec in specs:
                u = (await session.execute(select(User).where(User.email == spec["email"]))).scalar_one_or_none()
                if not u:
                    continue
                if await is_demo_account(session, u):
                    await remove_user(session, u)
                else:
                    protected.add(spec["email"])
                    print(f"  {spec['email']}: NOT reset, this account has your own uploads in it. "
                          "Delete it in the app first if you really want to rebuild it.")
        for spec in specs:
            if spec["email"] not in protected:
                print(await seed_user(session, spec))
    print("\nSign in with:")
    for spec in specs:
        print(f"  {spec['email']}  /  {spec['password']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reset", action="store_true", help="delete and recreate the demo accounts")
    asyncio.run(main(parser.parse_args().reset))
