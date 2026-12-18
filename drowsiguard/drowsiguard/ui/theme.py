
BG, SURFACE, SURFACE_ALT, LINE = "#130f16", "#1c1621", "#251d2c", "#352b3e"
TEXT, MUTED = "#f1eaf3", "#a094ab"

ROSE, PLUM, GOLD = "#d6619b", "#6d3a8c", "#e8b84a"

GREEN, AMBER, RED = "#4cc38a", "#f0a83a", "#f2545b"
NEUTRAL = MUTED

STATUS_COLOR = {"ALERT": GREEN, "WARNING": AMBER, "DROWSY": RED, "NO FACE": NEUTRAL,
                "CALIBRATING": GOLD, "READY": ROSE}
LEVEL_COLOR = {"Low": GREEN, "Medium": AMBER, "High": RED}
GRADE_COLOR = {"A": GREEN, "B": GOLD, "C": AMBER, "D": RED}
GRADE_TEXT = {"A": "Excellent", "B": "Good", "C": "Needs attention", "D": "Unsafe"}

BGR = {"ALERT": (138, 195, 76), "WARNING": (58, 168, 240), "DROWSY": (91, 84, 242),
       "NO FACE": (171, 148, 160), "CALIBRATING": (74, 184, 232)}

_CSS = f"""
<style>
.stApp {{background: radial-gradient(1200px 600px at 85% -10%, #2a1a33 0%, transparent 60%), {BG};}}
[data-testid="stHeader"] {{background: transparent;}}
[data-testid="stSidebar"] {{background: {SURFACE}; border-right: 1px solid {LINE};}}
#MainMenu, footer, .stDeployButton {{visibility: hidden;}}
.block-container {{padding-top: 1.1rem; max-width: 1500px;}}
@keyframes fadeUp {{from {{opacity: 0; transform: translateY(10px);}} to {{opacity: 1; transform: none;}}}}
@keyframes pulse {{0% {{box-shadow: 0 0 0 0 rgba(76,195,138,0.6);}} 70% {{box-shadow: 0 0 0 9px rgba(76,195,138,0);}} 100% {{box-shadow: 0 0 0 0 rgba(76,195,138,0);}}}}
@keyframes flash {{0% {{opacity: 1;}} 50% {{opacity: 0.6;}} 100% {{opacity: 1;}}}}
.hero {{background: linear-gradient(115deg, {PLUM} 0%, #8d3a78 55%, {ROSE} 100%); border-radius: 18px; padding: 20px 28px; margin-bottom: 14px;
 display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; border: 1px solid rgba(255,255,255,0.10);
 box-shadow: 0 16px 40px rgba(109,58,140,0.35);}}
.hero h1 {{margin: 0; font-size: 28px; font-weight: 800; color: #fff; letter-spacing: 0.4px;}}
.hero p {{margin: 4px 0 0 0; color: rgba(255,255,255,0.85); font-size: 13.5px;}}
.chips {{display: flex; gap: 8px; flex-wrap: wrap;}}
.chip {{background: rgba(0,0,0,0.25); border: 1px solid rgba(255,255,255,0.28); border-radius: 999px; padding: 5px 14px; font-size: 12.5px; color: #fff;}}
.chip.rec {{background: rgba(242,84,91,0.85); border-color: rgba(255,255,255,0.45);}}
.livedot {{display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: {GREEN}; margin-right: 7px; animation: pulse 1.6s infinite;}}
.card {{background: {SURFACE}; border: 1px solid {LINE}; border-radius: 16px; padding: 16px 18px; margin-bottom: 12px;
 box-shadow: 0 6px 22px rgba(0,0,0,0.30); transition: transform 0.2s ease, border-color 0.2s ease;}}
.card:hover {{transform: translateY(-2px); border-color: {ROSE}66;}}
.card h4 {{margin: 0 0 12px 0; font-size: 12px; letter-spacing: 1.6px; text-transform: uppercase; color: {GOLD};}}
.fade {{animation: fadeUp 0.5s ease both;}}
.alertbox {{padding: 13px; border-radius: 14px; text-align: center; font-size: 19px; font-weight: 800; margin-bottom: 12px; letter-spacing: 0.4px;}}
.alert-red {{background: linear-gradient(90deg, #c92a4a, {RED}); color: #fff; animation: flash 0.9s infinite; box-shadow: 0 8px 28px rgba(242,84,91,0.40);}}
.alert-orange {{background: linear-gradient(90deg, #d9822a, {AMBER}); color: #1a1208; box-shadow: 0 8px 22px rgba(240,168,58,0.30);}}
.alert-ok {{background: rgba(76,195,138,0.12); border: 1px solid rgba(76,195,138,0.5); color: {GREEN}; font-size: 15px; font-weight: 700;}}
.alert-info {{background: rgba(214,97,155,0.12); border: 1px solid rgba(214,97,155,0.5); color: #f0a6c8; font-size: 15px; font-weight: 700;}}
.alert-break {{background: rgba(232,184,74,0.12); border: 1px solid rgba(232,184,74,0.5); color: {GOLD}; font-size: 16px; font-weight: 700;}}
.badge {{display: inline-block; padding: 7px 22px; border-radius: 999px; font-size: 16px; font-weight: 800; letter-spacing: 1.2px;}}
.kpis {{display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 12px;}}
.kpi {{background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px; padding: 12px 8px; text-align: center; transition: transform 0.2s ease;}}
.kpi:hover {{transform: translateY(-2px);}}
.kpi .v {{font-size: 24px; font-weight: 800; color: {TEXT};}}
.kpi .l {{font-size: 11px; color: {MUTED}; letter-spacing: 0.9px; text-transform: uppercase; margin-top: 2px;}}
.bar-row {{margin-bottom: 13px;}}
.bar-top {{display: flex; justify-content: space-between; font-size: 13px; color: {TEXT}; margin-bottom: 5px; font-weight: 600;}}
.bar-bg {{background: {SURFACE_ALT}; border-radius: 999px; height: 8px; overflow: hidden;}}
.bar-fill {{height: 8px; border-radius: 999px;}}
.event {{display: flex; align-items: center; gap: 12px; padding: 8px 0; border-bottom: 1px solid {LINE}; font-size: 14px; color: {TEXT};}}
.event:last-child {{border-bottom: none;}}
.dot {{width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0;}}
.time {{color: {MUTED}; font-family: ui-monospace, Consolas, monospace; font-size: 13px; min-width: 64px;}}
.tip {{font-size: 14px; line-height: 1.55; color: {MUTED};}}
.tip b {{color: {TEXT};}}
.trip-wide {{display: flex; align-items: center; gap: 28px; flex-wrap: wrap;}}
.tcell {{flex: 1; min-width: 140px;}}
.tl {{font-size: 11.5px; color: {MUTED}; letter-spacing: 0.9px; text-transform: uppercase;}}
.tv {{font-size: 20px; font-weight: 700; margin-top: 3px;}}
.grade {{width: 74px; height: 74px; border-radius: 50%; display: flex; flex-direction: column; align-items: center; justify-content: center; flex-shrink: 0;}}
.grade .g {{font-size: 30px; font-weight: 800; line-height: 1;}}
.grade .s {{font-size: 11px; color: {MUTED};}}
.idle {{width: 100%; aspect-ratio: 4/3; border: 1.5px dashed {ROSE}88; border-radius: 16px; display: flex; flex-direction: column;
 align-items: center; justify-content: center; background: {SURFACE}; margin-bottom: 12px; text-align: center;}}
.idle .t {{font-size: 18px; color: {TEXT}; font-weight: 700;}}
.idle .s {{font-size: 13px; color: {MUTED}; margin-top: 6px;}}
div[data-testid="stHorizontalBlock"] {{align-items: stretch;}}
div[data-testid="stColumn"] {{display: flex; flex-direction: column;}}
div[data-testid="stColumn"] > div[data-testid="stVerticalBlockBorderWrapper"] {{flex: 1; display: flex; flex-direction: column;}}
div[data-testid="stColumn"] > div[data-testid="stVerticalBlockBorderWrapper"] > div {{flex: 1; display: flex; flex-direction: column;}}
div[data-testid="stColumn"] > div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] {{flex: 1;}}
div[data-testid="stElementContainer"]:has(.fill) {{flex: 1; display: flex; flex-direction: column;}}
div[data-testid="stElementContainer"]:has(.fill) > div[data-testid="stMarkdown"] {{flex: 1; display: flex; flex-direction: column;}}
div[data-testid="stElementContainer"]:has(.fill) div[data-testid="stMarkdownContainer"] {{flex: 1; display: flex; flex-direction: column;}}
.fill {{flex: 1;}}
.card.fill {{display: flex; flex-direction: column; justify-content: space-around;}}
.kpis.fill {{grid-auto-rows: 1fr;}}
.stTabs [data-baseweb="tab-list"] {{gap: 8px; border-bottom: none;}}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{display: none;}}
.stTabs [data-baseweb="tab"] {{background: {SURFACE}; border: 1px solid {LINE}; border-radius: 999px; padding: 8px 20px; transition: all 0.2s ease;}}
.stTabs [data-baseweb="tab"]:hover {{border-color: {ROSE};}}
.stTabs [aria-selected="true"] {{background: linear-gradient(90deg, {PLUM}, {ROSE}); border-color: transparent;}}
.stTabs [aria-selected="true"] p {{color: #fff !important; font-weight: 700;}}
div[data-testid="stMetric"] {{background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px; padding: 12px 16px;}}
div[data-testid="stImage"] img {{border-radius: 16px; border: 2px solid {LINE}; box-shadow: 0 14px 34px rgba(0,0,0,0.45);}}
.stButton > button, .stDownloadButton > button {{border-radius: 10px; border: 1px solid {LINE}; background: {SURFACE_ALT}; color: {TEXT}; font-weight: 600; transition: all 0.2s ease;}}
.stButton > button:hover, .stDownloadButton > button:hover {{background: linear-gradient(90deg, {PLUM}, {ROSE}); color: #fff; border-color: transparent;}}
</style>
"""


def one_line(text):
    """Collapse HTML to one line so Streamlit's markdown parser does not misread indentation."""
    return "".join(line.strip() for line in text.strip().splitlines())


CSS = one_line(_CSS)


def style_figure(fig, title, height=270):
    """Apply the dashboard look to a Plotly figure."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=TEXT)), height=height,
        margin=dict(l=10, r=10, t=45, b=10), paper_bgcolor=SURFACE, plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=MUTED), legend=dict(orientation="h", y=1.14, x=1, xanchor="right"))
    fig.update_xaxes(gridcolor="rgba(160,148,171,0.14)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(160,148,171,0.14)", zeroline=False)
    return fig


def rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "rgba(%d,%d,%d,%.2f)" % (r, g, b, alpha)

