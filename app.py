import streamlit as st
from lexer import run
from Parser.sift_parser import parse, tree_to_text
from checker import check
from codegen import generate
from runtime import run_python

st.title("Sift")

code = st.text_area("Program", height=400)
uploaded = st.file_uploader("CSV files used by the program", type="csv", accept_multiple_files=True)

if st.button("Run"):
    if not code.strip():
        st.warning("Type a program first.")
        st.stop()

    files = {f.name: f.getvalue() for f in uploaded}

    # scanner -> parser -> checker -> Python -> run; stop at the first phase that finds errors
    tokens, symbols, errors = run("program.sift", code)
    lexical = [f"Line {e.pos_start.ln + 1}: {e.error_name} - {e.details}" for e in errors]

    problems = list(lexical)
    stopped_at = "scanner" if lexical else None
    trace, tree, rows, py_code, output = [], None, [], None, []

    if not lexical:
        trace, tree, syntax_error = parse(tokens)
        if syntax_error:
            problems.append(syntax_error)
            stopped_at = "parser"
            tree = None

    if tree is not None:
        check_errors, rows = check(tree)
        if check_errors:
            problems += check_errors
            stopped_at = "checker"
        else:
            py_code = generate(tree)
            output, run_error = run_python(py_code, files)
            if run_error:
                problems.append(run_error)
                stopped_at = "run"

    # ----- result -----
    st.subheader("Result")
    for kind, value in output:
        if kind == "text":
            st.text(value)
        elif kind == "table":
            st.dataframe(value)
        else:
            st.pyplot(value)
    if stopped_at:
        st.error(f"Stopped at the {stopped_at}. See the Problems tab.")

    tab_tokens, tab_parse, tab_problems, tab_scopes, tab_python = st.tabs(
        ["Tokens", "Parse", "Problems", "Scopes", "Python code"])

    with tab_tokens:
        st.write(f"Total tokens: {len(tokens)}")
        st.dataframe([{"type": t.type, "line": t.line, "lexeme": t.value} for t in tokens])
        st.subheader("Symbol table")
        st.dataframe([{"identifier": name, "first line": line} for name, line in symbols.items()])
        for message in lexical:
            st.error(message)

    with tab_parse:
        if lexical:
            st.warning("Fix the lexical errors first. The parser was not run.")
        else:
            st.dataframe([{"step": s, "stack": a, "input": b, "action": c} for s, a, b, c in trace])
            if tree is None:
                st.error(problems[-1])
            else:
                st.success("Parsing successful")
                st.code(tree_to_text(tree), language=None)

    with tab_problems:
        if problems:
            for message in problems:
                st.error(message)
        else:
            st.success("No problems found.")

    with tab_scopes:
        if rows:
            st.dataframe(rows)
        else:
            st.info("The scopes and the symbol table appear after the checker runs.")

    with tab_python:
        if py_code:
            st.code(py_code, language="python")
        else:
            st.info("The Python code appears when the checker finds no errors.")
