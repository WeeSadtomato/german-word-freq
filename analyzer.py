"""
analyzer.py – Core German text analysis engine.

Provides:
  - German-aware sentence splitting
  - Word tokenisation & normalisation
  - Single spaCy pass: lemmatisation + English/foreign-word detection + person-name NER
  - Frequency counting with per-word sentence context
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional


# ──────────────────────────────────────────────────────────────────────────────
# Data classes
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class WordEntry:
    """Holds the frequency and sentence context for a single canonical word."""

    word: str              # the canonical form shown in the UI (lemma or normalised surface)
    count: int             # total occurrences (all surface forms combined)
    sentences: list[str] = field(default_factory=list)
    forms: list[str] = field(default_factory=list)   # surface forms counted under this entry

    @property
    def sentence_count(self) -> int:
        return len(self.sentences)


@dataclass
class AnalysisResult:
    """Complete result of analysing a piece of text."""

    entries: list[WordEntry]       # sorted by descending frequency
    total_words: int               # raw token count (before filtering)
    unique_words: int              # distinct canonical words after filtering
    total_sentences: int
    char_count: int
    detected_names: set[str] = field(default_factory=set)
    detected_english: set[str] = field(default_factory=set)

    def top_n(self, n: int) -> list[WordEntry]:
        return self.entries[:n]


# ──────────────────────────────────────────────────────────────────────────────
# spaCy model loading  (cached so we pay the cost only once per session)
# ──────────────────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _load_spacy_ner_only():
    """
    Light model: NER only (no tagger / lemmatiser).
    Used when only person-name removal is requested.
    """
    try:
        import spacy
        return spacy.load(
            "de_core_news_sm",
            disable=["tagger", "parser", "lemmatizer"],
        )
    except Exception:
        return None


@lru_cache(maxsize=1)
def _load_spacy_full():
    """
    Full pipeline: tagger + morphologiser + lemmatiser + NER.
    Used when lemmatisation and/or English filtering is requested.
    """
    try:
        import spacy
        return spacy.load("de_core_news_sm")
    except Exception:
        return None


# ──────────────────────────────────────────────────────────────────────────────
# Single spaCy pass – returns lemma map, English words, person names
# ──────────────────────────────────────────────────────────────────────────────

_ALPHA_RE = re.compile(r"^[^\W\d_]+$", re.UNICODE)


def _spacy_analyse(
    text: str,
    need_lemmas: bool,
    need_english: bool,
    need_names: bool,
    chunk_size: int = 100_000,
) -> tuple[dict[str, str], set[str], set[str]]:
    """
    Run one spaCy pass and return:

    Returns
    -------
    lemma_dict
        Mapping  lowercased-surface-form  →  lowercased-lemma.
        Only populated when *need_lemmas* is True.
    english_words
        Lowercased tokens identified as foreign/English
        (``pos_ == 'X'``  and  ``lemma_ == '--'``).
        Only populated when *need_english* is True.
    person_names
        Lowercased alphabetic tokens that are part of a PER entity.
        Only populated when *need_names* is True.
    """
    # Choose the appropriate model
    if need_lemmas or need_english:
        nlp = _load_spacy_full()
    else:
        nlp = _load_spacy_ner_only()

    if nlp is None:
        return {}, set(), set()

    lemma_dict: dict[str, str] = {}
    english_words: set[str] = set()
    person_names: set[str] = set()

    for start in range(0, len(text), chunk_size):
        chunk = text[start : start + chunk_size]
        try:
            doc = nlp(chunk)
        except Exception:
            continue

        # ── NER: collect PER entity tokens ────────────────────────────────
        if need_names:
            for ent in doc.ents:
                if ent.label_ == "PER":
                    for tok in ent:
                        w = tok.text.strip()
                        if len(w) >= 2 and _ALPHA_RE.match(w):
                            person_names.add(w.lower())

        # ── Per-token: lemma + English detection ──────────────────────────
        for tok in doc:
            if not tok.is_alpha:
                continue

            surface = tok.text.lower()
            lemma = tok.lemma_

            if need_lemmas:
                # spaCy uses '--' when it cannot assign a lemma
                if lemma and lemma != "--" and surface not in lemma_dict:
                    lemma_dict[surface] = lemma.lower()

            if need_english:
                # pos_ == 'X'  →  foreign / unrecognised by the German model
                # lemma_ == '--' →  not in the German vocabulary
                if tok.pos_ == "X" and lemma == "--":
                    english_words.add(surface)

    return lemma_dict, english_words, person_names


# backward-compat public function still works
def detect_person_names(text: str, chunk_size: int = 100_000) -> set[str]:
    """Return lowercased person-name tokens found by spaCy NER."""
    _, _, names = _spacy_analyse(
        text,
        need_lemmas=False,
        need_english=False,
        need_names=True,
        chunk_size=chunk_size,
    )
    return names


# ──────────────────────────────────────────────────────────────────────────────
# German abbreviation list
# ──────────────────────────────────────────────────────────────────────────────

_ABBREVIATIONS: set[str] = {
    "Dr", "Prof", "Hr", "Fr", "St", "Mag", "Ing", "Dipl",
    "Nr", "Str", "Abs", "Bd", "Bl", "Br", "bzgl", "bzw", "ca",
    "dgl", "ebd", "evtl", "ggf", "inkl", "insb",
    "Jh", "Jt", "Jg", "jmd", "jmdn", "jmdm", "Kap",
    "Mio", "Mrd", "sog", "usw", "vgl", "zzgl",
    "Jan", "Feb", "Mrz", "Mär", "Apr", "Jun", "Jul",
    "Aug", "Sep", "Okt", "Nov", "Dez",
    "Abb", "Anm", "Aufl", "Ausg", "bes", "dt", "eig",
    "engl", "frz", "hg", "Hg", "hrsg", "Hrsg",
    "lat", "lt", "max", "min", "mind", "Tab",
}

_PLACEHOLDER = "\u2024"  # ONE DOT LEADER
_ABBREV_RE = re.compile(
    r"(?<!\w)("
    + "|".join(re.escape(a) for a in sorted(_ABBREVIATIONS, key=len, reverse=True))
    + r")\.",
    re.UNICODE,
)

_SENT_BOUNDARY_RE = re.compile(
    r'(?<=[.!?…])\s+(?=[A-ZÄÖÜ\u201e\u201c\u00ab\u00bb"\'])',
    re.UNICODE,
)
_PARA_RE = re.compile(r"\n{2,}")


# ──────────────────────────────────────────────────────────────────────────────
# Sentence splitting
# ──────────────────────────────────────────────────────────────────────────────

def split_sentences(text: str) -> list[str]:
    """Split German text into sentences (paragraph-aware, abbreviation-safe)."""
    protected = _ABBREV_RE.sub(lambda m: m.group(1) + _PLACEHOLDER, text)
    sentences: list[str] = []
    for para in _PARA_RE.split(protected):
        para = para.strip()
        if not para:
            continue
        for s in _SENT_BOUNDARY_RE.split(para):
            s = s.replace(_PLACEHOLDER, ".").strip()
            if s:
                sentences.append(s)
    return sentences if sentences else [text.strip()]


# ──────────────────────────────────────────────────────────────────────────────
# Tokeniser
# ──────────────────────────────────────────────────────────────────────────────

_TOKEN_RE = re.compile(
    r"[^\W\d_][\w\u00e4\u00f6\u00fc\u00c4\u00d6\u00dc\u00df]*",
    re.UNICODE,
)


def tokenize(text: str) -> list[str]:
    """Return alphabetic word tokens (no digits, no punctuation)."""
    return _TOKEN_RE.findall(text)


# ──────────────────────────────────────────────────────────────────────────────
# Core analyser
# ──────────────────────────────────────────────────────────────────────────────

def analyze_text(
    text: str,
    remove_stopwords: bool = True,
    min_word_length: int = 2,
    stopwords: Optional[set[str]] = None,
    remove_person_names: bool = False,
    filter_english: bool = True,
    use_lemmatization: bool = True,
    extra_exclusions: Optional[set[str]] = None,
) -> AnalysisResult:
    """
    Analyse *text* and return word frequencies with sentence context.

    Parameters
    ----------
    text
        Raw German text (already decoded to ``str``).
    remove_stopwords
        Filter common German function words.
    min_word_length
        Ignore tokens shorter than this many characters.
    stopwords
        Override the built-in German stop-word list.
    remove_person_names
        Run spaCy NER and remove person names from results.
    filter_english
        Remove English / foreign words detected via spaCy
        (tokens where ``pos_ == 'X'`` and ``lemma_ == '--'``).
    use_lemmatization
        Group all inflected forms of a word under their common lemma.
        E.g. "geht", "ging", "gehen"  →  all counted under "gehen".
    extra_exclusions
        Additional words (lowercased) to exclude regardless of other settings.

    Returns
    -------
    AnalysisResult
        ``entries`` sorted by descending frequency.
        Each ``WordEntry.forms`` lists the surface forms merged under that entry.
        ``detected_names`` / ``detected_english`` contain the removed word sets.
    """
    from german_stopwords import GERMAN_STOPWORDS

    # ── Build effective stop-word set ──────────────────────────────────────
    if stopwords is None:
        effective_sw: set[str] = set(GERMAN_STOPWORDS) if remove_stopwords else set()
    else:
        effective_sw = set(stopwords)

    if extra_exclusions:
        effective_sw |= {w.lower().strip() for w in extra_exclusions if w.strip()}

    text = text.strip()
    if not text:
        return AnalysisResult(
            entries=[], total_words=0, unique_words=0,
            total_sentences=0, char_count=0,
        )

    # ── Single spaCy pass (only when needed) ──────────────────────────────
    need_spacy = remove_person_names or filter_english or use_lemmatization
    lemma_dict: dict[str, str] = {}
    detected_english: set[str] = set()
    detected_names: set[str] = set()

    if need_spacy:
        lemma_dict, detected_english, detected_names = _spacy_analyse(
            text,
            need_lemmas=use_lemmatization,
            need_english=filter_english,
            need_names=remove_person_names,
        )

    if remove_person_names:
        effective_sw |= detected_names
    if filter_english:
        effective_sw |= detected_english

    # ── Sentence-level frequency counting ─────────────────────────────────
    sentences = split_sentences(text)

    # canonical_key → list[sentence_string]
    key_to_sentences: dict[str, list[str]] = defaultdict(list)
    # canonical_key → Counter of surface forms
    key_to_forms: dict[str, Counter] = defaultdict(Counter)
    # canonical_key → total count
    key_counts: Counter[str] = Counter()
    total_raw = 0

    for sentence in sentences:
        tokens = tokenize(sentence)
        seen_this: set[str] = set()  # deduplicate sentence recording per key

        for surface in tokens:
            total_raw += 1
            norm = surface.lower()

            # Length filter
            if len(norm) < min_word_length:
                continue

            # Resolve canonical key: use lemma when available, else surface
            if use_lemmatization and norm in lemma_dict:
                key = lemma_dict[norm]
            else:
                key = norm

            # Stop-word / exclusion filter  (check both surface and key)
            if norm in effective_sw or key in effective_sw:
                continue

            key_counts[key] += 1
            key_to_forms[key][norm] += 1

            if key not in seen_this:
                key_to_sentences[key].append(sentence.strip())
                seen_this.add(key)

    # ── Build sorted entries ───────────────────────────────────────────────
    entries: list[WordEntry] = []
    for key, count in key_counts.most_common():
        # surface forms sorted by frequency descending
        forms_sorted = [f for f, _ in key_to_forms[key].most_common()]
        entries.append(
            WordEntry(
                word=key,
                count=count,
                sentences=key_to_sentences[key],
                forms=forms_sorted,
            )
        )

    return AnalysisResult(
        entries=entries,
        total_words=total_raw,
        unique_words=len(key_counts),
        total_sentences=len(sentences),
        char_count=len(text),
        detected_names=detected_names,
        detected_english=detected_english,
    )
