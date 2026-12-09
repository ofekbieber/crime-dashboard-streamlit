"""
theme.py — the one design language of the dashboard (team decision 6): colours with a fixed meaning, one type
scale, one chart frame. Every chart and page takes its colours and fonts from here.

Colour roles
  CATEGORY   the seven offence characters (the palette of research question 3), identical in every part;
             "other" (police group 1200) is neutral grey
  YEAR       one colour per year (question 3)
  LEVEL      the three survey levels, low / middle / high: red, amber, teal (8.12: the vivid colours of question 3,
             at the user's request, instead of one blue hue)
  QUARTILE   quartiles of a rate on the map, low to high: green, amber, red, plum
  DISTRICT   the seven CBS districts, fixed per district (box plot and scatter of question 1)
  SES        the socio-economic cluster 1–10 as a continuous scale: red (low) – amber – teal (high)
  HEAT       magnitude in a heatmap: light cream to dark wine (lightness keeps the order)
  SEQ        magnitude, one blue hue (kept for reference)
  DIVERGING  below / above an even point (similarity, change) — two hues around a grey middle
  UP / DOWN  higher / lower than usual in question 3 (quarter panels, trend cards), as in the original artifact
             (warm = up, cool = down); validated as a pair
  CLUSTER    cluster numbers — categorical, never reused for offence characters
  MAP_*      the map background drawn from data/reference/basemap_israel.geojson
Every categorical palette was checked with the dataviz palette validator (lightness band, chroma, colour-blind
separation of neighbouring colours, normal-vision separation).
"""
FONT = "'IBM Plex Sans Hebrew', 'Heebo', 'Segoe UI', Arial, sans-serif"
FONT_DISPLAY = "'Frank Ruhl Libre', 'David Libre', 'Times New Roman', serif"

INK, INK2, INK3 = "#101a26", "#4a5563", "#656f7c"
LINE, AXIS, WASH, BG, SURFACE = "#dfe3e8", "#b9c0c9", "#eef1f5", "#f3f5f7", "#fcfcfd"
MUTED = "#b4bbc6"
UP, DOWN = "#d1495b", "#1f5fae"   # above / below the usual (quarter panels, trends): red of LEVEL, dark blue of SEQ
EVENT = "#5b45c6"

CATEGORY = {"security": "#2a78d6", "property": "#eb6834", "violence": "#1baf7a", "life": "#eda100",
            "order": "#e87ba4", "enforce": "#008300", "fraud": "#6250d6", "other": "#8b95a3"}
YEAR = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
LEVEL = ["#d1495b", "#eda100", "#1b9e8f"]              # low, middle, high
SEQ = ["#f1f5fb", "#c9daf0", "#8fb4e2", "#4f8fd9", "#1f5fae", "#0f3463"]
DIV_NEG, DIV_MID, DIV_POS = "#b0561a", "#eef0f2", "#00696d"
CLUSTER = ["#2a78d6", "#d95926", "#199e70", "#9085e9", "#c98500", "#d55181"]
QUARTILE = ["#1baf7a", "#eda100", "#e05a47", "#8e3b8f"]   # quartiles of a rate, low to high
DISTRICT_ORDER = ["ירושלים", "הצפון", "חיפה", "המרכז", "תל אביב", "הדרום", "אזור יהודה והשומרון"]
DISTRICT = ["#2a78d6", "#eb6834", "#1baf7a", "#b8336a", "#eda100", "#6250d6", "#0f9fb5"]   # same order
SES = [[0.0, "#d1495b"], [0.5, "#eda100"], [1.0, "#1b9e8f"]]
HEAT = ["#fff7e6", "#fde0a8", "#f8b45c", "#ec7b3d", "#d1495b", "#8e2c5a"]
MAP_SEA, MAP_LAND, MAP_NEIGHBOUR, MAP_BORDER = "#dbe8f2", "#efe8d8", "#f6f4ef", "#9aa4b1"
OUTLIER = "#101a26"


