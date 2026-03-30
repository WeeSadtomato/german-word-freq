"""
Deutsches Wortfrequenz-Analysator  –  app.py
=============================================
Streamlit web app that analyses word frequencies in German texts and
shows every sentence in which a given word appears.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import plotly.express as px
import streamlit as st

from analyzer import AnalysisResult, WordEntry, analyze_text

# ──────────────────────────────────────────────────────────────────────────────
# Page configuration
# ──────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Deutsches Wortfrequenz-Analysator",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────────────────────
# Global CSS
# ──────────────────────────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
    /* ── Typography ── */
    .main-title {
        font-size: 2.3rem;
        font-weight: 700;
        color: #1f4e79;
        margin-bottom: 0.15rem;
        letter-spacing: -0.5px;
    }
    .sub-title {
        font-size: 1.02rem;
        color: #5a6a7a;
        margin-bottom: 1.4rem;
    }

    /* ── Metric cards ── */
    .metric-box {
        background: #f0f5ff;
        border: 1px solid #c5d6f0;
        border-radius: 12px;
        padding: 14px 20px;
        text-align: center;
    }
    .metric-num {
        font-size: 2rem;
        font-weight: 700;
        color: #1f4e79;
        line-height: 1.15;
    }
    .metric-lbl {
        font-size: 0.80rem;
        color: #6a7a8a;
        margin-top: 3px;
    }

    /* ── Word chip & frequency badge ── */
    .word-chip {
        display: inline-block;
        background: #1f4e79;
        color: #fff;
        border-radius: 999px;
        padding: 4px 14px;
        font-size: 0.92rem;
        font-weight: 600;
        margin-right: 6px;
        letter-spacing: 0.3px;
    }
    .freq-badge {
        display: inline-block;
        background: #e6f4ea;
        color: #2e7d32;
        border: 1px solid #a5d6a7;
        border-radius: 999px;
        padding: 3px 11px;
        font-size: 0.82rem;
        font-weight: 600;
    }

    /* ── Sentence cards ── */
    .sentence-card {
        background: #fafbfc;
        border-left: 4px solid #1f4e79;
        border-radius: 0 8px 8px 0;
        padding: 10px 15px;
        margin: 7px 0;
        font-size: 0.92rem;
        line-height: 1.65;
        color: #2c3e50;
    }
    .sentence-num {
        font-size: 0.74rem;
        color: #aaa;
        margin-bottom: 3px;
    }

    /* ── Highlight ── */
    .hl {
        background: #fff176;
        border-radius: 3px;
        padding: 1px 3px;
        font-weight: 700;
        color: #1a237e;
    }

    /* ── Divider ── */
    hr.sect {
        border: none;
        border-top: 1px solid #e2e8f0;
        margin: 1.4rem 0;
    }

    /* ── Section sub-header ── */
    .sect-hdr {
        font-size: 1.12rem;
        font-weight: 600;
        color: #1f4e79;
        margin-bottom: 0.6rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────────────────────────────────────

def _esc(text: str) -> str:
    """Minimal HTML escaping so raw text is safe to inject into HTML."""
    return (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
    )


def _highlight(sentence: str, forms: list[str]) -> str:
    """
    Highlight every surface form (inflected variants) of a word in *sentence*.
    The sentence is HTML-escaped first so injected spans are safe.
    """
    safe = _esc(sentence)
    if not forms:
        return safe
    pattern = re.compile(
        "|".join(re.escape(f) for f in forms),
        re.IGNORECASE | re.UNICODE,
    )
    return pattern.sub(lambda m: f'<span class="hl">{m.group()}</span>', safe)


def _decode_uploaded(raw: bytes) -> str | None:
    """Try common encodings and return the decoded string, or None on failure."""
    for enc in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


# ──────────────────────────────────────────────────────────────────────────────
# Page header
# ──────────────────────────────────────────────────────────────────────────────

st.markdown(
    '<div class="main-title">📖 Deutsches Wortfrequenz-Analysator</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="sub-title">'
    "Analysiere die Wortfrequenz in deutschen Texten und zeige alle Sätze, "
    "in denen ein Wort vorkommt."
    "</div>",
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────────────────────────────────────
# Sidebar – analysis settings
# ──────────────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.header("⚙️ Einstellungen")

    remove_sw = st.toggle(
        "Stoppwörter entfernen",
        value=True,
        help="Häufige deutsche Funktionswörter (der, die, das, und …) aus den Ergebnissen ausblenden.",
    )

    remove_names = st.toggle(
        "👤 Personennamen ausblenden",
        value=True,
        help="Erkennt Personennamen automatisch mit spaCy NER (de_core_news_sm) und blendet sie aus.",
    )

    filter_english = st.toggle(
        "🇬🇧 Englische Wörter filtern",
        value=True,
        help="Entfernt englische / fremdsprachige Tokens (spaCy erkennt sie an pos=X und lemma='--).",
    )

    use_lemma = st.toggle(
        "📚 Grundformen zusammenfassen",
        value=True,
        help="Zählt alle Konjugationen / Deklinationen eines Wortes zusammen "
             "(z. B. geht, ging, gegangen → gehen).",
    )

    min_len = st.slider(
        "Minimale Wortlänge",
        min_value=1,
        max_value=10,
        value=3,
        help="Wörter mit weniger Zeichen als diesem Wert werden ignoriert.",
    )

    top_n = st.slider(
        "Top-N Wörter im Diagramm",
        min_value=5,
        max_value=200,
        value=40,
        step=5,
        help="Wie viele der häufigsten Wörter im Diagramm angezeigt werden.",
    )

    max_sents = st.slider(
        "Max. Sätze pro Wort",
        min_value=1,
        max_value=30,
        value=6,
        help="Maximale Anzahl von Beispiel-Sätzen, die pro Wort angezeigt werden.",
    )

    st.markdown("---")
    st.markdown("**Diagramm-Typ**")
    chart_type = st.radio(
        "chart_type",
        ["📊 Balken", "🗺️ Treemap", "🥧 Kreisdiagramm"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("**Weitere Ausschlüsse**")
    custom_exclusions_raw = st.text_area(
        "Zusätzliche Wörter ausschließen:",
        placeholder="z. B. wolf, grossmutter, koenig\n(ein Wort pro Zeile oder kommagetrennt)",
        height=90,
        help="Diese Wörter werden unabhängig von den anderen Einstellungen aus den Ergebnissen entfernt.",
    )

    st.markdown("---")
    st.markdown("**Export**")
    export_fmt = st.selectbox("Dateiformat", ["CSV (Komma)", "TSV (Tab)"])

# ──────────────────────────────────────────────────────────────────────────────
# Text input  (three tabs: file upload / paste / built-in sample)
# ──────────────────────────────────────────────────────────────────────────────

tab_file, tab_paste, tab_sample = st.tabs(
    ["📂 Datei hochladen", "✏️ Text einfügen", "🔖 Beispieltext"]
)

text: str = ""

with tab_file:
    uploaded = st.file_uploader(
        "Deutsche Textdatei hochladen (.txt, .md)",
        type=["txt", "md"],
        help="Unterstützte Kodierungen: UTF-8, Latin-1, CP-1252.",
    )
    if uploaded is not None:
        decoded = _decode_uploaded(uploaded.read())
        if decoded is None:
            st.error(
                "Die Datei konnte nicht dekodiert werden. "
                "Bitte UTF-8 oder Latin-1 verwenden."
            )
        else:
            text = decoded
            st.success(
                f"✅ **{uploaded.name}** geladen – "
                f"{len(text):,} Zeichen in {len(text.splitlines()):,} Zeilen."
            )

with tab_paste:
    pasted = st.text_area(
        "Deutschen Text hier einfügen:",
        height=230,
        placeholder="Füge hier einen beliebigen deutschen Text ein …",
    )
    if pasted.strip():
        text = pasted

with tab_sample:
    _sample_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_book.txt")
    if os.path.exists(_sample_path):
        with open(_sample_path, encoding="utf-8") as _fh:
            _sample_text = _fh.read()

        st.text_area(
            "Vorschau (erste 500 Zeichen):",
            value=_sample_text[:500] + " …",
            height=160,
            disabled=True,
        )
        if st.button("✅ Beispieltext verwenden", type="primary"):
            st.session_state["use_sample"] = _sample_text
            st.rerun()
    else:
        st.warning("`sample_book.txt` wurde nicht gefunden.")

# Allow the sample button to persist across reruns
if "use_sample" in st.session_state and not text:
    text = st.session_state["use_sample"]

# ──────────────────────────────────────────────────────────────────────────────
# Gate: no text yet
# ──────────────────────────────────────────────────────────────────────────────

if not text.strip():
    st.info(
        "⬆️  Bitte eine Textdatei hochladen, Text einfügen "
        "oder den **Beispieltext** im dritten Tab verwenden."
    )
    st.stop()

# ──────────────────────────────────────────────────────────────────────────────
# Run analysis
# ──────────────────────────────────────────────────────────────────────────────

# Parse custom exclusions from the sidebar text area
_raw = custom_exclusions_raw.replace(",", "\n")
extra_excl: set[str] = {w.strip().lower() for w in _raw.splitlines() if w.strip()}

with st.spinner("Analysiere Text … (spaCy läuft beim ersten Mal etwas länger)"):
    result: AnalysisResult = analyze_text(
        text,
        remove_stopwords=remove_sw,
        min_word_length=min_len,
        remove_person_names=remove_names,
        filter_english=filter_english,
        use_lemmatization=use_lemma,
        extra_exclusions=extra_excl if extra_excl else None,
    )

# ── Show detected names banner ────────────────────────────────────────────────
def _pill(word: str, bg: str, fg: str) -> str:
    return (
        f'<span style="background:{bg};color:{fg};border-radius:999px;'
        f'padding:2px 10px;font-size:0.84rem;font-weight:600;'
        f'display:inline-block;margin:2px">{_esc(word)}</span>'
    )

if remove_names and result.detected_names:
    all_names = sorted(result.detected_names)
    with st.expander(
        f"👤 {len(all_names)} Personennamen erkannt und entfernt – zum Anzeigen klicken",
        expanded=False,
    ):
        st.markdown(
            " ".join(_pill(n, "#fce4ec", "#880e4f") for n in all_names),
            unsafe_allow_html=True,
        )
        st.caption("Tipp: Falsch erkannte Wörter einfach in «Zusätzliche Wörter ausschließen» nicht eintragen, oder den Schalter deaktivieren.")

if filter_english and result.detected_english:
    eng_words = sorted(result.detected_english)
    with st.expander(
        f"🇬🇧 {len(eng_words)} englische / fremdsprachige Wörter entfernt – zum Anzeigen klicken",
        expanded=False,
    ):
        st.markdown(
            " ".join(_pill(w, "#e3f2fd", "#0d47a1") for w in eng_words),
            unsafe_allow_html=True,
        )
        st.caption("Tipp: Fälschlicherweise gefilterte Wörter via «Zusätzliche Wörter ausschließen» nicht ausschließen, oder den Schalter deaktivieren.")

if extra_excl:
    st.info(f"🚫 Manuell ausgeschlossen: **{', '.join(sorted(extra_excl))}**")

if not result.entries:
    st.warning(
        "Es wurden keine Wörter gefunden. "
        "Bitte die Mindestlänge verringern oder Stoppwörter aktivieren."
    )
    st.stop()

# ──────────────────────────────────────────────────────────────────────────────
# Statistics row
# ──────────────────────────────────────────────────────────────────────────────

st.markdown('<hr class="sect">', unsafe_allow_html=True)

col_a, col_b, col_c, col_d = st.columns(4)
for col, num, lbl in [
    (col_a, f"{result.total_words:,}",    "Wörter (gesamt)"),
    (col_b, f"{result.unique_words:,}",   "Einzigartige Wörter"),
    (col_c, f"{result.total_sentences:,}","Sätze erkannt"),
    (col_d, f"{result.char_count:,}",     "Zeichen"),
]:
    col.markdown(
        f'<div class="metric-box">'
        f'<div class="metric-num">{num}</div>'
        f'<div class="metric-lbl">{lbl}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

st.markdown('<hr class="sect">', unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────────
# Frequency chart
# ──────────────────────────────────────────────────────────────────────────────

st.markdown(f'<div class="sect-hdr">📊 Top {top_n} häufigste Wörter</div>', unsafe_allow_html=True)

df_chart = pd.DataFrame(
    [
        {"Wort": e.word, "Häufigkeit": e.count, "Sätze": e.sentence_count}
        for e in result.top_n(top_n)
    ]
)

if chart_type.startswith("📊"):
    fig = px.bar(
        df_chart,
        x="Wort",
        y="Häufigkeit",
        color="Häufigkeit",
        color_continuous_scale="Blues",
        hover_data={"Sätze": True, "Häufigkeit": True},
        labels={"Wort": "Wort", "Häufigkeit": "Häufigkeit"},
        height=430,
    )
    fig.update_layout(
        xaxis_tickangle=-42,
        coloraxis_showscale=False,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(t=10, b=10, l=0, r=0),
        font=dict(size=12),
    )
    fig.update_traces(marker_line_width=0)

elif chart_type.startswith("🗺️"):
    fig = px.treemap(
        df_chart,
        path=["Wort"],
        values="Häufigkeit",
        color="Häufigkeit",
        color_continuous_scale="Blues",
        hover_data={"Sätze": True},
        height=460,
    )
    fig.update_layout(margin=dict(t=10, b=10, l=0, r=0))
    fig.update_traces(textinfo="label+value")

else:  # Kreisdiagramm
    fig = px.pie(
        df_chart.head(20),
        names="Wort",
        values="Häufigkeit",
        hole=0.38,
        height=460,
    )
    fig.update_layout(margin=dict(t=10, b=10))
    fig.update_traces(textposition="inside", textinfo="percent+label")

st.plotly_chart(fig, use_container_width=True)

# ──────────────────────────────────────────────────────────────────────────────
# Word explorer  +  sentence context  (side by side)
# ──────────────────────────────────────────────────────────────────────────────

st.markdown('<hr class="sect">', unsafe_allow_html=True)
left, right = st.columns([1, 2], gap="large")

# ── Left column: searchable word list ──────────────────────────────────────

with left:
    st.markdown('<div class="sect-hdr">🔍 Wort-Explorer</div>', unsafe_allow_html=True)

    search = st.text_input(
        "Wort suchen:",
        placeholder="z. B. Wald, König, schön …",
        key="explorer_search",
    ).strip().lower()

    if search:
        filtered_entries = [e for e in result.entries if search in e.word]
        if not filtered_entries:
            st.caption("Kein Wort gefunden.")
    else:
        filtered_entries = result.entries

    df_words = pd.DataFrame(
        [
            {"Wort": e.word, "Häufigkeit": e.count, "Sätze": e.sentence_count}
            for e in filtered_entries[:150]
        ]
    )

    max_freq = result.entries[0].count if result.entries else 1
    st.dataframe(
        df_words,
        use_container_width=True,
        height=440,
        hide_index=True,
        column_config={
            "Häufigkeit": st.column_config.ProgressColumn(
                "Häufigkeit",
                format="%d",
                min_value=0,
                max_value=max_freq,
            ),
            "Sätze": st.column_config.NumberColumn("Sätze", format="%d"),
        },
    )

# ── Right column: sentence context ─────────────────────────────────────────

with right:
    st.markdown('<div class="sect-hdr">📄 Satz-Kontext</div>', unsafe_allow_html=True)

    word_options = [e.word for e in (filtered_entries[:150] if filtered_entries else [])]

    if not word_options:
        st.info("Kein Wort zur Auswahl vorhanden.")
    else:
        selected = st.selectbox(
            "Wort auswählen, um Fundstellen anzuzeigen:",
            word_options,
            key="context_select",
        )

        entry: WordEntry | None = next(
            (e for e in result.entries if e.word == selected), None
        )

        if entry:
            st.markdown(
                f'<span class="word-chip">{_esc(entry.word)}</span>'
                f'<span class="freq-badge">× {entry.count}</span>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f"<small style='color:#666'>Erscheint in "
                f"<b>{entry.sentence_count}</b> "
                f"{'Satz' if entry.sentence_count == 1 else 'Sätzen'}.</small>",
                unsafe_allow_html=True,
            )
            st.write("")

            # Show surface forms (inflected variants) as chips when lemmatisation is on
            if entry.forms and entry.forms != [entry.word]:
                forms_html = " ".join(
                    f'<span style="background:#e8eaf6;color:#283593;border-radius:999px;'
                    f'padding:2px 9px;font-size:0.78rem;font-weight:500;'
                    f'display:inline-block;margin:2px">{_esc(f)}</span>'
                    for f in entry.forms[:12]
                )
                suffix = f' <span style="color:#999;font-size:0.78rem">+{len(entry.forms)-12} weitere</span>' if len(entry.forms) > 12 else ""
                st.markdown(
                    f'<div style="margin-bottom:8px"><span style="font-size:0.8rem;color:#888">Gefundene Formen: </span>{forms_html}{suffix}</div>',
                    unsafe_allow_html=True,
                )

            visible = entry.sentences[:max_sents]
            for idx, sent in enumerate(visible, start=1):
                highlighted = _highlight(sent, entry.forms if entry.forms else [entry.word])
                st.markdown(
                    f'<div class="sentence-card">'
                    f'<div class="sentence-num">#{idx}</div>'
                    f"{highlighted}"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            remaining = len(entry.sentences) - max_sents
            if remaining > 0:
                st.caption(
                    f"… und **{remaining}** weitere "
                    f"{'Satz' if remaining == 1 else 'Sätze'} "
                    f"(Regler «Max. Sätze» in der Seitenleiste erhöhen)."
                )

# ──────────────────────────────────────────────────────────────────────────────
# Full frequency table
# ──────────────────────────────────────────────────────────────────────────────

st.markdown('<hr class="sect">', unsafe_allow_html=True)
st.markdown('<div class="sect-hdr">📋 Vollständige Wortliste</div>', unsafe_allow_html=True)

df_full = pd.DataFrame(
    [
        {
            "Rang":          i + 1,
            "Wort":          e.word,
            "Häufigkeit":    e.count,
            "Anzahl Sätze":  e.sentence_count,
            "Erster Satz":   (e.sentences[0][:130] + " …") if e.sentences else "",
        }
        for i, e in enumerate(result.entries)
    ]
)

tbl_col1, tbl_col2 = st.columns([3, 1])
with tbl_col1:
    tbl_filter = st.text_input(
        "Tabelle filtern:",
        placeholder="Wort eingeben …",
        key="table_filter",
    )
with tbl_col2:
    min_freq = st.number_input(
        "Min. Häufigkeit",
        min_value=1,
        value=1,
        key="min_freq",
    )

df_display = df_full[df_full["Häufigkeit"] >= min_freq]
if tbl_filter.strip():
    df_display = df_display[
        df_display["Wort"].str.contains(tbl_filter.strip(), case=False, na=False)
    ]

st.dataframe(df_display, use_container_width=True, height=380, hide_index=True)

# ──────────────────────────────────────────────────────────────────────────────
# Export
# ──────────────────────────────────────────────────────────────────────────────

st.markdown('<hr class="sect">', unsafe_allow_html=True)

sep = "," if export_fmt.startswith("CSV") else "\t"
ext = "csv" if export_fmt.startswith("CSV") else "tsv"

df_export = pd.DataFrame(
    [
        {
            "Wort":           e.word,
            "Häufigkeit":     e.count,
            "Anzahl_Saetze":  e.sentence_count,
            "Alle_Saetze":    " | ".join(e.sentences),
        }
        for e in result.entries
    ]
)

export_bytes = df_export.to_csv(index=False, sep=sep).encode("utf-8-sig")

st.download_button(
    label=f"⬇️  Ergebnisse als {ext.upper()} herunterladen",
    data=export_bytes,
    file_name=f"wortfrequenz.{ext}",
    mime="text/csv",
    type="primary",
)

st.caption(
    "Tipp: Die exportierte Datei enthält alle Wörter mit Häufigkeit, "
    "Satzanzahl und allen gefundenen Sätzen, getrennt durch ' | '."
)
