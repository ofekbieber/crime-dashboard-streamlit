"""
The right-to-left layer (crimeviz/bidi.py, 9.12). Plotly draws its text in SVG with a left-to-right base, and a
right-to-left page reorders signed numbers, ranges and labels such as Q4 2023 unless they are isolated. These
tests pin what the layer does to strings; the browser check (tests/browser_check.py) and the hover check read
the real tooltips on screen.
"""
from crimeviz import bidi
from crimeviz.charts import q3 as C3

LRI, RLI, PDI = bidi.LRI, bidi.RLI, bidi.PDI


def plain(s):
    return s.translate({c: None for c in (0x2066, 0x2067, 0x2068, 0x2069)})


def test_pieces_are_isolated():
    assert bidi.line("השינוי: −20%") == RLI + "השינוי: " + LRI + "−20%" + PDI + PDI
    assert LRI + "25.0–27.3" + PDI in bidi.line("טווח: 25.0–27.3")
    assert LRI + "Q4 2023" + PDI in bidi.line("Q4 2023: פי 3.6")
    assert LRI + "Q1–Q3" + PDI in bidi.line("ברבעונים Q1–Q3")
    assert LRI + "'21" + PDI in bidi.line("Q1: '21 מול '22")
    assert LRI + "×2.9" + PDI in bidi.line("גדול ×2.9 מהרגיל")


def test_plain_numbers_and_words_are_left_alone():
    # an unsigned number sits correctly in a right-to-left line on its own; only the line gets a base direction
    assert bidi.line("31 רשויות") == RLI + "31 רשויות" + PDI
    assert bidi.line("1,234") == "1,234"
    assert bidi.line("abc-1 2024") == "abc-1 2024"


def test_idempotent():
    for s in ("טווח 95%: %{customdata[5]:.1f}–%{customdata[6]:.1f}", "אחר כך (Q1 2024–Q3 2024): -15%", "<b>%{text}</b> · מחוז",
              "שיעור: 26.1<br>טווח: 25.0–27.3<extra></extra>"):
        once = bidi.text(s)
        assert bidi.text(once) == once
        assert plain(once) == s


def test_placeholder_range_is_one_piece():
    out = bidi.line("טווח 95%: %{customdata[5]:.1f}–%{customdata[6]:.1f}")
    assert out.count(LRI) == 1 and LRI + "%{customdata[5]:.1f}–%{customdata[6]:.1f}" + PDI in out


def test_text_keeps_extra_and_tags():
    out = bidi.text("<b>גן יבנה</b> · מועצה<br>שינוי: +5%<extra>x</extra>")
    assert out.endswith("<extra>x</extra>") and "<br>" in out and "<b>" in out
    assert out.split("<br>")[0].startswith(RLI)


def test_html_does_not_touch_markup():
    s = '<span style="margin:-0.5rem;color:#888">(12 סוגים) −3%</span>'
    out = bidi.html(s)
    assert 'style="margin:-0.5rem;color:#888"' in out and LRI + "−3%" + PDI in out
    assert bidi.html("[קישור](https://x.org/a-1)") == "[קישור](https://x.org/a-1)"
    assert bidi.html("**+33%** מעל") == "**" + LRI + "+33%" + PDI + "** מעל"


def test_figure_reaches_every_text_field():
    fig = {"data": [{"type": "scatter", "name": "קו מגמה", "x": [1], "y": [2], "hovertemplate": "שינוי: %{customdata[0]}<br>−4%<extra></extra>",
                     "customdata": [["−4%"]], "text": ["Q4 2023"]}],
           "layout": {"title": {"text": "כותרת −2%"}, "xaxis": {"title": {"text": "ב-Q4 2023, ביחס לצפוי"}, "ticktext": ["−10%", "רגיל"]},
                      "annotations": [{"text": "+5% מעל"}], "legend": {"title": {"text": "קבוצה"}}}}
    out = bidi.figure(fig)
    t = out["data"][0]
    assert t["name"] == RLI + "קו מגמה" + PDI
    assert LRI + "−4%" + PDI in t["hovertemplate"] and t["customdata"][0][0] == LRI + "−4%" + PDI and t["text"][0] == LRI + "Q4 2023" + PDI
    L = out["layout"]
    assert LRI + "Q4 2023" + PDI in L["xaxis"]["title"]["text"] and L["xaxis"]["ticktext"][0] == LRI + "−10%" + PDI
    assert LRI + "+5%" + PDI in L["annotations"][0]["text"] and LRI + "−2%" + PDI in L["title"]["text"]
    assert t["x"] == [1] and t["y"] == [2]          # data values are never changed
    assert fig["data"][0]["name"] == "קו מגמה"       # the input figure is not modified


def test_change_text_reads_the_same_after_the_layer():
    for r in (0.5, 0.97, 1.0, 1.25, 3.6):
        s = C3.change_text(r)
        assert plain(bidi.line(s)) == plain(s) and bidi.line(s) == bidi.line(bidi.line(s))


def test_part3_bubble_tooltips_are_short_and_quarter_cards_have_a_summary():
    """9.12: a bubble tooltip is the name, the change in the event quarter, what came after and at most one more
    line; the full numbers are in the table under the chart. Every quarter card opens with a two-line summary."""
    import os, sys
    sys.path.insert(0, os.path.dirname(__file__))
    from test_pages import run_page
    rec = run_page("q3_temporal.py")
    bub = [c["fig"] for c in rec.charts if c["key"] == "q3_bubbles"][0]
    tips = [cd for t in bub["data"] if t.get("customdata") for cd in t["customdata"] if isinstance(cd, str)]
    assert tips and all(3 <= cd.count("<br>") + 1 <= 4 for cd in tips)
    assert not any("נק׳" in plain(cd) or "בלי מחוז" in plain(cd) for cd in tips)
    keys = [t["key"] for t in rec.tables]
    assert "q3_bubble_table" in keys
    sums = [m for m in rec.texts if "cv-qp-sum" in str(m)]
    assert len(sums) == 4 and all(plain(m).count("<br>") == 1 for m in sums)


def test_mixed_category_labels_get_a_right_to_left_tick_text():
    fig = {"data": [{"type": "heatmap", "x": ["אשכול 1 (n=3)", "אשכול 2 (n=4)"], "y": ["רכוש", "אלימות"], "z": [[1, 2], [3, 4]]}],
           "layout": {"xaxis": {"title": {"text": "אשכול"}}}}
    out = bidi.figure(fig)
    xa = out["layout"]["xaxis"]
    assert xa["tickvals"] == ["אשכול 1 (n=3)", "אשכול 2 (n=4)"] and xa["ticktext"][0] == RLI + "אשכול 1 (n=3)" + PDI
    assert "yaxis" not in out["layout"]                       # Hebrew-only labels read correctly as they are
    assert out["data"][0]["x"] == fig["data"][0]["x"]          # the category values (positions) are unchanged
