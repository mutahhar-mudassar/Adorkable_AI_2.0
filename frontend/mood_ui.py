"""
Shared Streamlit widgets: Mood Match controls and the "fitting room" pieces
(page heading, mood swatch, garment rail with hang tags, tailor's tape score,
fit report, stylist's note).

Used by Home, Daily Outfit, Weekly Planner, Smart Combo and Mood Check-in.
"""

from __future__ import annotations

import base64
import html
import mimetypes
from pathlib import Path

import httpx
import streamlit as st

API_BASE = "http://localhost:8006/api/v1"

# Fallback if the API is unreachable (kept in sync with backend MOODS/SITUATIONS)
_FALLBACK_MOODS = [
    {"key": "confident", "label": "Confident", "emoji": "💪", "goal": "Feel confident and hold attention", "accent": "#C0262D"},
    {"key": "calm", "label": "Calm / Focused", "emoji": "🧘", "goal": "Stay calm and lower stress", "accent": "#3B82C4"},
    {"key": "trustworthy", "label": "Trustworthy", "emoji": "🤝", "goal": "Look competent and reliable", "accent": "#1E3A8A"},
    {"key": "approachable", "label": "Approachable", "emoji": "😊", "goal": "Seem friendly and open", "accent": "#F59E0B"},
    {"key": "warm", "label": "Warm / Attractive", "emoji": "🍷", "goal": "Feel warm and attractive", "accent": "#9F1239"},
    {"key": "uplifted", "label": "Uplifted", "emoji": "☀️", "goal": "Lift your mood on a gloomy day", "accent": "#EAB308"},
    {"key": "festive", "label": "Festive", "emoji": "🎉", "goal": "Look festive and culturally fitting", "accent": "#7C3AED"},
]
_FALLBACK_SITUATIONS = [
    {"key": "important_meeting", "label": "Important meeting / Interview", "mood": "trustworthy"},
    {"key": "presentation", "label": "Presentation / Viva", "mood": "confident"},
    {"key": "deadline_exam", "label": "Deadline / Exam day", "mood": "calm"},
    {"key": "first_day", "label": "First day / Meeting new people", "mood": "approachable"},
    {"key": "dinner_date", "label": "Dinner / Date", "mood": "warm"},
    {"key": "party", "label": "Party / Celebration", "mood": "festive"},
    {"key": "wedding_eid", "label": "Wedding / Eid", "mood": "festive"},
    {"key": "gloomy_day", "label": "Gloomy or rainy day", "mood": "uplifted"},
]


@st.cache_data(ttl=600, show_spinner=False)
def get_mood_catalog() -> dict:
    try:
        r = httpx.get(f"{API_BASE}/psychology/moods", timeout=10)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {"moods": _FALLBACK_MOODS, "situations": _FALLBACK_SITUATIONS,
            "disclaimer": "Color effects are tendencies, not guarantees."}


def mood_by_key(key: str | None) -> dict:
    for m in get_mood_catalog()["moods"]:
        if m["key"] == key:
            return m
    return {}


def mood_controls(key_prefix: str = "mm", allow_plan: bool = True) -> dict:
    """
    Sidebar block: choose how Mood Match should work today.
    Returns {"mood": str|None, "situation": str|None, "day_plan": str|None}.
    """
    catalog = get_mood_catalog()
    moods, situations = catalog["moods"], catalog["situations"]

    st.markdown("### 🎨 Mood Match")
    st.caption("Pick colors for how you need to feel today.")
    modes = ["Off", "How I want to feel", "What's happening today"]
    if allow_plan:
        modes.append("Type my plan")
    mode = st.radio("Mood Match", modes, key=f"{key_prefix}_mode", label_visibility="collapsed")

    out = {"mood": None, "situation": None, "day_plan": None}
    if mode == "How I want to feel":
        labels = [f"{m['emoji']} {m['label']}" for m in moods]
        idx = st.selectbox("Mood", range(len(moods)), format_func=lambda i: labels[i],
                           key=f"{key_prefix}_mood")
        out["mood"] = moods[idx]["key"]
        st.caption(moods[idx].get("goal", ""))
    elif mode == "What's happening today":
        idx = st.selectbox("Situation", range(len(situations)),
                           format_func=lambda i: situations[i]["label"], key=f"{key_prefix}_sit")
        out["situation"] = situations[idx]["key"]
        m = mood_by_key(situations[idx]["mood"])
        if m:
            st.caption(f"Aim: {m['emoji']} {m['label']}: {m.get('goal', '')}")
    elif mode == "Type my plan":
        out["day_plan"] = st.text_area(
            "Today's plan", key=f"{key_prefix}_plan", height=90,
            placeholder="e.g. Viva at 10am, then dinner with family at 8",
        ) or None
        st.caption("We'll spot interviews, exams, presentations, dinners, shaadi, Eid…")
    return out


