from backend.engine.color_psychology import (
    MOODS, SITUATIONS, color_family, garment_mood_score, hex_to_hsl,
    is_white, mood_fit_score, update_affinity,
)
from backend.engine.situation_detector import detect_situations, resolve_mood

NAVY = {"color_hex": "#1F2A44", "dominant_color": "Navy Blue", "category": "top"}
BEIGE = {"color_hex": "#D8C3A5", "dominant_color": "Beige", "category": "bottom"}
RED = {"color_hex": "#B3122E", "dominant_color": "Crimson Red", "category": "top"}
NEON = {"color_hex": "#FF3D00", "dominant_color": "Neon Orange", "category": "top"}
SKY = {"color_hex": "#9CC3E6", "dominant_color": "Sky Blue", "category": "top"}
WHITE = {"color_hex": "#FAFAF7", "dominant_color": "Off White", "category": "traditional_top"}
EMERALD = {"color_hex": "#0F7A4D", "dominant_color": "Emerald", "category": "traditional_top"}
GREY_DARK = {"color_hex": "#3A3A3A", "dominant_color": "Charcoal", "category": "bottom"}
YELLOW = {"color_hex": "#F5C518", "dominant_color": "Mustard Yellow", "category": "top"}


def test_hsl_basic():
    h, s, l = hex_to_hsl("#FF0000")
    assert round(h) == 0 and round(s) == 100 and round(l) == 50


def test_every_situation_maps_to_a_real_mood():
    for sit in SITUATIONS.values():
        assert sit["mood"] in MOODS


def test_trustworthy_prefers_navy_over_neon():
    a = mood_fit_score([NAVY, BEIGE], "trustworthy")["score"]
    b = mood_fit_score([NEON, BEIGE], "trustworthy")["score"]
    assert a > b


def test_calm_prefers_soft_blue_over_loud_red():
    assert garment_mood_score(SKY["color_hex"], SKY["dominant_color"], "calm") > \
        garment_mood_score(NEON["color_hex"], NEON["dominant_color"], "calm")


def test_confident_accent_piece_is_enough():
    with_red = mood_fit_score([RED, GREY_DARK], "confident")["score"]
    all_neutral = mood_fit_score([BEIGE, GREY_DARK], "confident")["score"]
    assert with_red > all_neutral


def test_uplifted_likes_one_bright_piece():
    assert mood_fit_score([YELLOW, GREY_DARK], "uplifted")["score"] > \
        mood_fit_score([GREY_DARK, BEIGE], "uplifted")["score"]


def test_wedding_white_gets_cultural_flag():
    res = mood_fit_score([WHITE, BEIGE], "festive", situation="wedding_eid")
    assert res["cultural_flags"]
    res2 = mood_fit_score([EMERALD, BEIGE], "festive", situation="wedding_eid")
    assert not res2["cultural_flags"]
    assert res2["score"] > res["score"]


def test_white_detection():
    assert is_white("#FFFFFF") and is_white("#ABCDEF", "Ivory")
    assert not is_white("#1F2A44")


def test_families():
    assert color_family("#1F2A44", "Navy Blue") == "navy"
    assert color_family("#B3122E") == "red"
    assert color_family("#000000") == "black"


def test_score_range_and_explanation():
    for mood in MOODS:
        r = mood_fit_score([NAVY, RED, YELLOW], mood)
        assert 0.0 <= r["score"] <= 1.0
        assert r["explanation"]


def test_unknown_mood_is_neutral():
    assert mood_fit_score([NAVY], "nonsense")["score"] == 0.5


def test_reinforcement_update_and_clamp():
    w = update_affinity({}, ["navy", "navy", "grey"], feeling=5)
    assert w["navy"] > 0 and w["grey"] > 0
    w = update_affinity({"red": 0.0}, ["red"], feeling=1)
    assert w["red"] < 0
    w = {"navy": 0.95}
    for _ in range(10):
        w = update_affinity(w, ["navy"], feeling=5)
    assert w["navy"] == 1.0
    assert update_affinity({"x": 0.3}, ["x"], feeling=3) == {"x": 0.3}


def test_personal_affinity_boosts_score():
    base = mood_fit_score([NAVY, BEIGE], "calm")["score"]
    boosted = mood_fit_score([NAVY, BEIGE], "calm", affinity={"navy": 1.0, "brown": 1.0})
    assert boosted["score"] > base and boosted["personal_boost"] > 0


# ---------------- situation detector ----------------

def test_detect_viva_and_dinner():
    res = detect_situations("Viva at 10am, then dinner with family at 8pm")
    sits = [r["situation"] for r in res]
    assert sits[0] == "presentation"
    assert "dinner_date" in sits
    assert res[0]["time"] == "10:00 am"


def test_roman_urdu_wedding_wins():
    res = detect_situations("quiz in the morning, cousin ki shaadi tonight")
    assert res[0]["situation"] == "wedding_eid"


def test_due_date_is_not_a_date():
    sits = [r["situation"] for r in detect_situations("assignment submission date is today")]
    assert "dinner_date" not in sits
    assert "deadline_exam" in sits


def test_numbers_without_time_signal_are_ignored():
    res = detect_situations("presentation with 3 slides")
    assert res[0]["time"] is None


def test_resolve_order():
    assert resolve_mood(mood="calm", day_plan="viva at 10")["mood"] == "calm"
    assert resolve_mood(situation="important_meeting")["mood"] == "trustworthy"
    r = resolve_mood(day_plan="job interview at 11")
    assert r["mood"] == "trustworthy" and r["source"] == "day_plan"


def test_no_input_means_no_mood_only_suggestion():
    r = resolve_mood(occasion="Academic")
    assert r["mood"] is None and r["suggested_mood"] == "calm"
    r = resolve_mood(weather_condition="Light rain")
    assert r["mood"] is None and r["suggested_mood"] == "uplifted"


def test_explanation_grammar_and_honest_tip():
    peach = {"color_hex": "#F7C6A3", "dominant_color": "Peach", "category": "top"}
    r = mood_fit_score([peach, BEIGE], "approachable")
    assert "an approachable look" in r["explanation"]
    # Nothing red in the outfit -> no claim about red, a tip instead
    r = mood_fit_score([SKY, BEIGE], "confident")
    assert "add deep red" in r["explanation"].lower()


def test_cultural_flag_not_duplicated_in_explanation():
    r = mood_fit_score([WHITE, BEIGE], "festive", situation="wedding_eid")
    assert r["cultural_flags"] and "funeral" not in r["explanation"]


def test_beige_is_its_own_family():
    assert color_family("#D8C3A5", "Beige") == "beige"
    assert color_family("#E8DCC4") == "beige"
