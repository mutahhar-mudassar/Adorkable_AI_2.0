"""
Adorkable AI - Daily Outfit Page

Generate daily outfit recommendations.
"""

import sys
from pathlib import Path

import streamlit as st
import httpx

_FRONTEND = Path(__file__).resolve().parent.parent
if str(_FRONTEND) not in sys.path:
    sys.path.insert(0, str(_FRONTEND))

from ui_styles import inject_app_theme, apply_mood_theme
from mood_ui import (
    mood_controls, render_mood_card, page_head, garment_rail,
    tape_measure, fit_report, stylist_note,
)

st.set_page_config(page_title="Daily Outfit - Adorkable AI", page_icon="💜", layout="wide")

inject_app_theme()

API_BASE = "http://localhost:8006/api/v1"
PROJECT_ROOT = Path(__file__).resolve().parents[2]


# =============================================================================
# Auth Check
# =============================================================================

def check_auth():
    if "user_token" not in st.session_state or not st.session_state.user_token:
        st.error("Please log in first")
        st.stop()


check_auth()


# =============================================================================
# API Functions
# =============================================================================

def get_daily_outfit(occasion, style_pref, weather_override=None, reimagine_step=0, mood_opts=None):
    """Get daily outfit recommendation."""
    try:
        headers = {"Authorization": f"Bearer {st.session_state.user_token}"}
        
        data = {
            "occasion": occasion,
            "style_pref": style_pref,
            "weather_override": weather_override,
            "reimagine_step": reimagine_step,
        }
        # Mood Match (color psychology) - only sent when the user turned it on
        data.update({k: v for k, v in (mood_opts or {}).items() if v})
        
        response = httpx.post(
            f"{API_BASE}/recommend/daily",
            headers=headers,
            json=data,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": response.json().get("detail", "Failed to generate outfit")}
    except Exception as e:
        return {"error": str(e)}


def resolve_image_path(path_str: str) -> str:
    if not path_str:
        return path_str
    p = Path(path_str)
    if p.is_absolute():
        return str(p)
    return str(PROJECT_ROOT / p)


# =============================================================================
# UI
# =============================================================================

def render_outfit_card(outfit):
    """Render the outfit: mood swatch, rail with hang tags, tape score, note and fit report."""
    # Mood Match: re-tint the app for the mood and explain the color choice
    apply_mood_theme(outfit.get("ui_accent"))
    render_mood_card(outfit)

    # Garments on the rail (hijab first for female users)
    pieces = [outfit.get(k) for k in ("hijab", "dress", "top", "bottom", "outerwear") if outfit.get(k)]
    garment_rail(pieces)

    tape_measure(outfit.get("score", 0))

    left, right = st.columns([3, 2], gap="large")
    with left:
        st.markdown("### Stylist's note")
        trending = outfit.get("trending_reason", "").replace("🔥", "").strip() if outfit.get("trending") else ""
        stylist_note(
            outfit.get("why_this_suits_you", "This outfit complements your style and preferences."),
            weather=outfit.get("weather_explanation", ""),
            trending=trending,
        )
    with right:
        st.markdown("### Fit report")
        mood_row = ("Mood fit", outfit.get("mood_fit", 0)) if outfit.get("mood") else None
        fit_report([
            ("Color harmony", outfit.get("color_harmony", 0)),
            ("Skin tone", outfit.get("skin_flattery", 0)),
            ("Body shape", outfit.get("body_shape_score", 0)),
            ("Weather", outfit.get("weather_score", 0)),
            ("Occasion", outfit.get("occasion_score", 0)),
        ], mood_row=mood_row)
        if outfit.get("mood") and outfit.get("base_score") is not None:
            st.caption(f"Score before Mood Match: {outfit['base_score']:.1f}. With a mood on, these "
                       "factors count for 80% and mood fit adds up to 20 points.")

    if outfit.get("mood"):
        st.caption(f"{outfit.get('disclaimer') or ''} Tonight, open Mood Check-in and say how this "
                   "outfit felt, so Adorkable learns which colors work for you.")


def main():
    page_head("Daily outfit", "Picked from clothes you already own, for today's weather, "
              "occasion and, with Mood Match, how you need to feel.")

    # Sidebar inputs
    with st.sidebar:
        st.markdown("### Today")
        
        style_pref = st.radio(
            "Style Preference",
            ["Western", "Eastern"],
            help="Choose your preferred fashion style"
        )
        
        occasion = st.radio(
            "Occasion",
            ["Casual", "Formal", "Academic"],
            help="What's the occasion for this outfit?"
        )
        
        use_weather_override = st.checkbox("Override Weather")
        weather_override = None
        
        if use_weather_override:
            weather_override = st.slider(
                "Temperature (°C)",
                min_value=-10,
                max_value=45,
                value=22
            )
        
        st.markdown("---")
        mood_opts = mood_controls(key_prefix="daily")
        st.markdown("---")
        
        if st.button("Generate outfit", type="primary", use_container_width=True):
            st.session_state.generate_outfit = True
            st.session_state.reimagine_step = 0
            st.session_state.daily_fetch = True
    
    # Main content
    if not st.session_state.get("generate_outfit"):
        st.markdown(
            '<div class="ado-features">'
            '<div><h4>Colors that go together</h4><p>Complementary and analogous pairs from the color wheel.</p></div>'
            '<div><h4>Made for you</h4><p>Your skin tone and body shape from your profile.</p></div>'
            '<div><h4>Dressed for the weather</h4><p>Fabric weight and layers for today\'s temperature.</p></div>'
            '<div><h4>Right for the occasion</h4><p>Casual, formal or academic, plus this season\'s trends.</p></div>'
            '<div><h4>Mood Match</h4><p>Tell us how you need to feel, or type your plan, and the colors follow: '
            'calm blues for an exam, navy for an interview, a bold red for a presentation.</p></div>'
            '</div>', unsafe_allow_html=True)
        st.info("Choose your occasion in the sidebar, then press **Generate outfit**.")
    else:
        if "reimagine_step" not in st.session_state:
            st.session_state.reimagine_step = 0
        # Only ask the API for a new outfit when Generate / Re-Imagine was pressed.
        # Other clicks (e.g. changing a sidebar option) just redraw the same outfit,
        # so the outfit history and Mood Check-in don't fill up with duplicates.
        if st.session_state.get("daily_fetch") or "daily_result" not in st.session_state:
            with st.spinner("🎨 Analyzing your wardrobe and generating the perfect outfit..."):
                st.session_state.daily_result = get_daily_outfit(
                    occasion,
                    style_pref,
                    weather_override,
                    reimagine_step=st.session_state.reimagine_step,
                    mood_opts=mood_opts,
                )
            st.session_state.daily_fetch = False
        outfit = st.session_state.daily_result
        
        if outfit.get("error"):
            st.error(outfit["error"])
            st.info("Add a few garments that match this style in My Wardrobe, then try again.")
        else:
            render_outfit_card(outfit)
            
            # Re-imagine button (2nd best, then 3rd best, etc.)
            if st.button("Show me another outfit"):
                st.session_state.reimagine_step = st.session_state.get("reimagine_step", 0) + 1
                st.session_state.daily_fetch = True
                st.rerun()


if __name__ == "__main__":
    main()


# ✅ frontend/pages/4_Daily_Outfit.py generated — Adorkable AI
