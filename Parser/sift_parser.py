from .lr_table import ACTION, GOTO

# The grammar. The rule number is the line position (0 to 34), same as the SLR table.
GRAMMAR = """
S' -> program
program -> ANALYSIS ID stmts END
stmts -> stmts stmt
stmts ->
stmt -> LOAD ID FROM STRLIT WITH ( cols )
stmt -> LET ID ASSIGN expr
stmt -> ID ASSIGN expr
stmt -> KEEP ID WHERE cond
stmt -> SORT ID BY ID order
stmt -> SHOW expr
stmt -> PLOT kind ID ID BY ID
stmt -> IF cond THEN stmts DONE
stmt -> IF cond THEN stmts OTHERWISE stmts DONE
cols -> cols , col
cols -> col
col -> ID type
type -> NUMBER_T
type -> TEXT_T
order -> ASC
order -> DESC
kind -> BAR
kind -> LINE
cond -> expr RELOP expr
expr -> expr + term
expr -> expr - term
expr -> term
term -> term * factor
term -> term / factor
term -> factor
factor -> NUMLIT
factor -> STRLIT
factor -> ID
factor -> ID ( ID . ID )
factor -> ID ( ID )
factor -> ( expr )
"""

PRODUCTIONS = []                     # list of (left side, [right side symbols])
for line in GRAMMAR.strip().splitlines():
    left, right = line.split("->")
    PRODUCTIONS.append((left.strip(), right.split()))


def to_parser_tokens(tokens):
    """Scanner tokens -> list of (grammar symbol, text, line), ending with $."""
    result = []
    for t in tokens:
        if t.type == "KEYWORD":
            symbol = {"number": "NUMBER_T", "text": "TEXT_T"}.get(t.value, t.value.upper())
        elif t.type == "IDENTIFIER":
            symbol = "ID"
        elif t.type == "NUMBER":
            symbol = "NUMLIT"
        elif t.type == "TEXT":
            symbol = "STRLIT"
        elif t.value == "=":
            symbol = "ASSIGN"
        elif t.value in ("==", "!=", "<", ">", "<=", ">="):
            symbol = "RELOP"
        else:
            symbol = t.value          # + - * / ( ) , .
        result.append((symbol, t.value, t.line))

    last_line = tokens[-1].line if tokens else 1
    result.append(("$", "$", last_line))
    return result


def parse(tokens):
    """Returns (trace, tree, error). On success error is None; on failure tree is None."""
    symbols = to_parser_tokens(tokens)
    pos = 0
    stack = [0]          # state, symbol, state, symbol, ..., state
    nodes = []           # a tree node (name, children, text, line) for every symbol on the stack
    trace = []

    while True:
        state = stack[-1]
        symbol, text, line = symbols[pos]
        action = ACTION.get((state, symbol))

        step = len(trace) + 1
        stack_text = " ".join(str(x) for x in stack)
        input_text = " ".join(s for s, _, _ in symbols[pos:])

        if action is None:                                   # syntax error
            trace.append((step, stack_text, input_text, "error"))
            expected = ", ".join(sorted(s for (st, s) in ACTION if st == state))
            found = "end of program" if symbol == "$" else text
            return trace, None, f"Line {line}: I expected {expected}, but found {found}."

        if action == "acc":                                  # accept
            trace.append((step, stack_text, input_text, "accept"))
            return trace, nodes[0], None

        if action[0] == "s":                                 # shift
            trace.append((step, stack_text, input_text, action))
            stack += [symbol, int(action[1:])]
            nodes.append((symbol, [], text, line))
            pos += 1

        else:                                                # reduce
            left, right = PRODUCTIONS[int(action[1:])]
            n = len(right)
            trace.append((step, stack_text, input_text, f"{action}: {left} -> {' '.join(right)}"))

            children = nodes[len(nodes) - n:]
            del nodes[len(nodes) - n:]
            del stack[len(stack) - 2 * n:]

            if n == 0:
                children = [("ε", [], None, line)]
            stack += [left, GOTO[(stack[-1], left)]]
            nodes.append((left, children, None, children[0][3]))


# use some help from claude
def tree_to_text(node, prefix="", is_last=True, is_root=True):
    name, children, text, _ = node
    if children:                                  # it has children: a rule that was reduced
        name = "<" + name + ">"
    elif text is not None:                        # a token: show its text next to its type
        name = f"{name} ({text})"

    if is_root:
        line, child_prefix = name, ""
    else:
        line = prefix + ("└── " if is_last else "├── ") + name
        child_prefix = prefix + ("    " if is_last else "│   ")

    lines = [line]
    for i, child in enumerate(children):
        lines.append(tree_to_text(child, child_prefix, i == len(children) - 1, False))
    return "\n".join(lines)