# Sift

A small compiler front-end for **Sift**, a simple language for data scientists.
Currently implemented: **Phase 1 – Scanner** (tokens, symbol table, lexical errors) with a Streamlit window.

## Requirements

- Python 3.9+

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
python -m streamlit run app.py
```

Then open http://localhost:8501 if the browser does not open by itself.

Type a Sift program in the editor and press **Run** to see the total token count,
the token list, the symbol table and any lexical errors with their line numbers.

## Run the scanner alone (no window)

```bash
python lexer.py
```

## Files

| File | Purpose |
| --- | --- |
| `lexer.py` | The scanner: tokens, symbol table and lexical errors |
| `app.py` | The Streamlit window |
| `requirements.txt` | Python dependencies |
| `tests/` | Test programs |