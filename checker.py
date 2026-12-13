# ---------------------------------------------------------------
# Phase 3 - checker: symbol table, scopes and type rules
# A tree node is (name, children, text, line)
# ---------------------------------------------------------------

def get_statements(stmts_node):
    result = []
    while len(stmts_node[1]) == 2:        # stmts -> stmts stmt
        result.append(stmts_node[1][1])   # the stmt on the right
        stmts_node = stmts_node[1][0]     # go to the stmts on the left
    result.reverse()                      # they were collected from last to first
    return result


def get_columns(cols_node):
    result = []
    while True:
        kids = cols_node[1]
        col = kids[2] if len(kids) == 3 else kids[0]      # cols -> cols , col   OR   cols -> col
        name = col[1][0][2]                               # the ID of the column
        type_ = "number" if col[1][1][1][0][0] == "NUMBER_T" else "text"
        result.insert(0, (name, type_))
        if len(kids) == 1:
            break
        cols_node = kids[0]
    return result


# ---------- symbol table and scopes ----------

def new_scopes():
    return [{}]                      # scopes[0] is the global scope


def declare(scopes, name, info, errors, line):
    if name in scopes[-1]:
        errors.append(f"Line {line}: {name} was already made on line {scopes[-1][name]['line']}.")
    else:
        scopes[-1][name] = info


def lookup(scopes, name):
    for scope in reversed(scopes):   # look in the newest scope first
        if name in scope:
            return scope[name]
    return None


def scope_label(scopes):
    return "global" if len(scopes) == 1 else f"block {len(scopes) - 1}"


def add_symbol(scopes, name, kind, type_, line, errors, rows, columns=None):
    """declare() + one row for the Symbol table shown in the window."""
    before = len(errors)
    info = {"kind": kind, "type": type_, "line": line}
    if columns is not None:
        info["columns"] = columns
    declare(scopes, name, info, errors, line)
    if len(errors) == before:                         # it was really declared
        rows.append({"name": name, "kind": kind, "type": type_,
                     "scope": scope_label(scopes), "line": line})
        for col_name, col_type in (columns or {}).items():
            rows.append({"name": col_name, "kind": "column", "type": col_type,
                         "scope": name, "line": line})


def get_table(scopes, name, line, errors):
    info = lookup(scopes, name)
    if info is None:
        errors.append(f"Line {line}: {name} was never loaded. Load it first with load.")
        return None
    if info["kind"] != "table":
        errors.append(f"Line {line}: {name} is not a table.")
        return None
    return info


# ---------- types of expressions ----------
# returns "number", "text" or "table". None means: an error was already reported.

node_types = {}          # id(node) -> "number" / "text" / "table"; the code generator reads it


def type_of(node, scopes, errors, table=None):
    t = _type_of(node, scopes, errors, table)
    node_types[id(node)] = t
    return t


def _type_of(node, scopes, errors, table=None):
    # table = (name, info) of the table in "keep t where ...": its columns are looked up first
    name, kids = node[0], node[1]

    if name in ("expr", "term"):
        if len(kids) == 1:
            return type_of(kids[0], scopes, errors, table)
        left = type_of(kids[0], scopes, errors, table)
        right = type_of(kids[2], scopes, errors, table)
        return arithmetic(kids[1][2], left, right, kids[1][3], errors)

    # factor
    first = kids[0]
    if len(kids) == 3:                                  # ( expr )
        return type_of(kids[1], scopes, errors, table)
    if first[0] == "NUMLIT":                            # rule 1
        return "number"
    if first[0] == "STRLIT":
        return "text"
    line = first[3]
    if len(kids) == 1:                                  # a name
        return type_of_name(first[2], line, scopes, errors, table)
    if len(kids) == 6:                                  # f(t.c)
        return check_aggregate(first[2], kids[2][2], kids[4][2], line, scopes, errors)
    return check_count(first[2], kids[2][2], line, scopes, errors)      # f(t)


def type_of_name(name, line, scopes, errors, table):
    if table is not None and name in table[1]["columns"]:     # column scope first
        return table[1]["columns"][name]
    info = lookup(scopes, name)
    if info is None:
        if table is not None:
            errors.append(f"Line {line}: {name} is not a column of {table[0]}.")
        else:
            errors.append(f"Line {line}: {name} was never made. Make it first with let.")
        return None
    return None if info["type"] == "unknown" else info["type"]


def arithmetic(op, left, right, line, errors):
    if left is None or right is None:
        return None
    if "table" in (left, right):
        errors.append(f"Line {line}: a table cannot be used with {op}.")
        return None
    if op == "+":                                       # rule 4: + joins text
        return "text" if "text" in (left, right) else "number"
    if left == "number" and right == "number":          # rule 3
        return "number"
    errors.append(f"Line {line}: {op} needs two numbers, but one side is text.")
    return None


