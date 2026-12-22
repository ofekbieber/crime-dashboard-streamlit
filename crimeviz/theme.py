"""The design language of the dashboard: colours with a fixed meaning (CATEGORY is the same in every chart), one
type scale and one chart frame. Every colour does one job: identity (a hue per category, cluster or group, checked
for colour-blind separation), order (one hue from light to dark: quartiles, survey levels, years) or magnitude (one
hue from near-white to dark: the heatmap). Checked with the dataviz palette validator (21.12.2026): the categorical
sets pass on all pairs (scatter and map), the ramps pass the ordinal checks (monotone, light end >= 2:1)."""
FONT = "'IBM Plex Sans Hebrew', 'Heebo', 'Segoe UI', Arial, sans-serif"
FONT_DISPLAY = "'Frank Ruhl Libre', 'David Libre', 'Times New Roman', serif"

INK, INK2, INK3 = "#101a26", "#4a5563", "#656f7c"
LINE, AXIS, WASH, BG, SURFACE = "#dfe3e8", "#b9c0c9", "#eef1f5", "#f3f5f7", "#fcfcfd"
MUTED = "#b4bbc6"
UP, DOWN = "#d1495b", "#1f5fae"   # above / below the usual (quarter panels, trends)
EVENT = "#5b45c6"

CATEGORY = {"security": "#2a78d6", "property": "#eb6834", "violence": "#1baf7a", "life": "#eda100",
            "order": "#e87ba4", "enforce": "#008300", "fraud": "#6250d6", "other": "#8b95a3"}
# order: light to dark, so the colour itself says which comes first (one hue, except the map quartiles below)
YEAR = ["#3abdbd", "#09a0a0", "#0a8282", "#026565", "#034a4a"]   # Q3 years, teal (red and blue are above / below there)
LEVEL = ["#92a6c1", "#60738c", "#32445a"]              # survey level low, middle, high: slate, apart from the category hues
DIV_NEG, DIV_MID, DIV_POS = "#2b6cb0", "#eef0f2", "#c53030"   # Q3 similarity: blue = weak, red = strong
# identity: six hues that stay apart on every pair (map and scatter, where any two points can be neighbours)
CLUSTER = ["#2a78d6", "#d95926", "#199e70", "#8e3b8f", "#f2a600", "#ee7fac"]
# the socio-economic groups take the same six from the fourth, so up to K=3 no group shares a hue with a crime cluster
SOCIO_GROUP = CLUSTER[3:] + CLUSTER[:3]
# quartiles of the crime rate, low to high: amber, red, wine, deep purple. Each step darker than the one before (the
# order), and the hue moves too, so any two quartiles stay apart on the map (all pairs: normal vision 17, colour-blind 10)
QUARTILE = ["#da950b", "#ce4d2d", "#9a1a5d", "#53016c"]
HEAT = ["#eff6fe", "#c5d6ec", "#a3b3c8", "#7b8b9f", "#536274", "#2e3c4d"]   # heatmap, 0-100%: slate, near-white (0) to dark
DISTRICT_ORDER = ["ירושלים", "הצפון", "חיפה", "המרכז", "תל אביב", "הדרום", "אזור יהודה והשומרון"]
# a fixed colour per district, in DISTRICT_ORDER (the bands of the Sankey). Any two districts can stand side by side:
# the seven were chosen so every pair stays apart for full colour vision (OKLab distance x100 >= 15); for
# colour-blind readers the closest pair is 7, which is why the chart also names every district
DISTRICT = ["#2a78d6", "#9c6b30", "#1baf7a", "#b8336a", "#eda100", "#1f4e8c", "#ee7fac"]
MAP_SEA, MAP_LAND, MAP_NEIGHBOUR, MAP_BORDER = "#dbe8f2", "#efe8d8", "#f6f4ef", "#9aa4b1"


def year_color(year, years):
    """The year's step on the YEAR ramp: the first year lightest, the last darkest, however many years there are."""
    ys = sorted(years)
    i = ys.index(year)
    return YEAR[round(i * (len(YEAR) - 1) / (len(ys) - 1)) if len(ys) > 1 else len(YEAR) - 1]


def district_color(name):
    """The district's own colour, whatever the year (colour follows the entity)."""
    return DISTRICT[DISTRICT_ORDER.index(name)] if name in DISTRICT_ORDER else MUTED


def cluster_color(k):
    return CLUSTER[(int(k) - 1) % len(CLUSTER)]


def socio_color(k):
    return SOCIO_GROUP[(int(k) - 1) % len(SOCIO_GROUP)]


def seq_scale(colors):
    return [[i / (len(colors) - 1), col] for i, col in enumerate(colors)]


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


# LRI ... PDI isolates a number as left-to-right inside Hebrew; RLI ... PDI gives a chart label a right-to-left base.
def ltr(text):
    return "\u2066" + str(text) + "\u2069"


def stat(text):
    """A statistic such as "ρ = 0.17" or "Cramér's V = 0.40": left to right, and kept on one line (no-break spaces),
    so a narrow screen never leaves "ρ =" at the end of one line and the number on the next."""
    return ltr(str(text).replace(" ", "\u00a0"))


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
.cv-line {{ display: inline-block; width: 24px; height: 0; border-top: 2.5px solid; vertical-align: middle; }}
.cv-band {{ display: inline-block; width: 12px; height: 14px; vertical-align: middle; }}
.cv-qp-sum {{ font-size: .8rem; color: {INK2}; line-height: 1.5; margin: 0 0 -.6rem; }}
.cv-qp-v {{ font-weight: 600; color: {INK}; }}
.cv-tm-head {{ display: flex; align-items: baseline; gap: .5rem; font-size: .9rem; }}
.cv-tm-head b {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: {INK}; }}
.cv-tm-num {{ font-weight: 700; font-size: .95rem; }}
.cv-tm-sub {{ font-size: .76rem; color: {INK3}; margin-bottom: -.7rem; }}
.cv-note {{ color: {INK2}; font-size: .88rem; background: {WASH}; border-radius: 6px; padding: .45rem .75rem; margin: .3rem 0 .6rem; }}
.cv-axes {{ display: flex; flex-wrap: wrap; gap: .7rem; margin: .4rem 0 .7rem; }}
.cv-axis {{ flex: 1 1 320px; display: flex; align-items: center; gap: .8rem; background: {SURFACE}; border: 1.5px solid {EVENT}; border-radius: 10px; padding: .6rem 1rem; }}
.cv-axis-arrow {{ font-size: 1.9rem; line-height: 1; color: {EVENT}; font-weight: 600; }}
.cv-axis b {{ font-size: 1.1rem; color: {INK}; }}
.cv-axis p {{ margin: .05rem 0 0; font-size: 1rem; color: {INK}; }}
.cv-axis strong {{ color: {EVENT}; }}
.cv-card {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 10px; padding: .8rem 1rem; height: 100%; }}
.cv-card h4 {{ margin: 0 0 .3rem; font-size: 1rem; }}
.cv-chip {{ display: inline-block; width: .7rem; height: .7rem; border-radius: 50%; margin-inline-end: .35rem; vertical-align: middle; }}
.cv-kpi b {{ font-size: 1.6rem; font-family: {FONT_DISPLAY}; display: block; }}
.cv-kpi span {{ color: {INK3}; font-size: .85rem; }}
</style>
"""