def year_color(year, years):
    return YEAR[sorted(years).index(year) % len(YEAR)]


def district_color(name):
    """A fixed colour per district, whatever the filter or the order of the boxes (colour follows the entity)."""
    return DISTRICT[DISTRICT_ORDER.index(name) % len(DISTRICT)] if name in DISTRICT_ORDER else MUTED


def cluster_color(k):
    return CLUSTER[(int(k) - 1) % len(CLUSTER)]


def seq_scale(colors=None):
    c = colors or SEQ
    return [[i / (len(c) - 1), col] for i, col in enumerate(c)]


def diverging_scale():
    return [[0.0, DIV_NEG], [0.5, DIV_MID], [1.0, DIV_POS]]


def base_layout(height=380, **extra):
    """The common frame of every Plotly chart: transparent background, recessive grid, right-aligned hover."""
    lay = {
        "height": height,
        "margin": {"l": 56, "r": 24, "t": 24, "b": 56},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"family": FONT, "size": 13, "color": INK},
        "hoverlabel": {"bgcolor": "#ffffff", "bordercolor": LINE, "font": {"family": FONT, "size": 13, "color": INK}, "align": "right"},
        "legend": {"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1, "font": {"size": 12}},
        "xaxis": axis(),
        "yaxis": axis(),
        "separators": ".,",
    }
    lay.update(extra)
    return lay


def axis(title=None, **extra):
    a = {"gridcolor": LINE, "linecolor": AXIS, "zeroline": False, "tickfont": {"size": 12, "color": INK2}, "automargin": True}
    if title:
        a["title"] = {"text": title, "font": {"size": 12, "color": INK2}}
    a.update(extra)
    return a


# Bidirectional text. A signed number inside Hebrew text is reordered by the browser: "-12%" showed as "-%12" and
# "+95%" as "+%95" (browser check, 8.12). LRI ... PDI isolates the number as left-to-right; RLI ... PDI gives a mixed
# label inside a chart (where Plotly writes left to right) a right-to-left base. The marks are invisible.
def ltr(text):
    return "\u2066" + str(text) + "\u2069"


def rtl(text):
    return "\u2067" + str(text) + "\u2069"


# CSS for the Streamlit page: Hebrew right-to-left text, the type scale, cards; charts stay left-to-right
# inside (Plotly lays out its own text and mirrors badly under direction: rtl).
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Hebrew:wght@400;500;600&family=Frank+Ruhl+Libre:wght@700&display=swap');
html, body, [class*="st-"], .stMarkdown, .stText, button, input, select, textarea {{ font-family: {FONT}; }}
/* the rule above also reaches Streamlit's icon spans (their classes start with st-) and turns icons into words such as
   "home" or "keyboard_arrow_right": give them back the icon font that Streamlit ships */
[data-testid="stIconMaterial"], [data-testid="stIconMaterial"] * {{ font-family: 'Material Symbols Rounded' !important; }}
.stApp {{ background: {BG}; }}
.main .block-container, [data-testid="stMainBlockContainer"] {{ direction: rtl; text-align: right; max-width: 1240px; }}
[data-testid="stSidebar"] {{ direction: rtl; text-align: right; }}
[data-testid="stToolbar"] {{ direction: rtl; }}   /* top navigation from the right: home first, as the page reads */
/* Streamlit sets text-align: left on its element wrappers, so under direction: rtl a short heading or line sat on the
   left. "start" follows each element's own direction: right for the Hebrew text, left inside the charts (ltr). */