def check_aggregate(func, table_name, col, line, scopes, errors):    # rule 5
    if func == "count":
        errors.append(f"Line {line}: count needs a table, like count({table_name}).")
        return None
    if func not in ("mean", "sum", "min", "max"):
        errors.append(f"Line {line}: {func} is not a function. Use mean, sum, min, max or count.")
        return None
    table = get_table(scopes, table_name, line, errors)
    if table is None:
        return None
    if col not in table["columns"]:
        errors.append(f"Line {line}: {table_name} has no column called {col}.")
        return None
    if table["columns"][col] != "number":
        errors.append(f"Line {line}: {func} needs a number column, but {col} is {table['columns'][col]}.")
        return None
    return "number"


def check_count(func, arg, line, scopes, errors):                    # rule 6
    if func in ("mean", "sum", "min", "max"):
        errors.append(f"Line {line}: {func} needs table.column, like {func}({arg}.column_name).")
        return None
    if func != "count":
        errors.append(f"Line {line}: {func} is not a function. Use mean, sum, min, max or count.")
        return None
    info = lookup(scopes, arg)
    if info is None:
        errors.append(f"Line {line}: {arg} was never loaded. Load it first with load.")
        return None
    if info["kind"] != "table":
        errors.append(f"Line {line}: count needs a table, but {arg} is {info['type']}.")
        return None
    return "number"


def check_condition(cond_node, scopes, errors, table=None):          # rule 7
    left = type_of(cond_node[1][0], scopes, errors, table)
    right = type_of(cond_node[1][2], scopes, errors, table)
    op, line = cond_node[1][1][2], cond_node[1][1][3]
    if left is None or right is None:
        return
    if "table" in (left, right):
        errors.append(f"Line {line}: a table cannot be compared.")
    elif left != right:
        errors.append(f"Line {line}: cannot compare {left} with {right}.")
    elif left == "text" and op not in ("==", "!="):
        errors.append(f"Line {line}: text can only be compared with == or !=, not {op}.")


# ---------- statements ----------

def check_statements(statements, scopes, errors, rows):
    for s in statements:
        kids = s[1]
        kind = kids[0][0]            # LOAD, LET, ID (assignment), KEEP, SORT, SHOW, PLOT, IF
        line = s[3]

        if kind == "LOAD":
            cols = get_columns(kids[6])
            names = [c for c, _ in cols]
            for c in set(names):
                if names.count(c) > 1:
                    errors.append(f"Line {line}: column {c} is listed twice.")
            add_symbol(scopes, kids[1][2], "table", "table", line, errors, rows, dict(cols))

        elif kind == "LET":                                   # rule 2
            t = type_of(kids[3], scopes, errors)
            if t == "table":
                errors.append(f"Line {line}: a variable must hold a number or text, not a table.")
                t = None
            add_symbol(scopes, kids[1][2], "variable", t or "unknown", line, errors, rows)

        elif kind == "ID":                                    # x = expr
            name = kids[0][2]
            t = type_of(kids[2], scopes, errors)
            info = lookup(scopes, name)
            if info is None:
                errors.append(f"Line {line}: {name} was never made. Make it first with let.")
            elif info["kind"] != "variable":
                errors.append(f"Line {line}: {name} is a table, not a variable.")
            elif t is not None and info["type"] not in ("unknown", t):
                errors.append(f"Line {line}: {name} holds {info['type']}, but this value is {t}.")

        elif kind == "KEEP":
            table = get_table(scopes, kids[1][2], line, errors)
            if table is not None:
                check_condition(kids[3], scopes, errors, (kids[1][2], table))

        elif kind == "SORT":
            table = get_table(scopes, kids[1][2], line, errors)
            if table is not None and kids[3][2] not in table["columns"]:
                errors.append(f"Line {line}: {kids[1][2]} has no column called {kids[3][2]}.")

        elif kind == "SHOW":
            type_of(kids[1], scopes, errors)

        elif kind == "PLOT":                                  # rule 8
            table = get_table(scopes, kids[2][2], line, errors)
            if table is not None:
                y, x = kids[3][2], kids[5][2]
                for c in (y, x):
                    if c not in table["columns"]:
                        errors.append(f"Line {line}: {kids[2][2]} has no column called {c}.")
                if y in table["columns"] and table["columns"][y] != "number":
                    errors.append(f"Line {line}: plot needs a number column for y, but {y} is {table['columns'][y]}.")

        elif kind == "IF":
            check_condition(kids[1], scopes, errors)
            scopes.append({})                                 # block scope for the then part
            check_statements(get_statements(kids[3]), scopes, errors, rows)
            scopes.pop()
            if len(kids) == 7:                                # there is an otherwise part
                scopes.append({})
                check_statements(get_statements(kids[5]), scopes, errors, rows)
                scopes.pop()


def check(tree):
    node_types.clear()
    scopes = new_scopes()
    errors = []
    rows = []
    check_statements(get_statements(tree[1][2]), scopes, errors, rows)
    return errors, rows
