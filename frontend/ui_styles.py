"""
Shared Streamlit UI theme for Adorkable AI: "the fitting room".

Visual language comes from tailoring and textiles: a plum evening room,
garments on a rail with hang tags, a tailor's tape for scores, and fabric
swatches with a stitched edge for moods. Inject once per page after
st.set_page_config().

Fonts (Fraunces + Instrument Sans, SIL Open Font License) are bundled in
frontend/static/fonts and served by Streamlit (enableStaticServing), so the
app looks right offline too.
"""

from __future__ import annotations

import streamlit as st

# Brand + palette (kept in one place so pages can reuse them)
PALETTE = {
    "ink": "#1A1320",       # plum ink: page background
    "velvet": "#241B2C",    # surfaces
    "velvet_2": "#2C2236",  # raised surfaces
    "seam": "#3A2E45",      # borders and tracks
    "ivory": "#F4EDE6",     # main text
    "lilac": "#B3A6BD",     # secondary text
    "magenta": "#E23A8F",   # brand accent (replaced by the mood color in Mood Match)
    "violet": "#8E7CF0",    # secondary brand color, used sparingly
    "tape": "#EBCB6B",      # tailor's tape yellow
}

_THEME_CSS = """
<style>
@font-face {
  font-family: 'Fraunces';
  src: url('/app/static/fonts/fraunces.woff2') format('woff2');
  font-weight: 100 900; font-style: normal; font-display: swap;
}
@font-face {
  font-family: 'Fraunces';
  src: url('/app/static/fonts/fraunces-italic.woff2') format('woff2');
  font-weight: 100 900; font-style: italic; font-display: swap;
}
@font-face {
  font-family: 'Instrument Sans';
  src: url('/app/static/fonts/instrument-sans.woff2') format('woff2');
  font-weight: 400 700; font-stretch: 75% 100%; font-style: normal; font-display: swap;
}

:root {
  --ado-ink: #1A1320;
  --ado-velvet: #241B2C;
  --ado-velvet-2: #2C2236;
  --ado-seam: #3A2E45;
  --ado-ivory: #F4EDE6;
  --ado-lilac: #B3A6BD;
  --ado-violet: #8E7CF0;
  --ado-tape: #EBCB6B;

  --ado-accent: #E23A8F;          /* fills */
  --ado-accent-line: #F06AAE;     /* lines and text on dark */
  --ado-on-accent: #FFFFFF;       /* text on the accent fill */
  --ado-accent-soft: rgba(226, 58, 143, 0.14);

  /* names older pages still use */
  --ado-surface: var(--ado-velvet);
  --ado-surface-2: var(--ado-velvet-2);
  --ado-border: var(--ado-seam);
  --ado-text: var(--ado-ivory);
  --ado-muted: var(--ado-lilac);
  --ado-accent-glow: rgba(226, 58, 143, 0.30);

  --ado-serif: 'Fraunces', 'Iowan Old Style', Georgia, serif;
  --ado-sans: 'Instrument Sans', 'Segoe UI', system-ui, sans-serif;
}

/* ---------- Room ---------- */
.stApp {
  background:
    radial-gradient(900px 520px at 100% -8%, rgba(142, 124, 240, 0.10), transparent 65%),
    repeating-linear-gradient(45deg, rgba(255, 255, 255, 0.012) 0 2px, transparent 2px 7px),
    var(--ado-ink) !important;
}
html, body, [class*="css"], .stMarkdown, p, label, input, textarea, button, li {
  font-family: var(--ado-sans) !important;
}
.stMarkdown p, .stMarkdown li { line-height: 1.6; }

h1, h2, h3, h4,
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 {
  font-family: var(--ado-serif) !important;
  font-optical-sizing: auto;
  font-weight: 600 !important;
  letter-spacing: -0.015em;
  color: var(--ado-ivory) !important;
}
h1, .stMarkdown h1 { font-size: clamp(2.1rem, 3.6vw, 3rem) !important; line-height: 1.08 !important; }
h2, .stMarkdown h2 { font-size: 1.75rem !important; }
h3, .stMarkdown h3 { font-size: 1.35rem !important; }

.block-container {
  padding-top: 2.25rem !important;
  padding-bottom: 4rem !important;
  max-width: 1120px !important;
}
hr { border-color: var(--ado-seam) !important; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
  background: #150F1A !important;
  border-right: 1px solid var(--ado-seam);
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: var(--ado-lilac); font-size: 0.92rem; }
[data-testid="stSidebar"] h3 { font-size: 1.15rem !important; }
[data-testid="stSidebarNav"] a { border-radius: 8px; }
[data-testid="stSidebarNav"] a span { color: var(--ado-lilac) !important; }
[data-testid="stSidebarNav"] a:hover span { color: var(--ado-ivory) !important; }
[data-testid="stSidebarNav"] a[aria-current="page"] {
  background: var(--ado-velvet) !important;
  box-shadow: inset 3px 0 0 var(--ado-accent-line);
}
[data-testid="stSidebarNav"] a[aria-current="page"] span { color: var(--ado-ivory) !important; font-weight: 600; }

/* ---------- Buttons: pills, like a clothing tag toggle ---------- */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
  border-radius: 999px !important;
  border: 1px solid var(--ado-seam) !important;
  background: transparent !important;
  color: var(--ado-ivory) !important;
  font-weight: 600 !important;
  transition: border-color .15s ease, background-color .15s ease;
}
.stButton button:hover, .stDownloadButton button:hover {
  border-color: var(--ado-accent-line) !important;
  background: var(--ado-accent-soft) !important;
}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] {
  background: var(--ado-accent) !important;
  border-color: var(--ado-accent) !important;
  color: var(--ado-on-accent) !important;
  box-shadow: none !important;
}
.stButton button[kind="primary"] p { color: var(--ado-on-accent) !important; }
.stButton button[kind="primary"]:hover { filter: brightness(1.08); }
button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible,
[role="radio"]:focus-visible, [role="tab"]:focus-visible {
  outline: 2px solid var(--ado-accent-line) !important;
  outline-offset: 2px !important;
}

/* ---------- Inputs ---------- */
div[data-baseweb="input"] > div, div[data-baseweb="select"] > div, .stTextArea textarea {
  background: var(--ado-velvet) !important;
  border-color: var(--ado-seam) !important;
  border-radius: 10px !important;
}
.stTextArea textarea { color: var(--ado-ivory) !important; }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid var(--ado-seam); }
.stTabs [data-baseweb="tab"] {
  padding: 10px 14px !important; background: transparent !important;
  color: var(--ado-lilac) !important; border-radius: 8px 8px 0 0 !important;
}
.stTabs [data-baseweb="tab"] p { color: inherit !important; font-size: 0.95rem; }
.stTabs [aria-selected="true"] { color: var(--ado-ivory) !important; font-weight: 600 !important; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--ado-accent-line) !important; }

/* ---------- Surfaces ---------- */
[data-testid="stExpander"] details, [data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
  border-color: var(--ado-seam) !important;
  border-radius: 16px !important;
}
[data-testid="stExpander"] details { background: var(--ado-velvet) !important; }
[data-testid="stExpander"] summary p { font-weight: 600; }
[data-testid="stAlert"] {
  border-radius: 12px !important;
  background: var(--ado-velvet) !important;
  border: 1px solid var(--ado-seam) !important;
}
[data-testid="stAlert"] p { color: var(--ado-ivory) !important; }
[data-testid="stMetricValue"] {
  font-family: var(--ado-serif) !important;
  font-variant-numeric: tabular-nums;
  color: var(--ado-ivory) !important;
}
[data-testid="stMetricLabel"] p { color: var(--ado-lilac) !important; }
[data-testid="stCaptionContainer"], .stCaption { color: var(--ado-lilac) !important; }
[data-testid="stFileUploader"] section {
  border: 1px dashed var(--ado-seam) !important;
  border-radius: 14px !important;
  background: var(--ado-velvet) !important;
}

/* =====================================================================
   Fitting-room components (built by mood_ui.py)
   ===================================================================== */

/* Page heading: left aligned, one plain line under it */
.ado-head { margin: 0 0 1.9rem; }
.ado-head h1 { margin: 0 !important; padding: 0 !important; }
.ado-head p { margin: .45rem 0 0; color: var(--ado-lilac); font-size: 1.06rem; max-width: 62ch; }

/* Mood swatch: a fabric sample with a stitched edge */
.ado-swatch {
  display: grid; grid-template-columns: 148px 1fr;
  background: var(--ado-velvet); border: 1px solid var(--ado-seam);
  border-radius: 18px; overflow: hidden; margin: 0 0 1.6rem;
}
.ado-swatch__chip {
  position: relative; min-height: 168px;
  display: flex; align-items: flex-end; padding: 18px;
}
.ado-swatch__chip::after {
  content: ""; position: absolute; inset: 9px;
  border: 1.5px dashed rgba(255, 255, 255, 0.55); border-radius: 11px; pointer-events: none;
}
.ado-swatch__chip span { font-size: 2.1rem; line-height: 1; position: relative; z-index: 1; }
.ado-swatch__body { padding: 20px 24px 22px; }
.ado-swatch__body h3 { margin: 0 0 2px !important; padding: 0 !important; font-size: 1.6rem !important; }
.ado-swatch__goal { color: var(--ado-lilac); margin: 0 0 12px; }
.ado-swatch__facts { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 12px; }
.ado-fact {
  font-size: .82rem; padding: 4px 10px; border-radius: 999px;
  border: 1px solid var(--ado-seam); color: var(--ado-ivory); background: var(--ado-velvet-2);
}
.ado-fact b { font-weight: 600; }
.ado-swatch__why { margin: 0; max-width: 70ch; line-height: 1.6; }
.ado-swatch--compact .ado-swatch__chip { min-height: 112px; }
.ado-swatch--compact { grid-template-columns: 104px 1fr; margin-bottom: 1rem; }

/* The rail: garments hang from a bar, each with a hang tag */
.ado-rail { position: relative; padding-top: 30px; margin: 0 0 1.4rem; }
.ado-rail::before {
  content: ""; position: absolute; left: 0; right: 0; top: 6px; height: 5px; border-radius: 5px;
  background: linear-gradient(180deg, #d9d2dc 0%, #8f8597 100%);
  box-shadow: 0 2px 0 rgba(0, 0, 0, .35);
}
.ado-rail__items { display: flex; flex-wrap: wrap; gap: 22px 20px; }
.ado-hang { position: relative; width: 188px; }
.ado-hang::before {
  content: ""; position: absolute; left: 50%; top: -24px; width: 14px; height: 20px;
  transform: translateX(-50%); border: 2px solid #b8afbf; border-bottom: none;
  border-radius: 10px 10px 0 0;
}
.ado-hang__img {
  aspect-ratio: 1 / 1; border-radius: 14px; overflow: hidden;
  background: #EDEBE7; border: 1px solid var(--ado-seam);
}
.ado-hang__img img { width: 100%; height: 100%; object-fit: cover; display: block; }
.ado-tag {
  position: relative; margin: 10px 8px 0 18px; padding: 9px 12px 10px 22px;
  background: var(--ado-ivory); color: var(--ado-ink); border-radius: 4px 8px 8px 4px;
  transform: rotate(-1.2deg);
}
.ado-hang:nth-child(even) .ado-tag { transform: rotate(1deg); }
.ado-tag::before {
  content: ""; position: absolute; left: 7px; top: 50%; width: 7px; height: 7px; margin-top: -3.5px;
  border-radius: 50%; background: var(--ado-ink);
}
.ado-tag__name {
  font-family: var(--ado-serif); font-size: 1.02rem; font-weight: 600; line-height: 1.2;
  display: flex; align-items: center; gap: 7px;
}
.ado-tag__dot { width: 11px; height: 11px; border-radius: 50%; border: 1px solid rgba(0,0,0,.25); flex: none; display: inline-block; }
.ado-tag__meta { font-size: .78rem; color: #5b4f63; margin-top: 2px; }

/* Tailor's tape: the outfit score */
.ado-tape-wrap { margin: 0 0 1.8rem; }
.ado-tape-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 8px; }
.ado-tape-head h3 { margin: 0 !important; padding: 0 !important; font-size: 1.25rem !important; }
.ado-tape-score { font-family: var(--ado-serif); font-size: 2.4rem; font-weight: 600; line-height: 1; }
.ado-tape-score small { font-family: var(--ado-sans); font-size: .95rem; color: var(--ado-lilac); font-weight: 400; margin-left: 4px; }
.ado-tape {
  position: relative; height: 52px; border-radius: 6px; overflow: hidden;
  background:
    repeating-linear-gradient(90deg, rgba(26,19,32,.55) 0 1px, transparent 1px calc(100% / 21)) top / 100% 38% no-repeat,
    repeating-linear-gradient(90deg, rgba(26,19,32,.30) 0 1px, transparent 1px calc(100% / 105)) top / 100% 20% no-repeat,
    var(--ado-tape);
  box-shadow: inset 0 -2px 0 rgba(0,0,0,.18);
}
.ado-tape__nums { position: absolute; left: 0; right: 0; bottom: 6px; height: 16px; }
.ado-tape__nums span {
  position: absolute; transform: translateX(-50%); font-size: .72rem; font-weight: 600;
  color: rgba(26,19,32,.75); font-variant-numeric: tabular-nums;
}
.ado-tape__rest {
  position: absolute; top: 0; bottom: 0; right: 0;
  background: rgba(26, 19, 32, 0.58);
  animation: ado-measure 1.1s cubic-bezier(.2,.7,.2,1) both;
}
.ado-tape__mark {
  position: absolute; top: -2px; bottom: -2px; width: 4px; margin-left: -2px;
  background: var(--ado-accent); box-shadow: 0 0 0 2px rgba(26,19,32,.6);
  animation: ado-mark 1.1s cubic-bezier(.2,.7,.2,1) both;
}
/* Only a start frame: each bar animates from empty to the inline width/left it was given */
@keyframes ado-measure { from { width: 100%; } }
@keyframes ado-mark { from { left: 0; } }

/* Fit report: one quiet bar per factor */
.ado-fit { display: grid; gap: 12px; }
.ado-fit__row { display: grid; grid-template-columns: 1fr auto; gap: 4px 12px; align-items: baseline; }
.ado-fit__row span { font-size: .92rem; }
.ado-fit__row b { font-variant-numeric: tabular-nums; font-weight: 600; }
.ado-fit__track { grid-column: 1 / -1; height: 6px; border-radius: 6px; background: var(--ado-seam); overflow: hidden; }
.ado-fit__track i { display: block; height: 100%; background: var(--ado-lilac); border-radius: 6px; }
.ado-fit__row--mood .ado-fit__track i { background: var(--ado-accent-line); }

/* Stylist's note: the explanation, set like a magazine caption */
.ado-note p { font-family: var(--ado-serif); font-size: 1.12rem; line-height: 1.7; max-width: 62ch; margin: 0 0 .8rem; }
.ado-note .ado-note__weather { font-family: var(--ado-sans); font-size: .95rem; color: var(--ado-lilac); }
.ado-pill {
  display: inline-block; font-size: .8rem; padding: 3px 10px; border-radius: 999px;
  background: rgba(235, 203, 107, .14); color: var(--ado-tape); border: 1px solid rgba(235,203,107,.35);
  margin: 0 0 .9rem;
}

/* Home: mood swatch strip */
.ado-hero { padding: 1.2rem 0 2.2rem; }
.ado-hero h1 { font-size: clamp(2.6rem, 6vw, 4.6rem) !important; max-width: 14ch; margin: 0 !important; letter-spacing: -0.03em; }
.ado-hero p { font-size: 1.15rem; color: var(--ado-lilac); max-width: 56ch; margin: 1rem 0 0; }
.ado-strip { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 10px; margin: 2rem 0 0; }
.ado-strip div {
  position: relative; height: 128px; border-radius: 12px;
  padding: 12px; display: flex; align-items: flex-end;
  animation: ado-drop .6s cubic-bezier(.2,.8,.2,1) both;
}
.ado-strip div::after { content: ""; position: absolute; inset: 6px; border: 1px dashed rgba(255,255,255,.5); border-radius: 8px; }
.ado-strip span { position: relative; z-index: 1; font-size: .82rem; font-weight: 600; color: #fff; text-shadow: 0 1px 2px rgba(0,0,0,.45); }
@keyframes ado-drop { from { opacity: 0; transform: translateY(-14px); } to { opacity: 1; transform: none; } }
.ado-features { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 22px 40px; margin: .4rem 0 1rem; }
.ado-features h4 { margin: 0 0 4px !important; font-size: 1.12rem !important; }
.ado-features p { margin: 0; color: var(--ado-lilac); max-width: 46ch; }

@media (max-width: 760px) {
  .ado-swatch, .ado-swatch--compact { grid-template-columns: 1fr; }
  .ado-swatch__chip { min-height: 90px; }
  .ado-hang { width: calc(50% - 10px); }
  .ado-strip { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .ado-features { grid-template-columns: 1fr; }
}
@media (prefers-reduced-motion: reduce) {
  .ado-tape__rest, .ado-tape__mark, .ado-strip div { animation: none !important; }
}

/* ---------- Legacy classes used by Login, Profile and Wardrobe pages ---------- */
.profile-card, .auth-form, .info-box, .outfit-card {
  background: var(--ado-velvet) !important;
  border: 1px solid var(--ado-seam) !important;
  box-shadow: none !important;
  color: var(--ado-ivory) !important;
}
.profile-card p, .auth-form p, .profile-card h3, .auth-form h3, .info-box h3 { color: var(--ado-ivory) !important; }
.info-box span, .brand-tagline, .upload-section p { color: var(--ado-lilac) !important; }
.status-pending { background: var(--ado-velvet-2) !important; color: var(--ado-lilac) !important; }
.upload-section {
  background: var(--ado-velvet) !important; border: 1px solid var(--ado-seam) !important;
  border-left: 3px solid var(--ado-accent-line) !important; box-shadow: none;
  padding: 24px !important; border-radius: 14px !important; margin-bottom: 1rem !important;
  color: var(--ado-ivory) !important;
}
.upload-section h4 { color: var(--ado-ivory) !important; }
.ado-tip-panel {
  background: var(--ado-velvet) !important; border: 1px solid var(--ado-seam);
  padding: 16px !important; border-radius: 12px !important; color: var(--ado-ivory) !important;
}
.ado-tip-panel ul, .ado-tip-panel li { color: var(--ado-lilac) !important; }
.analysis-result {
  background: var(--ado-velvet-2) !important; color: var(--ado-ivory) !important;
  border: 1px solid var(--ado-seam); border-left: 3px solid var(--ado-accent-line) !important;
  padding: 22px !important; border-radius: 14px !important; margin: 16px 0 !important; box-shadow: none;
}
.brand-title { color: var(--ado-ivory) !important; -webkit-text-fill-color: var(--ado-ivory) !important; background: none !important; }
.divider-fancy { height: 1px; background: var(--ado-seam); margin: 2rem 0; border: none; }
.garment-item { background: var(--ado-velvet) !important; border-left: 3px solid var(--ado-accent-line); border-radius: 12px; }
.weather-card, .explanation-box {
  background: var(--ado-velvet) !important; border: 1px solid var(--ado-seam);
  border-radius: 12px; color: var(--ado-ivory) !important;
}
.ado-brand-stack { text-align: left; margin-bottom: 1.5rem; }
</style>
"""