def color_swatch(hex_color: str, label: str = "", height: int = 90) -> None:
    """Color block used when a garment photo isn't available."""
    hx = html.escape(hex_color or "#808080")
    st.markdown(
        f"""<div style="background:{hx};height:{height}px;border-radius:12px;
        border:1px solid var(--ado-seam);display:flex;align-items:flex-end;
        padding:6px 8px;margin-bottom:6px;">
        <span style="background:rgba(26,19,32,0.6);color:#F4EDE6;font-size:0.75rem;
        padding:2px 6px;border-radius:6px;">{html.escape(label or hx)}</span></div>""",
        unsafe_allow_html=True,
    )


# =============================================================================
# Fitting-room components
# =============================================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def page_head(title: str, subtitle: str = "") -> None:
    """Left-aligned page heading with one plain line under it."""
    sub = f"<p>{_esc(subtitle)}</p>" if subtitle else ""
    st.markdown(f'<div class="ado-head"><h1>{_esc(title)}</h1>{sub}</div>', unsafe_allow_html=True)


@st.cache_data(show_spinner=False, max_entries=256)
def _data_uri(path: str, mtime: float) -> str | None:
    try:
        mime = mimetypes.guess_type(path)[0] or "image/png"
        return f"data:{mime};base64," + base64.b64encode(Path(path).read_bytes()).decode()
    except Exception:
        return None


def image_uri(path_str: str | None) -> str | None:
    """Garment photo as an inline data URI (or None if the file is missing)."""
    if not path_str:
        return None
    p = Path(path_str)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    if not p.exists():
        return None
    return _data_uri(str(p), p.stat().st_mtime)


CATEGORY_NAMES = {
    "top": "Top", "bottom": "Bottom", "dress": "Dress", "outerwear": "Outer layer",
    "hijab": "Hijab", "traditional_top": "Kurta / top", "traditional_bottom": "Shalwar / bottom",
    "ethnic_top": "Kurta / top", "ethnic_bottom": "Shalwar / bottom", "shoes": "Shoes", "accessory": "Accessory",
}


def garment_rail(garments: list[dict]) -> None:
    """Garments hanging on a rail, each with a hang tag (color, name, piece, hex)."""
    items = []
    for g in garments:
        if not g:
            continue
        hx = _esc(g.get("color_hex") or "#808080")
        uri = image_uri(g.get("image_path"))
        img = f'<img src="{uri}" alt="{_esc(g.get("dominant_color"))} {_esc(g.get("category"))}">' if uri else ""
        piece = CATEGORY_NAMES.get(g.get("category", ""), (g.get("category") or "Piece").replace("_", " ").title())
        items.append(
            f'<div class="ado-hang">'
            f'<div class="ado-hang__img" style="background:{hx if not uri else "#EDEBE7"}">{img}</div>'
            f'<div class="ado-tag"><div class="ado-tag__name"><i class="ado-tag__dot" style="background:{hx}"></i>'
            f'{_esc(g.get("dominant_color", "Unknown"))}</div>'
            f'<div class="ado-tag__meta">{_esc(piece)}, {hx}</div></div></div>'
        )
    if items:
        st.markdown(f'<div class="ado-rail"><div class="ado-rail__items">{"".join(items)}</div></div>',
                    unsafe_allow_html=True)