[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"], [data-testid="stMainBlockContainer"] [data-testid="stMarkdown"],
[data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"], [data-testid="stMainBlockContainer"] [data-testid="stHeading"],
[data-testid="stMainBlockContainer"] [data-testid="stHeadingWithActionElements"], [data-testid="stMainBlockContainer"] [data-testid="stCaptionContainer"],
[data-testid="stMainBlockContainer"] [data-testid="stText"], [data-testid="stMainBlockContainer"] [data-testid="stWidgetLabel"],
[data-testid="stMainBlockContainer"] [data-testid="stExpanderDetails"], [data-testid="stMainBlockContainer"] :is(p, li, h1, h2, h3, h4, h5, label) {{ text-align: start; }}
[data-testid="stMarkdownContainer"] ul, [data-testid="stMarkdownContainer"] ol {{ padding-right: 1.2rem; padding-left: 0; }}
[data-testid="stPlotlyChart"], .js-plotly-plot, [data-testid="stDataFrame"] {{ direction: ltr; }}
[data-testid="stExpander"] summary {{ flex-direction: row-reverse; justify-content: flex-end; gap: .4rem; }}
h1, h2, h3 {{ font-family: {FONT_DISPLAY}; color: {INK}; letter-spacing: 0; }}
.cv-key {{ display: flex; align-items: center; gap: .8rem; justify-content: center; color: {INK2}; font-size: .85rem; margin: .1rem 0 .6rem; }}
.cv-key-bar {{ direction: ltr; width: min(320px, 60vw); }}
.cv-key-bar > div:first-child {{ height: 10px; border-radius: 3px; }}
.cv-key-ticks {{ display: flex; justify-content: space-between; font-size: .78rem; color: {INK3}; }}
.cv-legend {{ display: flex; flex-wrap: wrap; gap: .4rem 1.1rem; justify-content: center; color: {INK2}; font-size: .85rem; margin: .1rem 0 .6rem; }}
.cv-legend span {{ display: inline-flex; align-items: center; gap: .35rem; }}
.cv-eyebrow {{ color: {INK3}; font-size: .85rem; font-weight: 600; margin: 0 0 .1rem; }}
.cv-question {{ color: {INK2}; font-size: 1.05rem; margin: .1rem 0 .6rem; }}
.cv-finding {{ background: {SURFACE}; border-inline-start: 4px solid {EVENT}; padding: .6rem .9rem; border-radius: 6px; margin: .3rem 0 .8rem; }}
.cv-unit {{ color: {INK3}; font-size: .85rem; margin: -.2rem 0 .4rem; }}
.cv-qp-head {{ display: flex; align-items: baseline; gap: .5rem; margin: -.2rem 0 .1rem; }}
.cv-qp-head b {{ font-size: 1rem; color: {INK}; }}
.cv-qp-head span {{ font-size: .78rem; color: {INK3}; }}
.cv-dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-inline-end: .35rem; vertical-align: middle; }}
.cv-dot.small {{ width: 7px; height: 7px; opacity: .7; }}
.cv-bar {{ display: inline-block; width: 14px; height: 6px; border-radius: 2px; margin-inline-end: .2rem; vertical-align: middle; }}
.cv-qp-sum {{ font-size: .8rem; color: {INK2}; line-height: 1.5; margin: 0 0 -.6rem; }}
.cv-qp-v {{ font-weight: 600; color: {INK}; }}
.cv-tm-head {{ display: flex; align-items: baseline; gap: .5rem; font-size: .9rem; }}
.cv-tm-head b {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: {INK}; }}
.cv-tm-num {{ font-weight: 700; font-size: .95rem; }}
.cv-tm-sub {{ font-size: .76rem; color: {INK3}; margin-bottom: -.7rem; }}
.cv-note {{ color: {INK2}; font-size: .88rem; background: {WASH}; border-radius: 6px; padding: .45rem .75rem; margin: .3rem 0 .6rem; }}
.cv-card {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 10px; padding: .8rem 1rem; height: 100%; }}
.cv-card h4 {{ margin: 0 0 .3rem; font-size: 1rem; }}
.cv-chip {{ display: inline-block; width: .7rem; height: .7rem; border-radius: 50%; margin-inline-end: .35rem; vertical-align: middle; }}
.cv-kpi b {{ font-size: 1.6rem; font-family: {FONT_DISPLAY}; display: block; }}
.cv-kpi span {{ color: {INK3}; font-size: .85rem; }}
</style>
"""