def inject_app_theme(extra_css: str = "") -> None:
    """Apply global CSS (and make sure the backend is running). Called by every page."""
    from backend_launcher import ensure_backend
    ensure_backend()
    st.markdown(_THEME_CSS + (extra_css or ""), unsafe_allow_html=True)


def show_image(path, width="stretch", **kwargs) -> None:
    """
    st.image that works on Streamlit 1.40 (pinned in requirements.txt) and newer.
    Newer versions accept width="stretch"; 1.40 needs use_container_width=True.
    Extra arguments (caption, ...) are passed through.
    """
    if width != "stretch":
        st.image(path, width=width, **kwargs)
        return
    try:
        st.image(path, width="stretch", **kwargs)
    except Exception:
        st.image(path, use_container_width=True, **kwargs)


# =============================================================================
# Mood Match: the app's own colors follow the user's mood (branding layer)
# =============================================================================

def _hex_to_rgb(hex_color: str) -> tuple:
    h = (hex_color or PALETTE["magenta"]).lstrip("#")
    if len(h) != 6:
        h = PALETTE["magenta"].lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _luminance(rgb: tuple) -> float:
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def accent_tokens(accent_hex: str) -> dict:
    """
    Fill, line and on-fill colors for an accent. Dark accents (navy, burgundy)
    get a lighter line color so they stay visible on the plum background;
    light accents (yellow) get dark text on top of them.
    """
    r, g, b = _hex_to_rgb(accent_hex)
    lum = _luminance((r, g, b))
    if lum < 0.12:
        mix = 0.48
        lr, lg, lb = (int(c + (255 - c) * mix) for c in (r, g, b))
        line = f"#{lr:02X}{lg:02X}{lb:02X}"
    else:
        line = accent_hex
    on = PALETTE["ink"] if lum > 0.45 else "#FFFFFF"
    return {"fill": accent_hex, "line": line, "on": on, "soft": f"rgba({r}, {g}, {b}, 0.16)"}


def apply_mood_theme(accent_hex: str | None) -> None:
    """
    Re-tint the interface with the mood's color: calm blue on an exam day,
    navy for an interview, and so on. No mood keeps the magenta brand.
    """
    if not accent_hex:
        return
    t = accent_tokens(accent_hex)
    st.markdown(
        f"""
<style>
:root {{
  --ado-accent: {t['fill']};
  --ado-accent-line: {t['line']};
  --ado-on-accent: {t['on']};
  --ado-accent-soft: {t['soft']};
  --ado-accent-glow: {t['soft']};
}}
[data-testid="stSidebar"] {{ border-right: 2px solid {t['line']}66 !important; }}
</style>
""",
        unsafe_allow_html=True,
    )
