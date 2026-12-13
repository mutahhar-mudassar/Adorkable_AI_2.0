"""
Adorkable AI - Weekly Planner Page

Plan your outfits for the entire week.
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
import httpx

_FRONTEND = Path(__file__).resolve().parent.parent
if str(_FRONTEND) not in sys.path:
    sys.path.insert(0, str(_FRONTEND))

from ui_styles import inject_app_theme
from mood_ui import get_mood_catalog, render_mood_card, color_swatch, garment_rail, page_head, stylist_note

st.set_page_config(page_title="Weekly Planner - Adorkable AI", page_icon="📅")

inject_app_theme()

API_BASE = "http://localhost:8006/api/v1"


def resolve_image_path(path_str: str) -> str:
    """Resolve DB-stored paths (relative to app root) for local display."""
    if not path_str:
        return path_str
    p = Path(path_str)
    if p.is_absolute():
        return str(p)
    # Assume relative to project root (adorkable_ai folder)
    project_root = Path(__file__).resolve().parent.parent.parent
    abs_path = project_root / p
    if abs_path.exists():
        return str(abs_path)
    return path_str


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

def get_weekly_plan(occasions, style_pref, situations=None):
    """Get weekly outfit plan."""
    try:
        headers = {"Authorization": f"Bearer {st.session_state.user_token}"}
        
        data = {
            "occasions": occasions,
            "style_pref": style_pref
        }
        # Mood Match: optional situation per day
        if situations and any(situations):
            data["situations"] = situations
        
        response = httpx.post(
            f"{API_BASE}/plan/weekly",
            headers=headers,
            json=data,
            timeout=90
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            error_detail = response.json().get("detail", f"HTTP {response.status_code}")
            return {"error": f"Failed to generate plan: {error_detail}"}
    except httpx.TimeoutException:
        return {"error": "Request timed out. The plan is taking too long to generate. Please try again or use Quick Plan."}
    except Exception as e:
        return {"error": str(e)}


def get_quick_plan():
    """Get quick weekly plan."""
    try:
        headers = {"Authorization": f"Bearer {st.session_state.user_token}"}
        response = httpx.get(f"{API_BASE}/plan/quick", headers=headers, timeout=60)
        
        if response.status_code == 200:
            return response.json()
        else:
            error_detail = response.json().get("detail", f"HTTP {response.status_code}")
            return {"error": f"Failed to load quick plan: {error_detail}"}
    except httpx.TimeoutException:
        return {"error": "Request timed out. Please try again."}
    except Exception as e:
        return {"error": str(e)}


# =============================================================================
# UI
# =============================================================================

def safe_image(image_path, width=80, color_hex=None, color_name=""):
    """Safely display an image with fallback (a color swatch when no photo).""" 
    try:
        resolved = resolve_image_path(image_path)
        if Path(resolved).exists():
            st.image(resolved, width=width)
            return True
        else:
            if color_hex:
                color_swatch(color_hex, color_name, height=70)
            else:
                st.caption("📷 No image")
            return False
    except:
        st.caption("📷 Error")
        return False


def render_day_outfit(day_plan, day_num):
    """One day of the plan: facts, garments on the rail, mood swatch, and the reason."""
    weather = day_plan.get("weather", {}) or {}
    facts = [f"<span class='ado-fact'>{day_plan.get('occasion', 'Casual')}</span>"]
    if day_plan.get("mood"):
        facts.append(f"<span class='ado-fact'>{day_plan.get('mood_emoji', '')} {day_plan.get('mood_label', '')}</span>")
    if weather:
        facts.append(f"<span class='ado-fact'>{weather.get('temp_c', 'N/A')}°C, {str(weather.get('condition', '')).lower()}</span>")
    facts.append(f"<span class='ado-fact'>Score <b>{day_plan.get('score', 0):.0f}</b> of 105</span>")
    if day_plan.get("trending"):
        facts.append("<span class='ado-fact'>On trend</span>")
    st.markdown(f"<div class='ado-swatch__facts'>{''.join(facts)}</div>", unsafe_allow_html=True)

    pieces = [day_plan.get(k) for k in ("hijab", "dress", "top", "bottom", "outerwear") if day_plan.get(k)]
    if pieces:
        garment_rail(pieces)
    else:
        st.caption("No outfit could be made for this day. Add more garments to your wardrobe.")

    if day_plan.get("mood"):
        render_mood_card(day_plan, compact=True)


def main():
    page_head("Weekly planner", "Seven days of outfits from your wardrobe, without wearing the same "
              "bottoms two days running.")
    
    # Tabs
    tab1, tab2 = st.tabs(["Plan my week", "Quick plan"])
    
    with tab1:
                
        # Occasion inputs for each day
        st.markdown("### Occasion for each day")
        
        occasions = []
        # The plan starts from today, so label each picker with its real day and date
        _today = datetime.now()
        days = [(_today + timedelta(days=i)).strftime("%A %d %b") for i in range(7)]
        
        cols = st.columns(4)
        for i, day in enumerate(days):
            with cols[i % 4]:
                occasion = st.selectbox(
                    day,
                    ["Casual", "Formal", "Academic", "Business", "Party", "Wedding", "Date Night"],
                    key=f"occasion_{i}"
                )
                occasions.append(occasion)
        
        # Mood Match: what's happening each day (optional)
        st.markdown("### What's happening each day")
        st.caption("Optional. Mood Match picks colors for how you need to feel that day.")
        situations_catalog = get_mood_catalog()["situations"]
        sit_options = [None] + [s["key"] for s in situations_catalog]
        sit_labels = {None: "Nothing special"} | {s["key"]: s["label"] for s in situations_catalog}
        situations = []
        mcols = st.columns(4)
        for i, day in enumerate(days):
            with mcols[i % 4]:
                situations.append(st.selectbox(
                    f"{day} situation", sit_options, format_func=lambda k: sit_labels[k],
                    key=f"situation_{i}",
                ))

        style_pref = st.radio(
            "Style Preference",
            ["Western", "Eastern"],
            horizontal=True
        )
        
        if st.button("Plan my week", type="primary", use_container_width=True):
            with st.spinner("🎨 Generating your weekly plan... This may take a moment."):
                plan_data = get_weekly_plan(occasions, style_pref, situations)
            
            if plan_data.get("error"):
                st.error(f"❌ {plan_data['error']}")
            else:
                                
                # Show stats
                stats = plan_data.get("stats", {})
                
                scol1, scol2, scol3, scol4 = st.columns(4)
                
                with scol1:
                    st.metric("Avg Score", f"{stats.get('average_score', 0):.1f}")
                with scol2:
                    st.metric("Trending Days", stats.get('trending_days', 0))
                with scol3:
                    st.metric("Unique Items", stats.get('unique_garments_used', 0))
                with scol4:
                    st.metric("Coverage", f"{stats.get('coverage_percentage', 0):.0f}%")
                
                # Show plan
                st.markdown("---")
                st.markdown("## Your week")
                
                plan = plan_data.get("plan", [])
                
                for i, day_plan in enumerate(plan):
                    title = f"{day_plan.get('day_name', f'Day {i+1}')} {day_plan.get('date', '')[-5:]}"
                    if day_plan.get("mood"):
                        title += f"  {day_plan.get('mood_emoji', '')} {day_plan.get('situation_label') or day_plan.get('mood_label', '')}"
                    with st.expander(title, expanded=i == 0):
                        render_day_outfit(day_plan, i+1)
                        if day_plan.get("why_this_suits_you"):
                            stylist_note(day_plan["why_this_suits_you"], weather=day_plan.get("weather_explanation", ""))
                
                # Download option
                st.markdown("---")
                plan_text = (
                    f"Adorkable AI - Weekly Outfit Plan\n"
                    f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
                    f"Stats:\n"
                    f"- Average Score: {stats.get('average_score', 0):.1f}/105\n"
                    f"- Trending Days: {stats.get('trending_days', 0)}\n"
                    f"- Unique Items Used: {stats.get('unique_garments_used', 0)}\n\n"
                    f"Daily Outfits:\n"
                )
                
                for day_plan in plan:
                    day_name = day_plan.get('day_name', 'Day')
                    date_str = day_plan.get('date', '')
                    occasion = day_plan.get('occasion', 'Casual')
                    score = day_plan.get('score', 0)
                    
                    plan_text += f"\n{day_name} ({date_str}) - {occasion}\n"
                    if day_plan.get("mood"):
                        plan_text += f"Mood Match: {day_plan.get('mood_label', '')}"
                        if day_plan.get("situation_label"):
                            plan_text += f" ({day_plan['situation_label']})"
                        plan_text += "\n"
                    plan_text += f"Score: {score:.1f}\n"
                    
                    items = []
                    # Add hijab first if present
                    if day_plan.get("hijab"):
                        hijab_color = day_plan["hijab"].get('dominant_color', 'Unknown')
                        items.append(f"{hijab_color} Hijab")
                    
                    for key in ["top", "bottom", "dress", "outerwear"]:
                        item = day_plan.get(key)
                        if item:
                            color = item.get('dominant_color', 'Unknown')
                            cat = item.get('category', 'Item')
                            items.append(f"{color} {cat}")
                    
                    if items:
                        plan_text += f"Outfit: {' + '.join(items)}\n\n"
                
                st.download_button(
                    "Download plan as text",
                    plan_text,
                    file_name="weekly_plan.txt",
                    mime="text/plain"
                )
    
    with tab2:
        st.caption("A ready-made week: mostly casual, with academic and formal days mixed in.")
        
        if st.button("Make a quick plan", type="primary", use_container_width=True):
            with st.spinner("Generating quick plan..."):
                plan_data = get_quick_plan()
            
            if plan_data.get("error"):
                st.error(f"❌ {plan_data['error']}")
            else:
                                
                stats = plan_data.get("stats", {})
                
                scol1, scol2 = st.columns(2)
                with scol1:
                    st.metric("Average Score", f"{stats.get('average_score', 0):.1f}")
                with scol2:
                    st.metric("Trending Days", stats.get('trending_days', 0))
                
                plan = plan_data.get("plan", [])
                
                for i, day_plan in enumerate(plan):
                    with st.expander(f"{day_plan.get('day_name', f'Day {i+1}')} {day_plan.get('date', '')[-5:]}", expanded=i == 0):
                        render_day_outfit(day_plan, i+1)


if __name__ == "__main__":
    main()


# ✅ frontend/pages/5_Weekly_Planner.py generated — Adorkable AI
