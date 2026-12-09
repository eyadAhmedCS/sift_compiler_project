import re

#######################################
# CONSTANTS
#######################################

KEYWORDS = {
    "analysis", "end", "load", "from", "with", "let", "keep", "where",
    "sort", "by", "asc", "desc", "show", "plot", "bar", "line", "if",
    "then", "otherwise", "done", "number", "text"
}

TT_KEYWORD    = 'KEYWORD'
TT_IDENTIFIER = 'IDENTIFIER'
TT_NUMBER     = 'NUMBER'
TT_TEXT       = 'TEXT'
TT_OPERATOR   = 'OPERATOR'
TT_DELIMITER  = 'DELIMITER'

# one RE per token class (order matters: the first one that matches wins)
TOKEN_SPECS = [
    ("COMMENT",          r"#[^\n]*"),
    ("TEXT",             r'"[^"\n]*"'),
    ("UNCLOSED_TEXT",    r'"[^"\n]*'),
    ("MALFORMED_NUMBER", r"[0-9]+(?:\.[0-9]+){2,}|[0-9]+(?:\.[0-9]+)?[a-zA-Z_][a-zA-Z0-9_]*"),
    ("NUMBER",           r"[0-9]+(?:\.[0-9]+)?"),
    ("IDENTIFIER",       r"[a-zA-Z][a-zA-Z0-9_]*"),
    ("OPERATOR",         r"==|!=|<=|>=|=|\+|-|\*|/|<|>"),
    ("DELIMITER",        r"[(),.]"),
    ("WHITESPACE",       r"[ \t\r\n]+"),
    ("UNKNOWN",          r"."),
]

MASTER = re.compile("|".join(f"(?P<{n}>{p})" for n, p in TOKEN_SPECS))


#######################################
# ERRORS
#######################################

class Error:
    def __init__(self, pos_start, pos_end, error_name, details):
        self.pos_start = pos_start
        self.pos_end = pos_end
        self.error_name = error_name
        self.details = details

    def as_string(self):
        result  = f'{self.error_name}: {self.details}\n'
        result += f'File {self.pos_start.fn}, line {self.pos_start.ln + 1}'
        return result

class IllegalCharError(Error):          # unknown symbol, e.g. $
    def __init__(self, pos_start, pos_end, details):
        super().__init__(pos_start, pos_end, 'Unknown Symbol', details)

class UnclosedTextError(Error):         # "abc   (no closing quote)
    def __init__(self, pos_start, pos_end, details):
        super().__init__(pos_start, pos_end, 'Unclosed Text', details)

class MalformedNumberError(Error):      # 3.4.5  /  12abc  /  too many digits
    def __init__(self, pos_start, pos_end, details):
        super().__init__(pos_start, pos_end, 'Malformed Number', details)

class IdentifierTooLongError(Error):    # name longer than 16 characters
    def __init__(self, pos_start, pos_end, details):
        super().__init__(pos_start, pos_end, 'Identifier Too Long', details)


#######################################
# POSITION
#######################################

class Position:
    def __init__(self, idx, ln, col, fn, ftxt):
        self.idx = idx
        self.ln = ln
        self.col = col
        self.fn = fn
        self.ftxt = ftxt

    def advance(self, current_char=None):
        self.idx += 1
        self.col += 1

        if current_char == '\n':
            self.ln += 1
            self.col = 0

        return self

    def copy(self):
        return Position(self.idx, self.ln, self.col, self.fn, self.ftxt)


#######################################
# TOKENS
#######################################

class Token:
    def __init__(self, type_, value, pos_start):
        self.type = type_
        self.value = value
        self.line = pos_start.ln + 1

    def __repr__(self):
        return f'<{self.type}, {self.line}, {self.value}>'


#######################################
# LEXER
#######################################

class Lexer:
    def __init__(self, fn, text):
        self.fn = fn
        self.text = text
        self.pos = Position(-1, 0, -1, fn, text)
        self.current_char = None
        self.symbols = {}          # identifier -> line where it first appears
        self.advance()

    def advance(self):
        self.pos.advance(self.current_char)
        self.current_char = self.text[self.pos.idx] if self.pos.idx < len(self.text) else None

    def make_tokens(self):
        tokens = []
        errors = []

        while self.current_char != None:
            pos_start = self.pos.copy()
            m = MASTER.match(self.text, self.pos.idx)
            kind, lexeme = m.lastgroup, m.group()

            for _ in lexeme:                       # move past the lexeme
                self.advance()
            pos_end = self.pos.copy()

            if kind in ('WHITESPACE', 'COMMENT'):
                continue
            elif kind == 'IDENTIFIER':
                tok, err = self.make_identifier(lexeme, pos_start, pos_end)
            elif kind == 'NUMBER':
                tok, err = self.make_number(lexeme, pos_start, pos_end)
            elif kind == 'MALFORMED_NUMBER':
                tok, err = None, MalformedNumberError(pos_start, pos_end, f"'{lexeme}'")
            elif kind == 'UNCLOSED_TEXT':
                tok, err = None, UnclosedTextError(pos_start, pos_end, lexeme)
            elif kind == 'UNKNOWN':
                tok, err = None, IllegalCharError(pos_start, pos_end, f"'{lexeme}'")
            else:                                  # TEXT, OPERATOR, DELIMITER
                tok, err = Token(kind, lexeme, pos_start), None

            if tok: tokens.append(tok)
            if err: errors.append(err)

        return tokens, errors

    def make_identifier(self, lexeme, pos_start, pos_end):
        name = lexeme.lower()

        if len(name) > 16:
            return None, IdentifierTooLongError(pos_start, pos_end, f"'{name}' is longer than 16 characters")
        if name in KEYWORDS:
            return Token(TT_KEYWORD, name, pos_start), None

        self.symbols.setdefault(name, pos_start.ln + 1)
        return Token(TT_IDENTIFIER, name, pos_start), None

    def make_number(self, lexeme, pos_start, pos_end):
        whole, _, frac = lexeme.partition('.')

        if len(whole) > 10 or len(frac) > 10:
            return None, MalformedNumberError(pos_start, pos_end, f"'{lexeme}' has more than 10 digits")
        return Token(TT_NUMBER, lexeme, pos_start), None


#######################################
# RUN
#######################################

def run(fn, text):
    lexer = Lexer(fn, text)
    tokens, errors = lexer.make_tokens()
    return tokens, lexer.symbols, errors


if __name__ == '__main__':
    code = 'analysis Grades\n  load students from "students.csv" with (name text)\n  let x = 3.4.5 $\n  show "abc\n  let 12abc = averyveryverylongname1\nend'
    tokens, symbols, errors = run('<test>', code)
    print(len(tokens), 'tokens')
    print(tokens)
    print(symbols)
    for e in errors:
        print(e.as_string())