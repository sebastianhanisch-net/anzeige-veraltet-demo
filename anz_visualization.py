"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

from __future__ import annotations

import plotly.graph_objects as go

import anz_constants as C
import anz_evaluation as E

FARBEN_T = {0.0: "#8c8c8c", 2.0: "#4c78a8", 4.0: "#f58518", 8.0: "#b279a2", 16.0: "#54a24b"}


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _hline(fig, y, text, farbe, xs):
    fig.add_trace(go.Scatter(x=[min(xs), max(xs)], y=[y, y], mode="lines", line=dict(color=farbe, width=2, dash="dash"), name=text, hovertemplate=text + ": " + E.zahl(y) + "<extra></extra>"))


def build_schwelle(zelle: dict, T_sel: float, schw: dict, abgestimmt: float | None = None):
    """Wartezeit über dem Aktualisierungsabstand T: Tafel mit Band (zwei Standardfehler), gleichverteilter Zufall, Marke bei der gewählten T und bei T*."""
    ts, ws, ses = zelle["T"], zelle["w"], zelle["se"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ts + ts[::-1], y=[w + C.BAND_FAKTOR * s for w, s in zip(ws, ses)] + [w - C.BAND_FAKTOR * s for w, s in zip(ws, ses)][::-1], fill="toself",
                             fillcolor=C.COLOR_BAND, line=dict(width=0), hoverinfo="skip", name="± 2 Standardfehler"))
    fig.add_trace(go.Scatter(x=ts, y=ws, mode="lines+markers", line=dict(color=C.COLOR_ANZEIGE, width=3), name="Tafel (alle folgen)",
                             hovertemplate="T = %{x:g}: %{y:.2f}<extra></extra>"))
    _hline(fig, zelle["zufall"], "gleichverteilter Zufall", C.COLOR_ZUFALL, ts)
    if abgestimmt is not None and abs(abgestimmt - zelle["zufall"]) > 1e-9:
        _hline(fig, abgestimmt, "beste feste Aufteilung", C.COLOR_ABGESTIMMT, ts)
    i = ts.index(T_sel)
    fig.add_trace(go.Scatter(x=[T_sel], y=[ws[i]], mode="markers", marker=dict(size=14, color="white", line=dict(color=C.COLOR_ANZEIGE, width=3)), name="gewähltes T", hoverinfo="skip"))
    if schw["art"] == "schnitt":
        fig.add_vline(x=schw["tstar"], line=dict(color=C.COLOR_ZUFALL, width=1, dash="dot"), annotation_text=f"T* ≈ {E.zahl(schw['tstar'], 1)}", annotation_position="top")
    fig.update_xaxes(title_text="Aktualisierungsabstand T (in Abfertigungszeiten)")
    fig.update_yaxes(title_text="mittlere Wartezeit (Abfertigungszeiten)", rangemode="tozero")
    return _base(fig)


def build_anteil(anteil: dict, T_sel: float, a_sel: float):
    """Wartezeit über dem Anteil der Besucher, die der Tafel folgen; eine Linie je gemessenem T, die gewählte hervorgehoben; der Zufall ist die Linie bei a = 0."""
    fig = go.Figure()
    for T in anteil["T"]:
        sp = E.anteil_spalte(anteil, T)
        fig.add_trace(go.Scatter(x=[100 * x[0] for x in sp], y=[x[1] for x in sp], mode="lines+markers", name=("live" if T == 0 else f"T = {T:g}"),
                                 line=dict(color=FARBEN_T.get(T, "#999"), width=4 if T == T_sel else 1.5), opacity=1.0 if T == T_sel else 0.55,
                                 hovertemplate=f"T = {T:g}, Anteil %{{x:g}} %: %{{y:.2f}}<extra></extra>"))
    zufall = E.anteil_spalte(anteil, T_sel)[0][1]
    _hline(fig, zufall, "gleichverteilter Zufall (Anteil 0)", C.COLOR_ZUFALL, [0, 100])
    fig.add_vline(x=100 * a_sel, line=dict(color="#555", width=1, dash="dot"), annotation_text=f"gewählt: {E.prozent(a_sel)}", annotation_position="top")
    fig.update_xaxes(title_text="Anteil der Besucher, die der Tafel folgen (%)", range=[-2, 102])
    fig.update_yaxes(title_text="mittlere Wartezeit (Abfertigungszeiten)", rangemode="tozero")
    return _base(fig)


