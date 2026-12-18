
import plotly.graph_objects as go

from .. import config
from . import theme as t


def eye_mouth(engine):
    data = list(engine.graph)
    fig = go.Figure()
    if data:
        x = [d[0] for d in data]
        fig.add_trace(go.Scatter(x=x, y=[d[1] for d in data], name="EAR", line=dict(color=t.GOLD, width=2.5)))
        fig.add_trace(go.Scatter(x=x, y=[d[2] for d in data], name="MAR", line=dict(color=t.ROSE, width=2.5)))
        fig.add_hline(y=engine.ear_threshold, line_dash="dot", line_color=t.GREEN, annotation_text="EAR threshold")
        fig.add_hline(y=engine.mar_threshold, line_dash="dot", line_color=t.AMBER, annotation_text="MAR threshold")
    return t.style_figure(fig, "Live EAR / MAR")


def fatigue_recent(engine):
    return _fatigue(engine.timeline[-120:], "Fatigue score (last 2 minutes)", 270, limits=True)


def fatigue_session(timeline):
    return _fatigue(timeline, "Fatigue timeline (whole session)", 320, limits=False)


def _fatigue(rows, title, height, limits):
    fig = go.Figure()
    if rows:
        fig.add_trace(go.Scatter(x=[r[0] for r in rows], y=[r[1] for r in rows], fill="tozeroy", name="Fatigue score",
                                 line=dict(color=t.AMBER, width=3), fillcolor=t.rgba(t.AMBER, 0.15)))
        if limits:
            fig.add_hline(y=config.LOW_LIMIT, line_dash="dot", line_color=t.GREEN)
            fig.add_hline(y=config.HIGH_LIMIT, line_dash="dot", line_color=t.RED)
    fig.update_yaxes(range=[0, 100])
    return t.style_figure(fig, title, height)


def level_share(summary):
    pie = go.Figure(go.Pie(labels=["Low", "Medium", "High"],
                           values=[summary["sec_low"], summary["sec_medium"], summary["sec_high"]],
                           hole=0.6, marker=dict(colors=[t.GREEN, t.AMBER, t.RED], line=dict(color=t.SURFACE, width=2))))
    fig = t.style_figure(pie, "Time in each fatigue level", 320)
    fig.update_layout(legend=dict(orientation="v", x=1.0, y=0.5))
    return fig


def safety_by_session(df):
    fig = go.Figure(go.Bar(x=df["Session"], y=df["Safety"], marker_color=[t.GRADE_COLOR[g] for g in df["Grade"]]))
    fig.update_yaxes(range=[0, 100])
    fig.update_xaxes(type="category")
    return t.style_figure(fig, "Safety score per session", 300)


def fatigue_trend(df):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["Session"], y=df["Avg score"], name="Average fatigue", mode="lines+markers",
                             line=dict(color=t.AMBER, width=3)))
    fig.add_trace(go.Scatter(x=df["Session"], y=df["Max score"], name="Maximum fatigue", mode="lines+markers",
                             line=dict(color=t.RED, width=3)))
    fig.update_xaxes(type="category")
    return t.style_figure(fig, "Fatigue trend across sessions", 300)
