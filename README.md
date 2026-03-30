# 📖 Deutsches Wortfrequenz-Analysator

A Streamlit web app that analyses **word frequencies in German texts** and shows every sentence in which a given word appears.

---

## Features

- 📂 **Three input modes** — upload a `.txt`/`.md` file, paste text directly, or use the built-in Grimm fairy-tale sample
- 📊 **Interactive charts** — Bar chart, Treemap, or Pie chart of the top-N most frequent words
- 🔍 **Word Explorer** — searchable, sortable word list with frequency progress bars
- 📄 **Sentence context** — click any word to see every sentence it appears in, with the word highlighted in yellow
- 🛑 **German stop-word filtering** — 200+ common German function words removed automatically (toggleable)
- ⚙️ **Configurable** — minimum word length, top-N display, max sentences per word, chart type
- 📋 **Full frequency table** — filterable by word and minimum frequency
- ⬇️ **Export** — download results as CSV or TSV (word, frequency, sentence count, all sentences)

---

## Project Structure

```
german_sapcy/
├── app.py                 # Streamlit web application (main entry point)
├── analyzer.py            # Core analysis engine (sentence splitting, tokenisation, frequency counting)
├── german_stopwords.py    # 200+ German stop words
├── sample_book.txt        # Built-in sample text (Grimm's fairy tales excerpts)
├── requirements.txt       # Python dependencies
└── README.md              # This file
```

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the app

```bash
streamlit run app.py
```

The app will open automatically at `http://localhost:8501`.

---

## How to Use

1. **Choose an input method** using the tabs at the top:
   - **Datei hochladen** — upload any `.txt` or `.md` file encoded in UTF-8 or Latin-1
   - **Text einfügen** — paste German text directly into the text box
   - **Beispieltext** — click *Beispieltext verwenden* to load the built-in Grimm sample

2. **Adjust settings** in the left sidebar:
   | Setting | Default | Description |
   |---|---|---|
   | Stoppwörter entfernen | ✅ On | Filter out common German function words |
   | Minimale Wortlänge | 3 | Ignore tokens shorter than N characters |
   | Top-N Wörter | 40 | Words shown in the frequency chart |
   | Max. Sätze pro Wort | 6 | Sentence examples shown in the context panel |
   | Diagramm-Typ | Balken | Bar / Treemap / Pie chart |

3. **Explore results**:
   - Read the four statistics cards (total words, unique words, sentences, characters)
   - Browse the interactive frequency chart
   - Use the **Wort-Explorer** to search for a specific word
   - Select any word from the dropdown to see all its **sentence contexts** with the word highlighted
   - Scroll down for the full filterable word table

4. **Export** — click the download button to save results as CSV or TSV.

---

## How It Works

### Sentence Splitting (`analyzer.py → split_sentences`)

German text is split into sentences using a two-pass strategy:

1. **Abbreviation protection** — periods after known German abbreviations (`Dr.`, `Prof.`, `ca.`, `usw.`, …) are temporarily replaced with a Unicode placeholder so they don't falsely trigger a sentence boundary.
2. **Paragraph split** — blank lines are treated as hard sentence boundaries.
3. **Sentence boundary regex** — splits on `.`, `!`, `?` followed by whitespace and an uppercase letter (matching standard German capitalisation rules).

### Tokenisation

Words are extracted with a Unicode-aware regex that correctly handles German umlauts (`ä ö ü Ä Ö Ü`) and the sharp-S (`ß`). Pure digits and punctuation are excluded.

### Normalisation

All tokens are lowercased. Umlauts are **preserved** (not transliterated) so that `über` and `uber` remain distinct, and the displayed results always show the authentic German form.

### Frequency Counting

`collections.Counter` counts normalised tokens. For sentence context, each sentence is recorded **at most once** per word to avoid duplicate entries when a word appears multiple times in the same sentence.

---

## Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | Web UI framework |
| `pandas` | Tabular data display and CSV export |
| `plotly` | Interactive charts (bar, treemap, pie) |

All are pure Python / pre-compiled wheels — no spaCy model download required.

---

## Analysing Your Own German Book

1. Find a plain-text German e-book (e.g. from [Project Gutenberg](https://www.gutenberg.org/browse/languages/de))
2. Save it as a `.txt` file in **UTF-8** encoding
3. Use the **Datei hochladen** tab to load it
4. The app will handle texts of any size — Gutenberg novels typically complete in under a second

---

## License

MIT — free to use and modify.