import re

# Identifiy all regular expresion for all tokens

IDENTIFIERS_RE = r"^[a-zA-Z][a-zA-Z0-9_]{0,15}$"
KEYWORDS_RE = r"^(analysis|end|load|from|with|let|keep|where|sort|by|asc|desc|show|plot|bar|line|if|then|otherwise|done|number|text)$"
NUMBERS_RE = r"^\d{1,10}(|\.\d{1,10})$"
TEXT_RE = r'^"[^"\n]*"$'
OPERATORS_RE = r"^(=|\+|-|\*|/|==|!=|<|>|<=|>=)$"
DELIMITERS_RE = r"^(\(|\)|,|\.)$"
COMMENTS_RE = r"^#.*$"
