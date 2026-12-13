"""
Adorkable AI - Smart Combo Page

Find matching garments that work with a selected item.
"""

import sys
from pathlib import Path

import streamlit as st
import httpx

_FRONTEND = Path(__file__).resolve().parent.parent
if str(_FRONTEND) not in sys.path:
    sys.path.insert(0, str(_FRONTEND))

from ui_styles import inject_app_theme, apply_mood_theme, show_image
from mood_ui import mood_controls, mood_by_key, render_mood_card, color_swatch, page_head, garment_rail, stylist_note, fit_report

st.set_page_config(page_title="Smart Combo - Adorkable AI", page_icon="🎯")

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

def get_wardrobe():
    """Fetch wardrobe."""
    try:
        headers = {"Authorization": f"Bearer {st.session_state.user_token}"}
        response = httpx.get(f"{API_BASE}/wardrobe/", headers=headers)
        
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        st.error(f"Error fetching wardrobe: {e}")
        return []


def get_combos(item_id, occasion, style_pref, weather_override=None, mood_opts=None):
    """Get outfit combos for selected item."""
    try:
        headers = {"Authorization": f"Bearer {st.session_state.user_token}"}
        
        params = {
            "occasion": occasion,
            "style_pref": style_pref
        }
        
        if weather_override is not None:
            params["weather_override"] = weather_override
        # Mood Match
        for k in ("mood", "situation"):
            if (mood_opts or {}).get(k):
                params[k] = mood_opts[k]
        
        response = httpx.get(
            f"{API_BASE}/combo/{item_id}",
            headers=headers,
            params=params,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": response.json().get("detail", "Failed to get combos")}
    except Exception as e:
        return {"error": str(e)}


def resolve_image_path(path_str: str) -> str:
    if not path_str:
        return path_str
    p = Path(path_str)
    if p.is_absolute():
        return str(p)
    return str(PROJECT_ROOT / p)


def safe_image(image_path: str, width="stretch", color_hex=None, color_name=""):
    resolved = resolve_image_path(image_path)
    if resolved and Path(resolved).exists():
        show_image(resolved, width=width)
    elif color_hex:
        color_swatch(color_hex, color_name, height=80)
    else:
        st.caption("Image missing")


# =============================================================================
# UI
# =============================================================================

def main():
    page_head("Smart combo", "Pick one piece and see the best outfits you can build around it.")
    
    # Fetch wardrobe
    wardrobe = get_wardrobe()
    
    if not wardrobe:
        st.info("Your wardrobe is empty. Upload some garments first!")
        if st.button("Go to My Wardrobe"):
            st.switch_page("pages/3_My_Wardrobe.py")
        return
    
    # Sidebar - Selection and filters
    with st.sidebar:
        st.markdown("### Settings")
        
        occasion = st.selectbox(
            "Occasion",
            ["Casual", "Formal", "Academic", "Business", "Party", "Date Night"]
        )
        
        style_pref = st.radio(
            "Style Preference",
            ["Western", "Eastern"]
        )
        
        use_weather = st.checkbox("Override Weather")
        weather_override = None
        if use_weather:
            weather_override = st.slider("Temperature (°C)", -10, 45, 22)

        st.markdown("---")
        mood_opts = mood_controls(key_prefix="combo", allow_plan=False)
    
    # Main content
    st.markdown("### Choose a piece")
    st.caption("Hijabs, shoes and accessories are matched automatically, so pick a top, bottom, dress or outer layer.")
    
    # Create garment grid
    cols = st.columns(4)
    
    selected_item = None
    
    for i, garment in enumerate(wardrobe):
        with cols[i % 4]:
            with st.container():
                # Show image
                try:
                    safe_image(garment.get("image_path"), color_hex=garment.get("color_hex"),
                               color_name=garment.get("dominant_color", ""))
                except:
                    st.markdown(f"📷 {garment.get('category', 'Item')}")
                
                # Show details
                st.caption(f"{garment.get('dominant_color', 'Unknown')} {garment.get('category', 'Item')}")
                
                # Select button
                if st.button("Select", key=f"select_{garment['id']}", use_container_width=True):
                    st.session_state.selected_item_id = garment['id']
                    st.session_state.selected_item = garment
                    st.rerun()
    
    # Check if item selected
    if "selected_item_id" in st.session_state and st.session_state.selected_item_id:
        selected_item = st.session_state.get("selected_item")
        selected_id = st.session_state.selected_item_id
        
        st.markdown("---")
        st.markdown("## Your piece")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            if selected_item:
                try:
                    safe_image(selected_item.get("image_path"), color_hex=selected_item.get("color_hex"),
                               color_name=selected_item.get("dominant_color", ""))
                except:
                    st.markdown(f"📷 {selected_item.get('category', 'Item')}")
                
                st.markdown(f"**{selected_item.get('dominant_color', 'Unknown')} {selected_item.get('category', 'Item')}**")
        
        with col2:
            if st.button("Find matches", type="primary", use_container_width=True):
                with st.spinner("Finding perfect matches..."):
                    result = get_combos(selected_id, occasion, style_pref, weather_override, mood_opts)
                
                if result.get("error"):
                    st.error(f"❌ {result['error']}")
                else:
                    n_found = result.get('total_combos', 0)
                    st.caption(f"{n_found} outfit{'s' if n_found != 1 else ''} found."
                               + (" Showing the best five." if n_found > 5 else ""))
                    
                    combos = result.get("combos", [])
                    if combos and combos[0].get("mood"):
                        apply_mood_theme(mood_by_key(combos[0]["mood"]).get("accent"))
                    
                    if combos:
                        st.markdown("---")
                        st.markdown("### Best matches")
                        
                        for i, combo in enumerate(combos[:5]):  # Show top 5
                            with st.expander(f"Outfit {i+1}, score {combo.get('score', 0):.1f} of 105", expanded=i==0):
                                
                                garment_rail([combo.get(k) for k in ("hijab", "dress", "top", "bottom", "outerwear") if combo.get(k)])

                                # Why this works
                                stylist_note(combo.get("why_this_suits_you", ""))
                                if combo.get("mood"):
                                    render_mood_card(combo, compact=True)
                                
                                fit_report([
                                    ("Color harmony", combo.get("color_harmony", 0)),
                                    ("Skin tone", combo.get("skin_flattery", 0)),
                                    ("Body shape", combo.get("body_shape_score", 0)),
                                    ("Weather", combo.get("weather_score", 0)),
                                    ("Occasion", combo.get("occasion_score", 0)),
                                ], mood_row=("Mood fit", combo.get("mood_fit", 0)) if combo.get("mood") else None)
                    else:
                        st.info("No outfits found for this piece. Try another occasion, or pick a top, bottom or dress.")
        
        if st.button("Choose a different piece"):
            st.session_state.selected_item_id = None
            st.session_state.selected_item = None
            st.rerun()


if __name__ == "__main__":
    main()


# ✅ frontend/pages/6_Smart_Combo.py generated — Adorkable AI
