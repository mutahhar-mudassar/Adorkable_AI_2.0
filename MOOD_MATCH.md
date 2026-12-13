# Mood Match: Color Psychology in Adorkable AI

Version 1 of Adorkable AI used **color theory** to choose outfits that *match*.
Mood Match adds **color psychology**, so outfits also fit **how the user needs to feel or be seen today**.

> The color wheel decides what matches. Color psychology decides what fits the day.

Mood Match is **opt-in**. If the user doesn't choose a mood or situation, the app works exactly as before.

---

## What the user can do

| Feature | Where | What happens |
|---|---|---|
| **Pick a mood** | Daily Outfit / Smart Combo sidebar → *How I want to feel* | Outfits are re-ranked toward that mood's colors |
| **Pick a situation** | Daily Outfit / Smart Combo sidebar → *What's happening today*, and per day in Weekly Planner | Situation → mood (e.g. Exam day → Calm) |
| **Type today's plan** | Daily Outfit sidebar → *Type my plan* | "Viva at 10am, dinner at 8" → detects *Presentation* (and *Dinner*), dresses for the most important one |
| **App colors change with the mood** | Daily Outfit / Smart Combo | Calm blue on exam days, navy for interviews, red for presentations (the branding layer) |
| **Cultural layer** | Weddings / Eid | Avoids white as a main color (worn at funerals in Pakistan), prefers jewel tones |
| **Hijab color** | Female users | Picks the hijab whose color best fits the mood |
| **Evening check-in** | New page **🌙 Mood Check-in** | "How did you feel?" (1–5). Good days reinforce those colors for that mood; bad days weaken them |
| **What Adorkable learned** | Mood Check-in → second tab | Chart of the user's learned color preferences per mood |

## Moods and situations

| Mood | Colors | Psychology |
|---|---|---|
| 💪 Confident | Deep red / maroon accent, black | Warm, strong colors raise arousal and draw attention |
| 🧘 Calm / Focused | Blue, soft green, muted tones | Cool, soft colors lower arousal |
| 🤝 Trustworthy | Navy, grey, white | Blue is commonly linked with competence and reliability |
| 😊 Approachable | Peach, soft yellow, blush | Soft light warm tones read as friendly |
| 🍷 Warm / Attractive | Burgundy, wine, dusty pink | Deep warm reds feel intimate |
| ☀️ Uplifted | One bright piece: yellow, coral | Bright colors add energy on grey days |
| 🎉 Festive | Emerald, ruby, sapphire, gold | Jewel tones signal celebration |

| Situation | Mood |
|---|---|
| Important meeting / Interview | Trustworthy |
| Presentation / Viva | Confident |
| Deadline / Exam day | Calm |
| First day / Meeting new people | Approachable |
| Dinner / Date | Warm |
| Party / Celebration | Festive |
| Wedding / Eid | Festive + avoid white |
| Gloomy or rainy day | Uplifted |

The plan detector understands English and common Roman Urdu words (shaadi, mehndi, baraat, walima, nikkah, dawat, Eid…).

## How scoring works

With a mood active:

```
final score = existing score × 0.80  +  Mood Fit × 20  −  10 (only if a cultural rule is broken)
```

- The existing factors (color harmony, skin tone, body shape, weather, occasion, trends) still count for 80%.
- **Mood Fit** (0–100%) adds up to 20 points. The maximum stays at 105, so gauges, logs and charts are unchanged.
- For *Calm* and *Trustworthy* the whole outfit should carry the feeling (average of pieces).
  For *Confident*, *Warm*, *Uplifted* and *Festive* one strong accent piece is enough.
- **Reinforcement:** each check-in changes the user's weight for each color family in that outfit by
  `0.2 × (feeling − 3) / 2`, kept between −1 and +1. These weights add up to ±0.15 to future Mood Fit scores.

Color effects are tendencies, not guarantees, and they differ between people and cultures. That is exactly why the app learns each user's own associations.

---

## Files

**New**
- `backend/engine/color_psychology.py`: moods, situations, mood-fit scoring, cultural rules, reinforcement update
- `backend/engine/situation_detector.py`: reads a typed day plan (English + Roman Urdu), picks the mood
- `backend/engine/mood_match.py`: re-ranks the outfits the existing engine already produced
- `backend/routers/psychology.py`: `/api/v1/psychology/*` endpoints
- `frontend/mood_ui.py`: shared mood picker, "Why these colors" card, color swatches
- `frontend/pages/8_Mood_Checkin.py`: evening check-in + learned preferences
- `tests/test_color_psychology.py`, `tests/test_mood_match_api.py`: 37 tests

