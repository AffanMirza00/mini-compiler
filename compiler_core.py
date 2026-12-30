import re

# ---------- Phase 1: Lexical Analysis (Lab 3) ----------
TOKEN_SPECIFICATION = [
    ("COMMENT", r"//[^\n]*|/\*[\s\S]*?\*/"),
    ("STRING", r'"(?:\\.|[^"\\\n])*"'),
    ("KEYWORD", r"\b(?:int|float|if|else|while|for|return)\b"),
    ("NUMBER", r"\d+\.\d+|\d+"),
    ("IDENTIFIER", r"[A-Za-z_][A-Za-z0-9_]*"),
    ("LOGICAL", r"&&|\|\||!(?!=)"),
    ("OPERATOR", r">=|<=|==|!=|[+\-*/=<>]"),
    ("SYMBOL", r"[(){};,]"),
    ("SKIP", r"[ \t\r\n]+"),
    ("MISMATCH", r"."),
]
master_pattern = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPECIFICATION))


def Affan_tokenizer(code):
    """Returns (tokens, error). Each token is (type, value, position)."""
    tokens = []
    for match in master_pattern.finditer(code):
        kind = match.lastgroup
        value = match.group()
        if kind in ("SKIP", "COMMENT"):
            continue
        if kind == "MISMATCH":
            return tokens, f"Lexical error: unexpected character '{value}' at position {match.start()}"
        tokens.append((kind, value, match.start()))
    return tokens, None


# ---------- Phase 2: Symbol Table (Lab 4) ----------
def build_symbol_table(tokens):
    table = {}
    for i in range(len(tokens) - 1):
        data_type = tokens[i][1]
        kind, name, _ = tokens[i + 1]
        if data_type in ("int", "float") and kind == "IDENTIFIER":
            if name not in table:   # re-declared names appear only once
                table[name] = {"id": len(table) + 1, "name": name, "type": data_type}
    return list(table.values())


# ---------- Phase 3: Recursive-Descent Parser (Lab 5) ----------
# Program -> Stmt Stmt*
# Stmt    -> [int | float] id [= B] ;   (without a type, "= B" is required)
# B  -> E [(== | != | < | > | <= | >=) E]
# E  -> T ((+ | -) T)*
# T  -> F ((* | /) F)*
# F  -> - F | ( E ) | id | number
class Affan_Parser:
    def __init__(self, tokens, length):
        self.tokens = tokens
        self.length = length
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def match(self, *expected):
        token = self.peek()
        if token and token[1] in expected:
            self.pos += 1
            return True
        return False

    def error(self, expected):
        token = self.peek()
        where = token[2] if token else self.length
        found = f"'{token[1]}'" if token else "end of input"
        raise SyntaxError(f"Syntax error at position {where}: expected {expected}, found {found}")

    def expect(self, symbol):
        if not self.match(symbol):
            self.error(f"'{symbol}'")

    def identifier(self):
        token = self.peek()
        if not token or token[0] != "IDENTIFIER":
            self.error("an identifier")
        self.pos += 1

    def statement(self):
        declared = self.match("int", "float")
        self.identifier()
        if self.match("="):
            self.B()
        elif not declared:
            self.error("'='")
        self.expect(";")

    def B(self):
        self.E()
        if self.match("==", "!=", "<", ">", "<=", ">="):
            self.E()

    def E(self):
        self.T()
        while self.match("+", "-"):
            self.T()

    def T(self):
        self.F()
        while self.match("*", "/"):
            self.F()

    def F(self):
        if self.match("-"):
            self.F()
        elif self.match("("):
            self.E()
            self.expect(")")
        elif self.peek() and self.peek()[0] in ("IDENTIFIER", "NUMBER"):
            self.pos += 1
        else:
            self.error("an identifier, number or '('")

    def parse(self):
        """Returns (success, message)."""
        try:
            self.statement()
            while self.peek():
                self.statement()
        except SyntaxError as e:
            return False, str(e)
        except RecursionError:
            return False, "Syntax error: expression is nested too deeply"
        return True, "Syntax is correct: the input was accepted"
