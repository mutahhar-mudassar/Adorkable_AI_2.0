"""
Adorkable AI - Streamlit Frontend Main Entry

Fashion Intelligence Platform - Your Personal AI Stylist
"""

import streamlit as st
import httpx

from ui_styles import inject_app_theme
from mood_ui import get_mood_catalog

# Page config
st.set_page_config(
    page_title="Adorkable AI",
    page_icon="👗",
    layout="wide",
    initial_sidebar_state="expanded"
)

inject_app_theme()

# API base URL
API_BASE = "http://localhost:8006/api/v1"


# =============================================================================
# Session State Initialization
# =============================================================================

def init_session_state():
    """Initialize session state variables."""
    if "user_token" not in st.session_state:
        st.session_state.user_token = None
    if "user_email" not in st.session_state:
        st.session_state.user_email = None
    if "user_city" not in st.session_state:
        st.session_state.user_city = None


init_session_state()


# =============================================================================
# Authentication Check
# =============================================================================

def check_auth():
    """Check if user is authenticated."""
    return st.session_state.user_token is not None


# =============================================================================
# Sidebar Navigation
# =============================================================================

def render_sidebar():
    """Render navigation sidebar."""
    with st.sidebar:
        st.markdown("### Adorkable AI")
        
        if check_auth():
            st.caption(f"Signed in as {st.session_state.user_email}")
            
            st.page_link("pages/1_Register_Login.py", label="Account", icon="🔐")
            st.page_link("pages/2_My_Profile.py", label="My Profile", icon="👤")
            st.page_link("pages/3_My_Wardrobe.py", label="My Wardrobe", icon="👚")
            st.page_link("pages/4_Daily_Outfit.py", label="Daily Outfit", icon="✨")
            st.page_link("pages/5_Weekly_Planner.py", label="Weekly Planner", icon="📅")
            st.page_link("pages/6_Smart_Combo.py", label="Smart Combo", icon="🎯")
            st.page_link("pages/7_Analytics.py", label="Analytics", icon="📊")
            st.page_link("pages/8_Mood_Checkin.py", label="Mood Check-in", icon="🌙")
            
            st.markdown("---")
            if st.button("Sign out", use_container_width=True):
                st.session_state.user_token = None
                st.session_state.user_email = None
                st.session_state.user_city = None
                st.rerun()
        else:
            st.caption("You're not signed in.")
            st.page_link("pages/1_Register_Login.py", label="Sign in or create an account", icon="🔐")


# =============================================================================
# Main Content
# =============================================================================

def render_hero():
    """Hero: the question the app answers, and the seven mood swatches."""
    moods = get_mood_catalog()["moods"]
    chips = "".join(
        f'<div style="background:{m["accent"]};animation-delay:{i * 70}ms"><span>{m["label"].split(" / ")[0]}</span></div>'
        for i, m in enumerate(moods)
    )
    st.markdown(
        '<div class="ado-hero">'
        '<h1>What should I wear today?</h1>'
        '<p>Adorkable picks outfits from clothes you already own, for the weather, the occasion, '
        'and how you need to feel. Pick a mood and the colors follow.</p>'
        f'<div class="ado-strip" aria-label="Mood Match colors">{chips}</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_features():
    """What the app does, in plain words."""
    st.markdown("## How Adorkable picks your outfit")
    st.markdown(
        '<div class="ado-features">'
        '<div><h4>From your own wardrobe</h4><p>Photograph your clothes once. Colors and garment types '
        'are recognised for you.</p></div>'
        '<div><h4>Colors that go together</h4><p>Color-wheel harmony, plus the shades that suit '
        'your skin tone.</p></div>'
        '<div><h4>Dressed for the weather</h4><p>Live weather decides fabric weight and whether you '
        'need a layer.</p></div>'
        '<div><h4>Mood Match</h4><p>Color psychology for your day: navy for an interview, calm blues '
        'for an exam, a bold red for a presentation. Rate the outfit in the evening and it learns '
        'what works for you.</p></div>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_logged_in_dashboard():
    """Render dashboard for logged-in users."""
    st.markdown(f"## Welcome back")
    st.caption(st.session_state.user_email)
    
    # Fetch dashboard summary
    try:
        headers = {"Authorization": f"Bearer {st.session_state.user_token}"}
        response = httpx.get(f"{API_BASE}/analytics/dashboard-summary", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            
            # Display stats
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Wardrobe Items", data.get("total_items", 0))
            
            with col2:
                fav_color = data.get("favorite_color", "N/A")
                st.metric("Favorite Color", fav_color)
            
            with col3:
                last_score = data.get("last_outfit_score")
                if last_score:
                    st.metric("Last Outfit Score", f"{last_score:.1f}")
                else:
                    st.metric("Last Outfit Score", "N/A")
            
            with col4:
                st.metric("Mood Match", "On")
            
            # Quick actions
            st.markdown("")
            
            qcol1, qcol2, qcol3 = st.columns(3)
            
            with qcol1:
                if st.button("Get today's outfit", type="primary", use_container_width=True):
                    st.switch_page("pages/4_Daily_Outfit.py")
            
            with qcol2:
                if st.button("Open my wardrobe", use_container_width=True):
                    st.switch_page("pages/3_My_Wardrobe.py")
            
            with qcol3:
                if st.button("Rate today's outfit", use_container_width=True):
                    st.switch_page("pages/8_Mood_Checkin.py")
    except Exception as e:
        st.error(f"Could not load dashboard: {e}")


def render_login_prompt():
    """Call to action for guests."""
    col1, _ = st.columns([1, 2])
    with col1:
        if st.button("Sign in or create an account", use_container_width=True, type="primary"):
            st.switch_page("pages/1_Register_Login.py")


# =============================================================================
# Main
# =============================================================================

def main():
    """Main application entry."""
    render_sidebar()
    
    render_hero()
    if check_auth():
        render_logged_in_dashboard()
    else:
        render_login_prompt()
    st.markdown("")
    render_features()

    st.markdown("---")
    st.caption("Adorkable AI, version 2 with Mood Match")


if __name__ == "__main__":
    main()


# ✅ frontend/app.py generated — Adorkable AI
