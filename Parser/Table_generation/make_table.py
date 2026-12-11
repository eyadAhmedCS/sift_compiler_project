from pprint import pformat

NONTERMINALS = {"S'", "program", "stmts", "stmt", "cols", "col", "type",
                "order", "kind", "cond", "expr", "term", "factor"}

def load_table(path):
    action, goto = {}, {}
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    header = [h.strip() for h in lines[2].split("\t")]
    for line in lines[3:]:
        cells = line.split("\t")
        if not cells[0].strip().isdigit():
            continue
        state = int(cells[0])
        for name, cell in zip(header, cells[1:]):
            cell = cell.strip()
            if not cell:
                continue
            if name in NONTERMINALS:
                goto[(state, name)] = int(cell)
            else:
                action[(state, name)] = cell
    return action, goto


action, goto = load_table("slr_parse_table.txt")

with open("lr_table.py", "w", encoding="utf-8") as f:
    f.write("ACTION = " + pformat(action) + "\n\n")
    f.write("GOTO = " + pformat(goto) + "\n")


print("ACTION entries:", len(action))
print("GOTO entries:", len(goto))