"""Wann schadet die Wartezeit-Anzeige? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein erfundener Park mit mehreren Fahrgeschäften: Eine Wartezeit-Tafel wird nur alle T Abfertigungszeiten neu gesetzt, Besucher wählen das Fahrgeschäft mit der kleinsten
angezeigten Zeit. Drei Reiter: ab welchem Alter die Tafel schadet, wie viele Besucher ihr folgen dürfen, welche Gestaltung das Alter verträgt. Alle Zahlen sind
Modellannahmen. Anwendungsbeispiel, keine Beratung.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import anz_constants as C
import anz_core as K
import anz_daten as D
import anz_evaluation as E
import anz_hand as HAND
import anz_presets as P
import anz_texts as T
import anz_visualization as V
from anz_layout import dunkles_design, kopf_css

st.set_page_config(page_title="Wann schadet die Wartezeit-Anzeige? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=24)
def _live(settings):
    return E.live_messen(settings)


@st.cache_data(show_spinner=False, max_entries=24)
def _refs(settings):
    return E.referenzen(settings)


@st.cache_data(show_spinner=False, max_entries=8)
def _hand():
    return HAND.beispiele()


def kachel(spalten, werte):
    for spalte, (titel, wert, hilfe) in zip(spalten, werte):
        spalte.metric(titel, wert, help=hilfe)


def hinweis_messreihe(text):
    st.caption("ℹ️ " + text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in anz_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎢 Wann schadet die Wartezeit-Anzeige?")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/anzeige-veraltet-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Wartezeit-Tafel zeigt für mehrere gleiche Fahrgeschäfte die geschätzte Wartezeit, wird aber nur gelegentlich neu gesetzt. Wer ihr folgt, geht zu dem Fahrgeschäft, das zuletzt am kürzesten aussah, und mit ihm alle anderen, die auf die Tafel schauen. Dort wächst die Schlange, die die Tafel nicht gezeigt hat. Die Demo misst in einem erfundenen Park, ab welchem Alter der Tafel man mit ihr länger wartet als beim blinden Wählen, was sich ändert, wenn nur ein Teil der Besucher ihr folgt, und ob eine gröbere Anzeige oder nur zwei zufällig gezeigte Fahrgeschäfte das Alter besser vertragen. Alle Zahlen sind erfundene Modellannahmen; es ist ein Anwendungsbeispiel, keine Beratung.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/anzeige-veraltet-erklaert.html)
        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.init_session_state_defaults()


def _prozent_format(x):
    return E.prozent(x)


def _t_format(x):
    return "live" if x == 0 else f"{x:g}"


with st.sidebar:
    P.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Park**")
    n = st.select_slider("Fahrgeschäfte n", C.N_WAHL, key="n_slider", help="Zahl der Fahrgeschäfte mit je einer Abfertigung (Modellannahme).")
    last = st.select_slider("Last je Fahrgeschäft", C.LAST_WAHL, key="last_slider", format_func=_prozent_format,
                            help="Anteil der Abfertigungskapazität, den die Besucher im Mittel belegen (Ankunftsrate geteilt durch die Summe der Abfertigungsraten).")
    st.radio("Raten der Fahrgeschäfte", C.RATEN_WAHL, key="raten_radio", horizontal=True,
             help="gleich: alle Raten 1. ungleich: gleichmäßig von 1,6 bis 0,4 abgestuft (Mittel 1; bei n = 4: 1,6; 1,2; 0,8; 0,4). Ungleiche Raten sind nur für n = 4 und Last 70 und 80 % als Messreihe gespeichert (die Messreihe enthält zusätzlich 60 %, im Regler nicht wählbar), sonst im Einzellauf.")
    st.markdown("**Tafel**")
    t_wert = st.select_slider("Aktualisierungsabstand T", C.T_WAHL, key="t_slider", format_func=_t_format,
                              help="Die Tafel wird zu den Zeiten T, 2T, ... gesetzt, Zeit in Abfertigungszeiten. live: die Tafel zeigt immer den aktuellen Stand.")
    a_wert = st.select_slider("Anteil der Besucher, die der Tafel folgen", C.A_WAHL, key="a_slider", format_func=_prozent_format,
                              help="Die übrigen Besucher wählen gleichverteilt. Reiter 2 zeigt den Anteil als Variable, im Einzellauf wirkt er in jedem Reiter.")
    form = st.selectbox("Form der Tafel", C.FORMEN, key="form_select", format_func=C.FORM_NAMEN.get,
                        help="Wie die Tafel die Zahl zeigt (Reiter 3). Die Erklärtabelle steht dort; im Einzellauf wirkt die Form in jedem Reiter.")
    st.markdown("**Zufall**")
    seed = st.number_input("Zufalls-Seed des Einzellaufs", *(P.SETTING_SPECS["seed_input"].lo, P.SETTING_SPECS["seed_input"].hi), key="seed_input", step=1,
                           help="Startwert der Zufallszahlen im Einzellauf (SplitMix64). Die gespeicherten Messreihen haben feste Zufalls-Seeds.")
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=P.randomize_seed)

ansicht = st.segmented_control("Reiter", C.REITER, key=P.ANSICHT_KEY, format_func=C.REITER_NAMEN.get, label_visibility="collapsed")
ansicht = ansicht or C.REITER[0]
P.sync_query_params()

s = E.Settings(int(n), float(last), str(st.session_state["raten_radio"]), float(t_wert), float(a_wert), str(form), int(seed))
refs = _refs(s)
st.caption(f"**Frage dieses Reiters:** {T.REITER_FRAGEN[ansicht]}")


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 1: Schwelle

def reiter_schwelle():
    daten = D.laden("schwelle")
    raster = D.laden("raster")
    zelle = D.schwelle_zelle(s.n, s.last)
    if s.raten == "gleich" and zelle is not None:
        sch = E.schwelle(zelle["T"], zelle["w"], zelle["zufall"])
        i = zelle["T"].index(s.t)
        kachel(st.columns(4), [
            ("Tafel live", E.zahl(zelle["w"][0]), "Tafel immer aktuell: gemessen in der Messreihe, 12 Läufe."),
            (f"Tafel bei T = {s.t:g}", E.zahl(zelle["w"][i]), f"Standardfehler {E.zahl(zelle['se'][i], 3)}"),
            ("gleichverteilter Zufall", E.zahl(zelle["zufall"]), "Formel; bei gleichen Raten ist das auch die beste feste Aufteilung."),
            ("Schwelle T*", E.zahl(sch["tstar"], 1) if sch["art"] == "schnitt" else "–", "Ab hier ist die Tafel schlechter als der Zufall (interpoliert)."),
        ])
        st.plotly_chart(V.build_schwelle(zelle, s.t, sch), width="stretch", key="chart_schwelle")
        art, text = E.verdict_schwelle(zelle, s.t, daten["meta"])
        getattr(st, art)(text)
    elif s.raten == "ungleich" and s.n == 4 and D.ungleich_zeile(s.last) is not None:
        zeile = D.ungleich_zeile(s.last)
        Tn = D.naechster_wert(zeile["T"], s.t)
        if Tn != s.t:
            hinweis_messreihe(f"Für ungleiche Raten ist T = {s.t:g} nicht gemessen; gezeigt wird T = {Tn:g}.")
        st.markdown(f"**Ungleiche Raten (1,6; 1,2; 0,8; 0,4), Last {E.prozent(s.last)}:** gleichverteilter Zufall {E.tafel_zahl(zeile['w_gleich'])}, "
                    f"nach Raten {E.zahl(zeile['w_raten'])}, beste feste Aufteilung {E.zahl(zeile['w_best'])}.")
        art, text = E.verdict_ungleich(zeile, Tn)
        getattr(st, art)(text)
    else:
        hinweis_messreihe("Für diese Auswahl liegt keine gespeicherte Messreihe vor (Reiter 1: gleiche Raten, n = 2, 4, 8, Last 50 bis 90 %; ungleiche Raten: n = 4, Last 70 und 80 %). "
                          "Der Einzellauf unten misst sie neu.")

    st.subheader("Zufallsinstanzen: wie oft schadet die Tafel?")
    Tr = D.naechster_wert(raster["instanzen"][0]["T"], s.t)
    if Tr != s.t:
        hinweis_messreihe(f"Das Zufallsraster ist für T = 0, 2, 4, 8 gemessen; gezeigt wird T = {Tr:g}.")
    gegner = st.radio("Gegner", ("best", "gleich"), horizontal=True, key="raster_gegner", format_func={"best": "beste feste Aufteilung (alle Instanzen)", "gleich": "gleichverteilter Zufall (nur wo stabil)"}.get)
    st.plotly_chart(V.build_raster(raster, gegner), width="stretch", key="chart_raster")
    art, text = E.verdict_raster(raster, Tr)
    getattr(st, art)(text)
    sg = {sg_: E.auszaehlung_nach_sigma(raster, Tr, float(sg_)) for sg_ in raster["stabilitaet"]}
    zeilen = []
    for sg_, z in sg.items():
        inst, alle = E.instabil_anteil(raster, float(sg_))
        zeilen.append({"Streuung der Raten σ": float(sg_), "Zufallswahl instabil (Erzeuger)": 100 * inst / alle, "Instanzen mit stabilem Zufall": z["n"],
                       f"Tafel schlechter (T = {Tr:g})": 100 * z["schlechter"] / z["n"] if z["n"] else None})
    st.dataframe(zeilen, hide_index=True, column_config={
        "Streuung der Raten σ": st.column_config.NumberColumn(format="%.2f"),
        "Zufallswahl instabil (Erzeuger)": st.column_config.NumberColumn(format="%.1f %%"),
        f"Tafel schlechter (T = {Tr:g})": st.column_config.NumberColumn(format="%.0f %%", help="Anteil unter den Instanzen mit stabilem gleichverteiltem Zufall; wenige Instanzen je Zeile."),
    })
    st.caption("Der Anteil „schlechter“ hängt an der Mischung der Instanzen (Streuung der Raten, Last, Zahl der Fahrgeschäfte): Er ist keine allgemeine Zahl.")

    st.subheader("Gegenprobe: exakte Rechnung für zwei Fahrgeschäfte")
    exakt = D.laden("exakt")
    for sw in exakt["schwellen"]:
        z2 = D.schwelle_zelle(2, sw["last"])
        sim = E.schwelle(z2["T"], z2["w"], z2["zufall"]) if z2 else None
        art, text = E.verdict_exakt(sw, sim)
        getattr(st, art)(text)


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 2: Anteil

def reiter_anteil():
    anteil = D.laden("anteil")
    meta = anteil["meta"]
    if (s.n, s.last, s.raten) != (meta["n"], meta["last"], "gleich"):
        hinweis_messreihe(f"Die gespeicherte Messreihe dieses Reiters gilt für {meta['n']} gleiche Fahrgeschäfte und Last {E.prozent(meta['last'])}. Ihre Werte für n, Last und Raten "
                          "wirken hier nicht, sondern im Einzellauf unten.")
    Tn = D.naechster_wert(anteil["T"], s.t)
    if Tn != s.t:
        hinweis_messreihe(f"Dieser Reiter ist für T = 0, 2, 4, 8, 16 gemessen; gezeigt wird T = {Tn:g}.")
    a_sel = s.a
    spalte = {x[0]: x for x in E.anteil_spalte(anteil, Tn)}
    a_best, w_best, se_best, getrennt = E.bester_anteil(anteil, Tn)
    kachel(st.columns(4), [
        ("gleichverteilter Zufall", E.zahl(spalte[0.0][1]), "Gemessen mit denselben Läufen wie die Tabelle (Formel: 4,00)."),
        ("alle folgen der Tafel", E.zahl(spalte[1.0][1]), f"Standardfehler {E.zahl(spalte[1.0][2], 3)}"),
        (f"Anteil {E.prozent(a_sel)} folgt", E.zahl(spalte[a_sel][1]), f"Standardfehler {E.zahl(spalte[a_sel][2], 3)}"),
        ("bester Anteil (Rückblick)", f"{E.prozent(a_best)}: {E.zahl(w_best)}", "Bei T > 0 auf anderen Zufalls-Seeds gewählt als bewertet; bei live der kleinste gemessene Wert."),
    ])
    st.plotly_chart(V.build_anteil(anteil, Tn, a_sel), width="stretch", key="chart_anteil")
    art, text = E.verdict_anteil(anteil, Tn, a_sel)
    getattr(st, art)(text)
    st.markdown("**Abgestimmter Anteil gegen alle und gegen den Zufall (gepaart gemessen, Standardfehler der Differenz in Klammern):**")
    zeilen = [{"T": g["T"], "bester Anteil a*": 100 * g["astar"], "Wartezeit bei a*": g["w_astar"], "Wartezeit bei a = 100 %": g["w_eins"],
               "a* minus Zufall": g["d_astar"], "a = 100 % minus Zufall": g["d_eins"]} for g in anteil["gepaart"]]
    st.dataframe(zeilen, hide_index=True, column_config={
        "T": st.column_config.NumberColumn(format="%.0f"), "bester Anteil a*": st.column_config.NumberColumn(format="%.0f %%"),
        "Wartezeit bei a*": st.column_config.NumberColumn(format="%.2f"), "Wartezeit bei a = 100 %": st.column_config.NumberColumn(format="%.2f"),
        "a* minus Zufall": st.column_config.NumberColumn(format="%.2f"), "a = 100 % minus Zufall": st.column_config.NumberColumn(format="%.2f")})
    st.caption("Gemeingut-Bild: Folgen nur wenige der Tafel, sinkt die mittlere Wartezeit aller Besucher (ob Folger mehr gewinnen als Nichtfolger, weisen die Messreihen nicht aus); folgen alle, wird der Vorteil zur Herde. Dass Besucher in der Zahl a* folgen, ist nicht gezeigt: a* ist ein Rückblick-Optimum.")
    ex = D.laden("exakt")["anteil"]
    st.markdown(f"**Gegenprobe exakt (n = 2, Last {E.prozent(ex['last'])}, gleichverteilter Zufall {E.zahl(ex['zufall'])}):**")
    st.dataframe([{"Anteil": 100 * z["a"], **{("live" if c["T"] == 0 else f"T = {c['T']:g}"): c["w"] for c in z["zellen"]}} for z in ex["zeilen"]], hide_index=True,
                 column_config={"Anteil": st.column_config.NumberColumn(format="%.0f %%")})


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 3: Gestaltung

def reiter_gestaltung():
    g = D.laden("gestaltung")
    if (s.n, s.last, s.raten) != (4, 0.8, "gleich"):
        hinweis_messreihe("Die gespeicherten Messreihen dieses Reiters gelten für 4 gleiche Fahrgeschäfte und Last 80 % (Tafel aus den letzten k Wartezeiten: Last 70 und 90 %; "
                          "zwei Tafeln: n = 4 und 8, Last 80 und 90 %). Ihre Werte für n, Last und Raten wirken hier nicht, sondern im Einzellauf unten.")
    with st.expander("Erklärtabelle der Formen", expanded=False):
        st.markdown(T.FORM_TABELLE)
    gewaehlt = "✅ gewählt: " + C.FORM_NAMEN[s.form]
    st.caption(gewaehlt)

    st.subheader("Gerundet" + ("  ◀ gewählt" if s.form.startswith("q") or s.form == "fein" else ""))
    Tg = D.naechster_wert(sorted({z["T"] for z in g["rund"]["zellen"]}), s.t)
    if Tg != s.t:
        hinweis_messreihe(f"Gemessen ist T = 0, 2, 4, 8; gezeigt wird T = {Tg:g}.")
    q_sel = float(s.form[1:]) if s.form.startswith("q") else 0.0
    st.plotly_chart(V.build_rund(g["rund"], Tg, q_sel), width="stretch", key="chart_rund")
    art, text = E.verdict_rund(g["rund"], Tg)
    getattr(st, art)(text)

    st.subheader("Laufend verzögert" + ("  ◀ gewählt" if s.form == "verz" else ""))
    Tv = D.naechster_wert([z["delta"] for z in g["verzoegert"]["zeilen"]], s.t if s.t > 0 else 1.0)
    if Tv != s.t:
        hinweis_messreihe(f"Gemessen ist die Verzögerung 1, 2, 4, 8; gezeigt wird {Tv:g}.")
    st.dataframe([{"Verzögerung bzw. T": z["delta"], "laufend verzögert": z["w_verz"], "alle T gesetzt": z["w_periodisch"]} for z in g["verzoegert"]["zeilen"]], hide_index=True,
                 column_config={"Verzögerung bzw. T": st.column_config.NumberColumn(format="%.0f"), "laufend verzögert": st.column_config.NumberColumn(format="%.2f"),
                                "alle T gesetzt": st.column_config.NumberColumn(format="%.2f")})
    art, text = E.verdict_verzoegert(g["verzoegert"], Tv)
    getattr(st, art)(text)

    st.subheader("Mittel der letzten k Wartezeiten" + ("  ◀ gewählt" if s.form.startswith("k") else ""))
    zeilen = []
    for z in g["lastk"]:
        zeilen.append({"Last": 100 * z["last"], "gleichverteilter Zufall": z["zufall_sim"], "aktuelle Tafel": z["live"],
                       **{f"k = {k}": v["w"] for k, v in z["k"].items()}})
    st.dataframe(zeilen, hide_index=True, column_config={"Last": st.column_config.NumberColumn(format="%.0f %%"), **{c: st.column_config.NumberColumn(format="%.2f") for c in zeilen[0] if c != "Last"}})
    art, text = E.verdict_lastk(g["lastk"])
    getattr(st, art)(text)

    st.subheader("Nur zwei zufällige Tafeln" + ("  ◀ gewählt" if s.form == "d2" else ""))
    wahl = st.radio("Fall", [(z["n"], z["last"]) for z in g["zwei"]], horizontal=True, key="zwei_fall", format_func=lambda x: f"n = {x[0]}, Last {E.prozent(x[1])}")
    z = E.zwei_zeile(g["zwei"], *wahl)
    Tz = D.naechster_wert(z["T"], s.t)
    if Tz != s.t:
        hinweis_messreihe(f"Gemessen ist T = 0, 2, 4, 8, 16; gezeigt wird T = {Tz:g}.")
    st.plotly_chart(V.build_zwei(z, Tz), width="stretch", key="chart_zwei")
    art, text = E.verdict_zwei(z, Tz)
    getattr(st, art)(text)


{"schwelle": reiter_schwelle, "anteil": reiter_anteil, "gestaltung": reiter_gestaltung}[ansicht]()

# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Einzellauf (gilt in jedem Reiter, nutzt jeden Regler der Seitenleiste)

st.markdown("---")
st.markdown("## 🔬 Ihr Szenario: neu gemessen")
st.caption(f"Misst genau Ihre Einstellung der Seitenleiste ({s.n} Fahrgeschäfte, Last {E.prozent(s.last)}, Raten {s.raten}, T = {s.t:g}, Anteil {E.prozent(s.a)}, {C.FORM_NAMEN[s.form]}) "
           f"mit {C.LIVE_LAEUFE} Läufen zu je {E.ganz(C.LIVE_KUNDEN)} Besuchern; das ist eine Stichprobe mit größerem Messfehler als die Messreihen.")
with st.spinner("Messe Ihr Szenario ..."):
    live = _live(s)
refs = live["refs"]
kachel(st.columns(4), [
    ("Tafel (gemessen)", E.zahl(live["w"]), f"Mittel über {C.LIVE_LAEUFE} Läufe, Standardfehler {E.zahl(live['se'], 3)}"),
    ("gleichverteilter Zufall", E.tafel_zahl(refs["gleich"]), "Formel; „instabil“, wenn ein Fahrgeschäft mehr Zulauf als Abfertigungsrate bekäme."),
    ("Zufall nach Raten", E.zahl(refs["raten"]), "Formel: Anteile proportional zu den Raten."),
    ("beste feste Aufteilung", E.zahl(refs["best"]), "Formel, konvexe Optimierung: kleinste mittlere Wartezeit aller festen Aufteilungen."),
])
art, text = E.verdict_live(s, live)
getattr(st, art)(text)
if live["exakt"] is not None:
    ex = live["exakt"]
    st.info(f"Exakte Kette für n = 2 (ungerundete Tafel): Wartezeit {E.zahl(ex['w'])}; Masse an der Kappung K = {C.EXAKT_K}: {ex['kappung']:.1e}. "
            "Je kleiner diese Masse, desto genauer; bei Last 90 % und langem T ist sie nicht mehr klein.")
st.caption(f"Gepaart gemessen (gleiche Zufalls-Seeds): Tafel minus gleichverteilter Zufall {E.zahl(live['d'])} ± {E.zahl(live['se_d'], 3)} (Standardfehler).")

st.markdown("---")

# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Expander

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_wege, tab_gegner, tab_exakt, tab_hand, tab_einheit = st.tabs(["Rechenwege", "Vergleichsverfahren", "🧮 Exakte Kette (n = 2)", "Handbeispiel", "Einheiten"])
    with tab_wege:
        st.markdown(
            "Drei voneinander unabhängige Rechenwege: **(1) Formeln** (M/M/1 je Fahrgeschäft) für alle Verfahren ohne Tafel, **(2) die exakte Kette** für zwei Fahrgeschäfte "
            "(Zustand: Zahl der Besucher an beiden Fahrgeschäften, Aktualisierung als eingebettete Kette, Uniformisierung), **(3) die kundenweise Simulation** (je Besucher eine "
            "Lindley-Rekursion, kein Ereignisstrom). Die Tests rechnen die Kette zusätzlich mit der Matrixexponentialfunktion von scipy und mit Werten einer früheren Rechnung nach "
            "und vergleichen die Simulation mit der Kette (mindestens drei Zufalls-Seed-Gruppen).\n\n"
            "Zufall: SplitMix64, je Strom (Ankünfte, Abfertigungszeiten, Entscheidungen, Gleichstände) ein eigener Startzustand aus dem Zufalls-Seed. Alle Regeln desselben Zufalls-Seeds "
            "benutzen dieselben Zufallszahlen, deshalb sind Unterschiede gepaart gemessen.")
    with tab_gegner:
        st.markdown(
            "- **Gleichverteilter Zufall** (jeder Besucher wirft eine Münze): Formel. Bei ungleichen Raten oft instabil: dann steht „instabil“ statt einer Zahl.\n"
            "- **Zufall nach Raten**: Anteile proportional zur Rate.\n"
            "- **Beste feste Aufteilung**: die Anteile, die die mittlere Wartezeit minimieren (konvexes Problem, SLSQP, ohne Zufalls-Seed). Das ist der strengste Gegner ohne Zustandsinformation: eine Tafel muss auch diese schlagen.\n"
            "- **Nicht gebaut:** Wahlregeln, die aus angezeigten Längen, dem Alter der Angabe und der Ankunftsrate Wahlwahrscheinlichkeiten bestimmen (load interpretation, Dahlin); sie wären ein weiterer Gegner und sind hier nicht gemessen.")
        refs_tab = [{"n": s.n, "Raten": s.raten, "Last": 100 * s.last, "gleichverteilt": refs["gleich"], "nach Raten": refs["raten"], "beste feste Aufteilung": refs["best"]}]
        st.dataframe(refs_tab, hide_index=True, column_config={"Last": st.column_config.NumberColumn(format="%.0f %%"), **{c: st.column_config.NumberColumn(format="%.2f") for c in ("gleichverteilt", "nach Raten", "beste feste Aufteilung")}})
    with tab_exakt:
        st.markdown("Die exakte Kette ist ein Gegenstück zur Simulation, nicht Ersatz: Sie gilt nur für n = 2. Im Einzellauf oben erscheint sie, wenn n = 2 und die Form „fein“ gewählt ist.")
        ex = D.laden("exakt")
        st.dataframe([{"mu": ", ".join(f"{m:g}" for m in f["mu"]), "Zulauf": f["lam"], "T": f["T"], "Anteil a": f["a"], "Wartezeit": f["w"], "Masse an der Kappung": f"{f['kappung']:.1e}"} for f in ex["faelle"]],
                     hide_index=True, column_config={"Wartezeit": st.column_config.NumberColumn(format="%.4f")})
    with tab_hand:
        st.markdown("Zwei Fahrgeschäfte, vier Besucher, feste Fahrzeit 1 (nur hier), niemand fährt ab, bevor alle da sind; Summe der Wartezeiten der vier Besucher, alle Münzfolgen aufgezählt "
                    "(exakte Brüche, `anz_hand.py`). Von Hand nachrechenbar (die Rechnung steht in `tests/test_handbeispiele.py`).")
        h = _hand()
        st.dataframe([{"Fall": k, "Summe der Wartezeiten": float(v), "als Bruch": str(v)} for k, v in h.items()], hide_index=True,
                     column_config={"Summe der Wartezeiten": st.column_config.NumberColumn(format="%.3f")})
        st.caption("A: beide leer. B: ein Fahrgeschäft hat einen Besucher (Herd: alle gehen zum leeren). C: nur ein Drittel folgt der veralteten Tafel aus B. D: gerundete Tafel, aus „Fahrgeschäft 2 ist länger“ wird Gleichstand.")
    with tab_einheit:
        st.markdown("Die Demo rechnet in **Abfertigungszeiten**. Wer Minuten lesen will, setzt eine Abfertigungsdauer als **Annahme** ein; das ist keine Parkangabe.")
        dauer = st.number_input("Abfertigungsdauer eines Fahrgeschäfts in Minuten (Annahme)", 0.5, 30.0, 3.0, step=0.5, key="minuten_input")
        st.markdown(f"Die gemessene Wartezeit Ihres Szenarios von {E.zahl(live['w'])} Abfertigungszeiten wären bei {E.zahl(dauer, 1)} Minuten je Abfertigung **{E.zahl(live['w'] * dauer, 1)} Minuten** "
                    f"Warten bis zum Einstieg; die Tafel T = {s.t:g} entspräche {E.zahl(s.t * dauer, 1)} Minuten.")

with st.expander("🚧 Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(T.ASSUMPTIONS_MARKDOWN)
    st.markdown(T.PROBLEME_MARKDOWN)

with st.expander("🔗 Verwandtes: virtuelle Schlange und Tagesroute (nicht gebaut)"):
    r_zeilen = []
    for r in (0.1, 0.3, 0.5):
        c = K.cobham(0.9, r)
        r_zeilen.append({"Anteil mit Vorrang": 100 * r, "Wartezeit Vorrang": c["vorrang"], "Wartezeit übrige": c["normal"], "Mittel über alle": c["mittel"], "ohne Vorrang": c["fifo"]})
    st.markdown("**Virtuelle Schlange (Reservierung mit Vorrang).** Bei einer Abfertigung, Last 90 % und gleicher Abfertigungszeit verschiebt Vorrang Wartezeit auf die übrigen Besucher, "
                "das Mittel über alle bleibt gleich (Cobham; die einzelne Schlange steht in `priority-queue-demo`):")
    st.dataframe(r_zeilen, hide_index=True, column_config={"Anteil mit Vorrang": st.column_config.NumberColumn(format="%.0f %%"), **{c: st.column_config.NumberColumn(format="%.2f") for c in list(r_zeilen[0])[1:]}})
    fg = K.freihaltung_gitter()
    st.markdown(f"Eine **starre Freihaltung** (ein fester Teil der Abfertigung nur für Reservierte) war auf einem Raster von {fg['kombinationen']} Kombinationen (Last 50 bis 95 %, Anteil Reservierte "
                f"5 bis 60 %, Freihalteanteil 5 bis 95 %), von denen {fg['stabil']} beide Teilschlangen stabil hielten, in {fg['beide_besser']} nie für beide Gruppen besser als Vorrang. "
                "Das ist eine Rasterprüfung, kein Beweis; erwartet wird es, weil das Teilen einer Abfertigung in zwei Poisson-Teilströme das Mittel gegenüber dem gemeinsamen Betrieb verschlechtert. "
                "Dass Reservierte eine andere Bahn zusätzlich belasten, wäre eine Annahme über deren Zusatzlast und ist hier nicht gerechnet.")
    st.markdown("**Tagesroute.** Wie eine Tafel die Reihenfolge der Fahrgeschäfte in einem Besuchertag verändert, braucht ein anderes Modell (Routen statt einer einzelnen Wahl) und ist hier nicht gebaut; "
                "verwandt sind `gewinn-touren-demo`, `time-dependent-demo` und `nash-demo`. Die Herde bei aktueller Tafel steht in `nash-demo` und `sitzplatz-demo`, die Wahl nach der Länge von d Schlangen "
                "mit sofortiger, exakter Auskunft in `power-of-d-demo`; neu ist hier die Alterung der Auskunft, der Anteil der Besucher und die Gestaltung. Das Herdenverhalten selbst ist bekannt.")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/anzeige-veraltet-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Zahl $n$ der Fahrgeschäfte, ihre Abfertigungsraten $\mu_j$, die Ankunftsrate $\lambda$, der Aktualisierungsabstand $T$ und der Anteil $a$ der Besucher, die der Tafel folgen. Gesucht ist die mittlere Wartezeit $W$ bis zum Einstieg.

| Symbol | Bedeutung |
|---|---|
| $n$ | Zahl der Fahrgeschäfte |
| $\mu_j$ | Abfertigungsrate des Fahrgeschäfts $j$ (Mittel 1) |
| $\lambda$ | Ankunftsrate der Besucher (Poisson) |
| $\rho$ | Last, $\lambda$ geteilt durch die Summe der Abfertigungsraten |
| $N_j(t)$ | Zahl der Besucher am Fahrgeschäft $j$ (Schlange plus Fahrt) |
| $T$ | Aktualisierungsabstand der Tafel |
| $D_j(t)$ | angezeigte Zeit am Fahrgeschäft $j$ |
| $a$ | Anteil der Besucher, die der Tafel folgen |
| $p_j$ | Anteil der Besucher, die blind zu $j$ gehen (feste Aufteilung) |
| $W$ | mittlere Wartezeit bis Einstieg |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/anzeige-veraltet-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("Last:")
    st.latex(r"\rho=\frac{\lambda}{\sum_j \mu_j}")
    st.markdown("Angezeigte Zeit (zu den Zeiten T, 2T, ... gesetzt):")
    st.latex(r"D_j(t)=\frac{N_j(\lfloor t/T\rfloor\,T)+1}{\mu_j}")
    st.markdown("Ein Besucher, der der Tafel folgt, wählt (Gleichstand zufällig):")
    st.latex(r"j^{*}(t)=\arg\min_j D_j(t)")
    st.markdown("Gleichverteilter Zufall, jedes Fahrgeschäft M/M/1 mit Zulauf λ/n (instabil, wenn λ/n ≥ μ_j für ein j):")
    st.latex(r"W_{\mathrm{gleich}}=\frac1n\sum_{j=1}^{n}\frac{\lambda/n}{\mu_j\,(\mu_j-\lambda/n)}")
    st.markdown("Beste feste Aufteilung (konvex, ohne Zufall):")
    st.latex(r"W_{\mathrm{best}}=\min_{p\ge 0,\ \sum_j p_j=1}\ \sum_{j}p_j\,\frac{\lambda p_j}{\mu_j\,(\mu_j-\lambda p_j)}")
    st.markdown("Exakte Kette für n = 2: Zustand (N₁, N₂), bei K gekappt; die Zahl der Wartenden steht im Zeitmittel der eingebetteten Kette zu den Aktualisierungszeitpunkten (π P = π):")
    st.latex(r"\bar{\pi}=\frac1T\,\pi\int_0^{T}e^{Qt}\,dt \qquad\text{mit dem Erzeuger } Q \text{ der Zustandskette, der Regel gemäß der Tafel zu Beginn der Periode}")
    st.markdown("Wartezeit bis Einstieg nach Little (Besucher in der Schlange ohne den in der Fahrt):")
    st.latex(r"W=\frac{\mathbb{E}\left[\sum_j (N_j-1)^{+}\right]}{\lambda}")
    st.markdown("Das ist ein vollständiges Modell der Rechnung dieser Demo, mit den Annahmen aus dem Expander „Annahmen, Grenzen und bekannte Probleme“ (Poisson-Ankünfte, exponentielle Abfertigung, eine Abfertigung je Fahrgeschäft, FIFO). "
                "Nicht in den Formeln: die Simulation für n > 2 (kundenweise Lindley-Rekursion) und die Formen der Tafel in Reiter 3; sie ändern nur D_j(t).")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Freizeit und Veranstaltungen](https://sebastianhanisch.net/freizeit-veranstaltungen.html)."
)
