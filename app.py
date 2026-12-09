import streamlit as st
from lexer import run
 
st.title("Sift")
 
code = st.text_area("Program", height=300)
 
if st.button("Run"):
    tokens, symbols, errors = run("program.sift", code)
 
    st.write(f"Total tokens: {len(tokens)}")
 
    st.subheader("Tokens")
    st.dataframe([{"type": t.type, "line": t.line, "lexeme": t.value} for t in tokens])
 
    st.subheader("Symbol table")
    st.dataframe([{"identifier": name, "first line": line} for name, line in symbols.items()])
 
    for e in errors:
        st.error(f"Line {e.pos_start.ln + 1}: {e.error_name} - {e.details}")