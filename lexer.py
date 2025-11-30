import re

# LEXER

TOKEN_SPEC = [
    ("NUMBER",     r"[0-9]+"),                  # integers
    ("IDENTIFIER", r"[a-zA-Z][a-zA-Z0-9]*"),    # variable names
    ("PLUS",       r"\+"),                      # +
    ("MINUS",      "−"),                        # U+2212 minus
    ("MULT",       "×"),                        # U+00D7 multiplication
    ("EQUAL",      r"="),                       # =
    ("QMARK",      r"\?"),                      # ? conditional
    ("LAMBDA",     "λ"),                        # U+03BB Greek lambda
    ("LET",        "∧"),                        # U+2227
    ("LPAREN",     r"\("),                      # (
    ("RPAREN",     r"\)"),                      # )
    ("SKIP",       r"[ \t\n]+"),                # whitespace
]

for name, pattern in TOKEN_SPEC:  # test regexes
    try:
        re.compile(pattern)
        print(f"{name} ok")
    except re.error as e:
        print(f"{name} bad: {e}")

TOKEN_REGEX = "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC)

def lexer(code):
    tokens = []
    for match in re.finditer(TOKEN_REGEX, code):
        kind = match.lastgroup
        value = match.group()
        if kind == "NUMBER":
            tokens.append(("NUMBER", int(value)))
        elif kind == "IDENTIFIER":
            tokens.append(("IDENTIFIER", value))
        elif kind == "SKIP":
            continue
        else:
            tokens.append((kind, value))
    tokens.append(("$", "$"))
    return tokens

print(TOKEN_REGEX)

# PARSE TABLE (for validation)

PARSE_TABLE = {
    "<program>": {
        "NUMBER": ["<expr>"],
        "IDENTIFIER": ["<expr>"],
        "LPAREN": ["<expr>"],
    },
    "<expr>": {
        "NUMBER": ["NUMBER"],
        "IDENTIFIER": ["IDENTIFIER"],
        "LPAREN": ["LPAREN", "<paren-expr>", "RPAREN"],
    },
    "<paren-expr>": {
        "PLUS":    ["PLUS", "<expr>", "<expr>"],
        "MULT":    ["MULT", "<expr>", "<expr>"],
        "EQUAL":   ["EQUAL", "<expr>", "<expr>"],
        "MINUS":   ["MINUS", "<expr>", "<expr>"],
        "QMARK":   ["QMARK", "<expr>", "<expr>", "<expr>"],
        "LAMBDA":  ["LAMBDA", "IDENTIFIER", "<expr>"],
        "LET":     ["LET", "IDENTIFIER", "<expr>", "<expr>"],
        "NUMBER":     ["<expr>", "<expr*>"],
        "IDENTIFIER": ["<expr>", "<expr*>"],
        "LPAREN":     ["<expr>", "<expr*>"],
    },
    "<expr*>": {
        "NUMBER": ["<expr>", "<expr*>"],
        "IDENTIFIER": ["<expr>", "<expr*>"],
        "LPAREN": ["<expr>", "<expr*>"],
        "RPAREN": ["ε"],
    },
}

# TABLE-DRIVEN PARSER (validation only)

def parse(tokens):
    stack = ["<program>"]
    index = 0

    while stack:
        top = stack.pop()
        current_token, current_value = tokens[index]

        if top == current_token:
            index += 1
        elif top in PARSE_TABLE:
            production = PARSE_TABLE[top].get(current_token)
            if not production:
                raise SyntaxError(f"Unexpected token {current_token} at position {index}")
            for symbol in reversed(production):
                if symbol != "ε":
                    stack.append(symbol)
        else:
            raise SyntaxError(f"Unexpected symbol {top} on stack")

    if tokens[index][0] != "$":
        raise SyntaxError("Extra input after parsing")

    return True  # success

# RECURSIVE DESCENT PARSER (tree builder)

class TokenStream:
    def __init__(self, tokens):
        self.tokens = tokens
        self.index = 0

    def peek(self):
        return self.tokens[self.index][0]

    def next(self):
        tok = self.tokens[self.index]
        self.index += 1
        return tok

def parse_program(ts):
    return parse_expr(ts)

def parse_expr(ts):
    lookahead = ts.peek()
    if lookahead == "NUMBER":
        return ts.next()[1]
    elif lookahead == "IDENTIFIER":
        return ts.next()[1]
    elif lookahead == "LPAREN":
        ts.next()  # consume '('
        node = parse_paren_expr(ts)
        if ts.peek() != "RPAREN":
            raise SyntaxError("Missing closing parenthesis")
        ts.next()  # consume ')'
        return node
    else:
        raise SyntaxError(f"Unexpected token {lookahead}")

def parse_paren_expr(ts):
    lookahead = ts.peek()
    if lookahead == "PLUS":
        ts.next()
        left = parse_expr(ts)
        right = parse_expr(ts)
        return ["PLUS", left, right]
    elif lookahead == "MULT":
        ts.next()
        left = parse_expr(ts)
        right = parse_expr(ts)
        return ["MULT", left, right]
    elif lookahead == "EQUAL":
        ts.next()
        left = parse_expr(ts)
        right = parse_expr(ts)
        return ["EQUAL", left, right]
    elif lookahead == "MINUS":
        ts.next()
        left = parse_expr(ts)
        right = parse_expr(ts)
        return ["MINUS", left, right]
    elif lookahead == "QMARK":
        ts.next()
        cond = parse_expr(ts)
        then = parse_expr(ts)
        els = parse_expr(ts)
        return ["COND", cond, then, els]
    elif lookahead == "LAMBDA":
        ts.next()
        ident = ts.next()[1]
        body = parse_expr(ts)
        return ["LAMBDA", ident, body]
    elif lookahead == "LET":
        ts.next()
        ident = ts.next()[1]
        val = parse_expr(ts)
        body = parse_expr(ts)
        return ["LET", ident, val, body]
    else:
        # Application: one expr followed by one or more expr
        func = parse_expr(ts)
        args = []
        while ts.peek() in ("NUMBER", "IDENTIFIER", "LPAREN"):
            args.append(parse_expr(ts))
        return [func] + args

# DRIVER

if __name__ == "__main__":
    code = "(λ x (+ x 1))"
    tokens = lexer(code)
    print("Tokens:", tokens)

    try:
        # First validate with table-driven parser
        parse(tokens)
        # Then build tree with recursive descent
        ts = TokenStream(tokens)
        tree = parse_program(ts)
        print("Parse Tree:", tree)
    except SyntaxError as e:
        print("Error:", e)
