# ---------------------------------------------------------------
# Phase 3 - code generator: Sift parse tree -> Python (pandas + matplotlib)
# Run it only after check() found no errors.
# A tree node is (name, children, text, line)
# ---------------------------------------------------------------
import json
import keyword

from checker import get_statements, get_columns, node_types

# names the generated code itself uses, a Sift name like these gets an underscore added
RESERVED = set(keyword.kwlist) | {"str", "len", "pd", "show", "plot"}


def number_text(text):
    return str(float(text)) if "." in text else str(int(text))        # 007 -> 7


class Generator:
    def __init__(self):
        self.lines = []
        self.scopes = [{}]        # Sift name -> Python name, one dict per scope
        self.used = set()         # every Python name already given
        self.table_columns = {}   # Python table name -> its column names

    # ----- names -----
    def declare(self, name):
        base = name + "_" if name in RESERVED else name
        py, k = base, 2
        while py in self.used:                    # a let inside a block must not overwrite an outer variable
            py = f"{base}_{k}"
            k += 1
        self.used.add(py)
        self.scopes[-1][name] = py
        return py

    def find(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name

    # ----- expressions -----
    def expr(self, node, table=None):
        # table = Python name of the table in "keep t where ...": its columns come first
        name, kids = node[0], node[1]

        if name in ("expr", "term"):
            if len(kids) == 1:
                return self.expr(kids[0], table)
            left = self.expr(kids[0], table)
            right = self.expr(kids[2], table)
            op = kids[1][2]
            if op == "+" and node_types.get(id(node)) == "text":
                return f"str({left}) + str({right})"                  # + joins text
            return f"{left} {op} {right}"

        first = kids[0]                                               # factor
        if len(kids) == 3:
            return "(" + self.expr(kids[1], table) + ")"
        if first[0] == "NUMLIT":
            return number_text(first[2])
        if first[0] == "STRLIT":
            return json.dumps(first[2][1:-1], ensure_ascii=False)
        if len(kids) == 1:
            if table is not None and first[2] in self.table_columns[table]:
                return f'{table}["{first[2]}"]'
            return self.find(first[2])
        if len(kids) == 6:                                            # mean(t.c) ...
            return f'{self.find(kids[2][2])}["{kids[4][2]}"].{first[2]}()'
        return f"len({self.find(kids[2][2])})"                        # count(t)

    def condition(self, node, table=None):
        left = self.expr(node[1][0], table)
        right = self.expr(node[1][2], table)
        return f"{left} {node[1][1][2]} {right}"

    # ----- statements -----
    def block(self, statements, indent):
        if not statements:
            self.lines.append("    " * indent + "pass")
            return
        for s in statements:
            self.statement(s, indent)

    def statement(self, s, indent):
        kids = s[1]
        kind = kids[0][0]
        pad = "    " * indent

        if kind == "LOAD":
            columns = [c for c, _ in get_columns(kids[6])]
            file_name = json.dumps(kids[3][2][1:-1], ensure_ascii=False)
            py = self.declare(kids[1][2])
            self.table_columns[py] = columns
            self.lines.append(f"{pad}{py} = pd.read_csv({file_name}, usecols={json.dumps(columns)})")

        elif kind == "LET":
            value = self.expr(kids[3])                 # first the value, then the new name
            py = self.declare(kids[1][2])
            self.lines.append(f"{pad}{py} = {value}")

        elif kind == "ID":                             # x = expr
            self.lines.append(f"{pad}{self.find(kids[0][2])} = {self.expr(kids[2])}")

        elif kind == "KEEP":
            py = self.find(kids[1][2])
            self.lines.append(f"{pad}{py} = {py}[{self.condition(kids[3], py)}]")

        elif kind == "SORT":
            py = self.find(kids[1][2])
            ascending = kids[4][1][0][0] == "ASC"
            self.lines.append(f'{pad}{py} = {py}.sort_values("{kids[3][2]}", ascending={ascending})')

        elif kind == "SHOW":
            self.lines.append(f"{pad}show({self.expr(kids[1])})")

        elif kind == "PLOT":
            chart = "bar" if kids[1][1][0][0] == "BAR" else "line"
            self.lines.append(f'{pad}plot("{chart}", {self.find(kids[2][2])}, "{kids[3][2]}", "{kids[5][2]}")')

        elif kind == "IF":
            self.lines.append(f"{pad}if {self.condition(kids[1])}:")
            self.scopes.append({})                     # block scope of the then part
            self.block(get_statements(kids[3]), indent + 1)
            self.scopes.pop()
            if len(kids) == 7:
                self.lines.append(f"{pad}else:")
                self.scopes.append({})
                self.block(get_statements(kids[5]), indent + 1)
                self.scopes.pop()


def generate(tree):
    g = Generator()
    g.block(get_statements(tree[1][2]), 0)
    return "\n".join(g.lines)
