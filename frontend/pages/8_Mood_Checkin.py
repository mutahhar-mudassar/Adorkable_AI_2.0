"""
Adorkable AI - Mood Check-in Page (Mood Match)

End-of-day check-in: "How did you feel in today's outfit?"
Each rating is reinforcement: colors you felt good in are suggested more
often for that mood, and colors you felt bad in are suggested less.
"""

import sys
from pathlib import Path

import httpx
import plotly.graph_objects as go
import streamlit as st

_FRONTEND = Path(__file__).resolve().parent.parent
if str(_FRONTEND) not in sys.path:
    sys.path.insert(0, str(_FRONTEND))

from ui_styles import inject_app_theme
from mood_ui import get_mood_catalog, page_head

st.set_page_config(page_title="Mood Check-in - Adorkable AI", page_icon="🌙", layout="wide")
inject_app_theme()

API_BASE = "http://localhost:8006/api/v1"

FEELINGS = [(1, "😞", "Bad"), (2, "😕", "Not great"), (3, "😐", "Okay"), (4, "🙂", "Good"), (5, "😄", "Great")]

FAMILY_COLORS = {
    "navy": "#1E2A5A", "blue": "#3B82C4", "teal": "#14B8A6", "green": "#22A060",
    "yellow": "#EAB308", "orange": "#F97316", "red": "#C0262D", "pink": "#F472B6",
    "purple": "#8B5CF6", "brown": "#8B5A2B", "black": "#111111", "grey": "#8A8A8A",
    "white": "#F5F5F5", "beige": "#D8C3A5",
}


def check_auth():
    if "user_token" not in st.session_state or not st.session_state.user_token:
        st.error("Please log in first")
        st.stop()


check_auth()


def _headers():
    return {"Authorization": f"Bearer {st.session_state.user_token}"}


def get_pending():
    try:
        r = httpx.get(f"{API_BASE}/psychology/pending-checkins", headers=_headers(), timeout=15)
        return r.json() if r.status_code == 200 else []
    except Exception as e:
        st.error(f"Could not load outfits: {e}")
        return []


def send_checkin(log_id: int, feeling: int):
    try:
        r = httpx.post(f"{API_BASE}/psychology/checkin", headers=_headers(),
                       json={"outfit_log_id": log_id, "feeling": feeling}, timeout=15)
        return r.json() if r.status_code == 200 else {"error": r.json().get("detail", "Failed")}
    except Exception as e:
        return {"error": str(e)}


def get_insights():
    try:
        r = httpx.get(f"{API_BASE}/psychology/insights", headers=_headers(), timeout=15)
        return r.json() if r.status_code == 200 else {}
    except Exception:
        return {}


def family_chips(families):
    chips = "".join(
        f"<span style='display:inline-block;width:18px;height:18px;border-radius:50%;"
        f"background:{FAMILY_COLORS.get(f, '#888')};border:1px solid rgba(255,255,255,0.3);"
        f"margin-right:4px;vertical-align:middle;' title='{f}'></span>"
        for f in families
    )
    st.markdown(chips, unsafe_allow_html=True)


def main():
    page_head("Mood check-in", "How did you feel in today's outfit? Your answers teach Adorkable "
              "which colors really work for you.")

    if st.session_state.get("checkin_message"):
        st.success(st.session_state.pop("checkin_message"))

    tab1, tab2 = st.tabs(["Rate my outfits", "What Adorkable learned"])

    with tab1:
        pending = get_pending()
        if not pending:
            st.info("Nothing to rate yet. Turn on **Mood Match** on the Daily Outfit page, wear the outfit, "
                    "then come back tonight to say how it went.")
        for p in pending:
            with st.container(border=True):
                c1, c2 = st.columns([3, 2])
                with c1:
                    st.markdown(f"#### {p.get('mood_emoji', '')} {p.get('mood_label', '')}")
                    st.caption(f"{p.get('occasion', '')} day, {p.get('date', '')}")
                    st.write(p.get("summary") or "")
                    family_chips(p.get("color_families") or [])
                with c2:
                    st.caption("How did you feel?")
                    bcols = st.columns(5)
                    for i, (val, emo, lab) in enumerate(FEELINGS):
                        with bcols[i]:
                            if st.button(emo, key=f"feel_{p['outfit_log_id']}_{val}", help=lab,
                                         use_container_width=True):
                                res = send_checkin(p["outfit_log_id"], val)
                                if res.get("error"):
                                    st.error(res["error"])
                                else:
                                    st.session_state.checkin_message = f"{emo} {res.get('message', 'Saved!')}"
                                    st.rerun()

        st.markdown("---")
        st.markdown("### Why this works")
        st.write(
            "Color meanings are partly **learned associations**, and they differ from person to person. "
            "When you feel good in an outfit, that's **positive reinforcement**: Adorkable gives those "
            "colors a little more weight next time you choose the same mood. A bad day lowers them."
        )

    with tab2:
        data = get_insights()
        if not data or not data.get("total_checkins"):
            st.info("No check-ins yet. After a few ratings you'll see your personal color profile here.")
            return

        m1, m2 = st.columns(2)
        m1.metric("Check-ins", data["total_checkins"])
        avg = data.get("average_feeling")
        m2.metric("Average feeling", f"{avg:.1f} / 5" if avg else "-")

        for mood in data.get("moods", []):
            st.markdown(f"### {mood.get('emoji', '')} {mood.get('label', mood['mood'])}")
            colors = mood.get("colors", [])
            if not colors:
                continue
            fams = [c["color_family"] for c in colors]
            weights = [c["weight"] for c in colors]
            fig = go.Figure(go.Bar(
                x=weights, y=fams, orientation="h",
                marker_color=[FAMILY_COLORS.get(f, "#888") for f in fams],
                marker_line=dict(color="rgba(255,255,255,0.35)", width=1),
            ))
            fig.update_layout(
                height=60 + 34 * len(fams), margin=dict(l=10, r=10, t=10, b=10),
                xaxis=dict(range=[-1, 1], title="Less often  ←  your learned preference  →  more often",
                           zeroline=True, zerolinecolor="#B3A6BD", gridcolor="#3A2E45"),
                yaxis=dict(autorange="reversed"),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#F4EDE6", family="Instrument Sans, sans-serif"),
            )
            st.plotly_chart(fig, use_container_width=True)
            n = mood.get('checkins', 0)
            st.caption(f"{n} check-in{'s' if n != 1 else ''}, average feeling {mood.get('average_feeling') or '-'} out of 5")

        st.caption(get_mood_catalog().get("disclaimer", ""))


if __name__ == "__main__":
    main()