def build_rund(rund: dict, T_sel: float, q_sel: float):
    """Wartezeit über der Stufenbreite q der Tafel (0 = ungerundet), eine Linie je gemessenem T."""
    fig = go.Figure()
    qs = sorted({z["q"] for z in rund["zellen"]})
    ts = sorted({z["T"] for z in rund["zellen"]})
    labels = ["fein" if q == 0 else f"{q:g}" for q in qs]
    for T in ts:
        sp = E.rund_spalte(rund, T)
        fig.add_trace(go.Scatter(x=labels, y=[z["w"] for z in sp], mode="lines+markers", name=("live" if T == 0 else f"T = {T:g}"), line=dict(color=FARBEN_T.get(T, "#999"), width=4 if T == T_sel else 1.5),
                                 opacity=1.0 if T == T_sel else 0.55, hovertemplate=f"T = {T:g}, Stufe %{{x}}: %{{y:.2f}}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[labels[0], labels[-1]], y=[rund["zufall_sim"]] * 2, mode="lines", line=dict(color=C.COLOR_ZUFALL, width=2, dash="dash"), name="gleichverteilter Zufall",
                             hovertemplate="gleichverteilter Zufall: " + E.zahl(rund["zufall_sim"]) + "<extra></extra>"))
    fig.update_xaxes(title_text="Stufenbreite q der Tafel", type="category")
    fig.update_yaxes(title_text="mittlere Wartezeit (Abfertigungszeiten)", rangemode="tozero")
    return _base(fig)


def build_zwei(z: dict, T_sel: float | None):
    """Wartezeit über T: alle Tafeln sichtbar gegen zwei zufällig gewählte Tafeln und gleichverteilter Zufall."""
    ts = z["T"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ts, y=z["alle"], mode="lines+markers", name="alle Tafeln", line=dict(color=C.COLOR_ANZEIGE, width=3), hovertemplate="T = %{x:g}: %{y:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=ts, y=z["d2"], mode="lines+markers", name="zwei zufällige Tafeln", line=dict(color=C.COLOR_ABGESTIMMT, width=3), hovertemplate="T = %{x:g}: %{y:.2f}<extra></extra>"))
    _hline(fig, z["zufall"], "gleichverteilter Zufall", C.COLOR_ZUFALL, ts)
    if T_sel is not None and T_sel in ts:
        fig.add_vline(x=T_sel, line=dict(color="#555", width=1, dash="dot"))
    fig.update_xaxes(title_text="Aktualisierungsabstand T (in Abfertigungszeiten)")
    fig.update_yaxes(title_text="mittlere Wartezeit (Abfertigungszeiten)", rangemode="tozero")
    return _base(fig)


def build_raster(raster: dict, gegner: str):
    """Anteil der Zufallsinstanzen, in denen die Tafel schlechter / nicht unterscheidbar / besser ist als der Gegner, je Aktualisierungsabstand T."""
    ts = raster["instanzen"][0]["T"]
    fig = go.Figure()
    zaehl = [E.auszaehlung_raster(raster, T, gegner) for T in ts]
    for art, farbe, name in (("besser", C.COLOR_ANZEIGE, "Tafel besser"), ("offen", "#bbbbbb", "nicht unterscheidbar"), ("schlechter", C.COLOR_ZUFALL, "Tafel schlechter")):
        fig.add_trace(go.Bar(x=["live" if T == 0 else f"T = {T:g}" for T in ts], y=[100 * z[art] / z["n"] for z in zaehl], name=name, marker_color=farbe,
                             hovertemplate=name + ": %{y:.0f} %<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title_text="Anteil der Instanzen (%)", range=[0, 100])
    return _base(fig, 320)