**Changed**
- `backend/database.py`: `outfit_logs` gets `mood`, `situation`, `color_families`, `summary`
  (added automatically to existing databases on startup); new tables `mood_checkins`, `color_affinities`
- `backend/routers/recommendations.py`, `planner.py`, `combo.py`: optional mood / situation / day plan inputs, extra response fields
- `backend/engine/weekly_planner.py`: optional per-day mood
- `backend/routers/helpers.py`: hijab chosen by mood when a mood is set
- `backend/main.py`: registers the psychology router
- `frontend/pages/4_Daily_Outfit.py`, `5_Weekly_Planner.py`, `6_Smart_Combo.py`, `app.py`, `ui_styles.py`: Mood Match UI
- `requirements.txt`: adds `email-validator` and `greenlet` (both were already needed but missing)

## API

| Method | Path | Body / query |
|---|---|---|
| `POST` | `/api/v1/recommend/daily` | adds optional `mood`, `situation`, `day_plan` |
| `POST` | `/api/v1/plan/weekly` | adds optional `situations: [7 × key or null]` |
| `GET` | `/api/v1/combo/{item_id}` | adds optional `mood`, `situation` query params |
| `GET` | `/api/v1/psychology/moods` | moods + situations (public) |
| `POST` | `/api/v1/psychology/detect` | `{text}` → detected situations + mood |
| `GET` | `/api/v1/psychology/pending-checkins` | recent Mood Match outfits not yet rated |
| `POST` | `/api/v1/psychology/checkin` | `{outfit_log_id, feeling: 1-5, note?}` |
| `GET` | `/api/v1/psychology/insights` | learned color preferences per mood |

## Other fixes made along the way

- **Starter wardrobe crash:** users with fewer than 3 garments got a server error on Daily Outfit / Weekly Planner / Smart Combo / Analytics,
  because the code passed a `search_tags` field that `GarmentItem` doesn't have (and `recommendations.py` used `json` without importing it).
- **Eastern outfits:** the scorer only recognised `ethnic_top` / `ethnic_bottom`, but outfits are built from `traditional_top` / `traditional_bottom`,
  so Eastern outfits came back with no top or bottom.
- **Daily Outfit regenerated on every click:** any sidebar change re-generated and re-logged an outfit. It now only generates on *Generate outfit* or *Show me another outfit*.
- **Weekly Planner day labels:** the plan starts from today, but the pickers were labelled Monday–Sunday. They now show the real day and date.
- **Images on Streamlit 1.40:** `st.image(width="stretch")` only works on newer Streamlit; every page now uses a helper that works on both.

## Run the tests

```bash
pytest -v tests/test_color_psychology.py tests/test_mood_match_api.py
```

---

## Interface design: "the fitting room"

Version 2 also redesigns the interface around tailoring and textiles, so the app looks like a stylist's fitting room rather than a generic dashboard.

| Element | Where | Idea |
|---|---|---|
| **Clothes rail with hang tags** | Daily Outfit, Weekly Planner, Smart Combo | Each garment hangs from a rail; its tag shows the color, the piece and the hex code |
| **Tailor's tape** | Daily Outfit score | The score is measured on a yellow tape (0–105); the mark slides to the score once after *Generate outfit* |
| **Fabric swatch with a stitched edge** | Mood Match card, home page | The mood is shown as a fabric sample in its color |
| **Fit report** | Daily Outfit, Smart Combo | One quiet bar per scoring factor; Mood fit uses the mood color |

**Palette:** plum ink `#1A1320` (background), velvet `#241B2C` (surfaces), seam `#3A2E45` (borders),
ivory `#F4EDE6` (text), lilac `#B3A6BD` (secondary text), brand magenta `#E23A8F`, tape yellow `#EBCB6B`.
With Mood Match on, the mood color replaces magenta across the page (dark mood colors get a lighter line color so they stay visible).

**Type:** Fraunces (titles, garment names, the stylist's note) and Instrument Sans (everything else).
Both fonts are bundled in `frontend/static/fonts/` (SIL Open Font License) and served by Streamlit
(`enableStaticServing = true` in `.streamlit/config.toml`), so the app looks the same offline.

Files: `frontend/ui_styles.py` (theme), `frontend/mood_ui.py` (components), `.streamlit/config.toml` and
`frontend/.streamlit/config.toml` (palette + static serving), `frontend/static/fonts/`.
Motion is limited to the tape and the home-page swatches, and is turned off for users who prefer reduced motion.
