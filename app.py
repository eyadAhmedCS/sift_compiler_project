import streamlit as st
from lexer import run
from Parser.sift_parser import parse, tree_to_text

st.title("Sift")

code = st.text_area("Program", height=500)

if st.button("Run"):
    tokens, symbols, errors = run("program.sift", code)

    tab_tokens, tab_parse = st.tabs(["Tokens", "Parse"])

    with tab_tokens:
        st.write(f"Total tokens: {len(tokens)}")
        st.dataframe([{"type": t.type, "line": t.line, "lexeme": t.value} for t in tokens])
        st.subheader("Symbol table")
        st.dataframe([{"identifier": name, "first line": line} for name, line in symbols.items()])
        for e in errors:
            st.error(f"Line {e.pos_start.ln + 1}: {e.error_name} - {e.details}")

    with tab_parse:
        if errors:
            st.warning("Fix the lexical errors first. The parser was not run.")
        else:
            trace, tree, error = parse(tokens)
            st.dataframe([{"step": s, "stack": a, "input": b, "action": c} for s, a, b, c in trace])
            if error:
                st.error(error)
            else:
                st.success("Parsing successful")
                st.code(tree_to_text(tree), language=None)