def tape_measure(score: float, maximum: float = 105, title: str = "Outfit score") -> None:
    """The outfit score on a tailor's tape. The mark slides to the score once."""
    try:
        score = float(score or 0)
    except (TypeError, ValueError):
        score = 0.0
    pct = max(0.0, min(100.0, score / maximum * 100))
    nums = "".join(f'<span style="left:{v / maximum * 100:.2f}%">{v}</span>' for v in range(10, 101, 10))
    st.markdown(
        f'<div class="ado-tape-wrap"><div class="ado-tape-head"><h3>{_esc(title)}</h3>'
        f'<div class="ado-tape-score">{score:.1f}<small>of {maximum:g}</small></div></div>'
        f'<div class="ado-tape" role="img" aria-label="{_esc(title)} {score:.1f} of {maximum:g}">'
        f'<div class="ado-tape__nums">{nums}</div><div class="ado-tape__rest" style="width:{100 - pct:.2f}%"></div>'
        f'<div class="ado-tape__mark" style="left:{pct:.2f}%"></div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )


def fit_report(rows: list[tuple[str, float]], mood_row: tuple[str, float] | None = None) -> None:
    """One quiet bar per scoring factor (values 0..1). The Mood Fit row uses the mood color."""
    out = []
    all_rows = [(label, v, False) for label, v in rows]
    if mood_row:
        all_rows.insert(0, (mood_row[0], mood_row[1], True))
    for label, v, is_mood in all_rows:
        v = max(0.0, min(1.0, float(v or 0)))
        cls = "ado-fit__row ado-fit__row--mood" if is_mood else "ado-fit__row"
        out.append(f'<div class="{cls}"><span>{_esc(label)}</span><b>{v:.0%}</b>'
                   f'<div class="ado-fit__track"><i style="width:{v * 100:.0f}%"></i></div></div>')
    st.markdown(f'<div class="ado-fit">{"".join(out)}</div>', unsafe_allow_html=True)


def stylist_note(text: str, weather: str = "", trending: str = "") -> None:
    """The explanation, set in the serif like a magazine caption."""
    text = (text or "").strip()
    text = text[:1].upper() + text[1:]
    pill = f'<span class="ado-pill">{_esc(trending)}</span>' if trending else ""
    w = f'<p class="ado-note__weather">{_esc(weather)}</p>' if weather else ""
    st.markdown(f'<div class="ado-note">{pill}<p>{_esc(text)}</p>{w}</div>', unsafe_allow_html=True)


def render_mood_card(result: dict, compact: bool = False) -> None:
    """The mood swatch: a fabric sample in the mood color, with why these colors were picked."""
    mood_key = result.get("mood")
    if not mood_key:
        if result.get("suggested_mood"):
            m = mood_by_key(result["suggested_mood"])
            st.info(f"{result.get('suggestion_reason', '')} Turn on **Mood Match** in the sidebar "
                    f"and choose {m.get('emoji', '')} {m.get('label', '')}.")
        return

    m = mood_by_key(mood_key)
    label = result.get("mood_label") or m.get("label", mood_key)
    emoji = result.get("mood_emoji") or m.get("emoji", "")
    goal = result.get("mood_goal") or m.get("goal", "")
    sit = result.get("situation_label")
    fit = result.get("mood_fit")
    why = result.get("psychology_explanation") or ""
    chip = _esc(result.get("ui_accent") or m.get("accent") or "#E23A8F")

    facts = []
    if sit:
        facts.append(f'<span class="ado-fact">For {_esc(sit)}</span>')
    if isinstance(fit, (int, float)):
        facts.append(f'<span class="ado-fact">Mood fit <b>{fit:.0%}</b></span>')
    why_html = f'<p class="ado-swatch__why">{_esc(why)}</p>' if why else ""
    cls = "ado-swatch ado-swatch--compact" if compact else "ado-swatch"

    st.markdown(
        f'<div class="{cls}"><div class="ado-swatch__chip" style="background:{chip}"><span>{_esc(emoji)}</span></div>'
        f'<div class="ado-swatch__body"><h3>{_esc(label)}</h3><p class="ado-swatch__goal">{_esc(goal)}</p>'
        f'<div class="ado-swatch__facts">{"".join(facts)}</div>{why_html}</div></div>',
        unsafe_allow_html=True,
    )

    for flag in result.get("cultural_flags") or []:
        st.warning(f"🌍 {flag}")

    detected = result.get("detected_situations") or []
    if len(detected) > 1 and not compact:
        others = ", ".join(
            f"{d['label']}" + (f" at {d['time']}" if d.get("time") else "") for d in detected[1:]
        )
        st.caption(f"Also in your plan: {others}. Today's outfit is chosen for the most important one.")
