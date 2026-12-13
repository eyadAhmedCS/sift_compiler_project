# Sift

A compiler front-end for **Sift**, a simple language for data scientists.
Phase 1 is the scanner, Phase 2 the SLR(1) parser and Phase 3 the type/scope checker,
the Python code generator and the window.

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

Type a Sift program, upload the CSV files it loads, and press **Run**.
Run goes scanner -> parser -> checker -> Python -> run, and stops at the first phase
that finds errors. The window shows the result and these tabs:

| Tab | What it shows |
| --- | --- |
| Tokens | token count, token list, identifier table, lexical errors |
| Parse | the shift-reduce trace, "Parsing successful" and the parse tree |
| Problems | every error with its line number |
| Scopes | the checker's symbol table: name, kind, type, scope, line |
| Python code | the generated pandas/matplotlib code |

If a CSV file is not uploaded, the window also looks for it in the project folder
(`students.csv` and `sales.csv` are included as samples).

## Files

| File | Purpose |
| --- | --- |
| `lexer.py` | Phase 1: the scanner |
| `Parser/sift_parser.py` | Phase 2: table-driven shift-reduce driver, trace, tree, syntax errors |
| `Parser/lr_table.py` | Phase 2: the SLR(1) ACTION/GOTO table (made by `Parser/Table_generation/make_table.py`) |
| `checker.py` | Phase 3: symbol table, scopes and type rules |
| `codegen.py` | Phase 3: parse tree -> Python code |
| `runtime.py` | Phase 3: `pd.read_csv`, `show` and `plot` used by the generated code, CSV error messages |
| `app.py` | The Streamlit window |
| `students.csv`, `sales.csv` | Sample data |
| `tests/files/` | Test programs for each phase |
