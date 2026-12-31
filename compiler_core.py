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


# ---------- Phase 4: FIRST and FOLLOW, computed by hand (Lab 6) ----------
OPS = ["+", "-", "*", "/"]


def first_follow():
    return [("decl", "int, float", "$"),
            ("expr", "id, num, (", ";, )"),
            ("rest", "+, -, *, /, ε", ";, )"),
            ("term", "id, num, (", "+, -, *, /, ;, )")]


# ---------- Phase 5: LL(1) (Lab 7) ----------
def ll1_table():
    table = {("decl", t): [t, "id", "=", "expr", ";"] for t in ("int", "float")}
    for t in ("id", "num", "("):
        table[("expr", t)] = ["term", "rest"]
    table[("term", "id")] = ["id"]
    table[("term", "num")] = ["num"]
    table[("term", "(")] = ["(", "expr", ")"]
    for op in OPS:
        table[("rest", op)] = [op, "term", "rest"]
    for t in (";", ")"):
        table[("rest", t)] = []
    return table


def terminal(token):
    return {"IDENTIFIER": "id", "NUMBER": "num"}.get(token[0], token[1])


def ll1_trace(statement):
    table = ll1_table()
    heads = {head for head, _ in table}
    words = [terminal(t) for t in statement] + ["$"]
    stack, i, rows = ["$", "decl"], 0, []
    while True:
        top, current = stack[-1], words[i]
        row = [len(rows) + 1, " ".join(stack), " ".join(words[i:])]
        if top == current == "$":
            rows.append(row + ["ACCEPT"])
            return rows, True
        if top not in heads and top == current:
            stack.pop()
            i += 1
            rows.append(row + [f"MATCH {current}"])
        elif (top, current) in table:
            body = table[(top, current)]
            stack.pop()
            stack.extend(reversed(body))
            rows.append(row + [f"{top} -> {' '.join(body) or 'ε'}"])
        else:
            rows.append(row + ["ERROR"])
            return rows, False


# ---------- Phase 6: Shift-Reduce (Lab 8) ----------
# E -> E + T | E - T | E * T | E / T | T      T -> ( E ) | id | num
PRODUCTIONS = {("E", op, "T"): "E" for op in OPS}
PRODUCTIONS.update({("(", "E", ")"): "T", ("T",): "E", ("id",): "T", ("num",): "T"})


def shift_reduce_trace(expression):
    words = [terminal(t) for t in expression] + ["$"]
    stack, rows = [], []

    def record(action):
        rows.append([" ".join(["$"] + stack), " ".join(words), action])

    while True:
        # longest right-hand side first
        for rhs, lhs in sorted(PRODUCTIONS.items(), key=lambda p: -len(p[0])):
            if tuple(stack[-len(rhs):]) == rhs:
                record(f"REDUCE {lhs} -> {' '.join(rhs)}")
                del stack[-len(rhs):]
                stack.append(lhs)
                break
        else:
            if words == ["$"]:
                record("ACCEPT" if stack == ["E"] else "ERROR")
                return rows
            record(f"SHIFT {words[0]}")
            stack.append(words.pop(0))


# ---------- Phase 7: Three-Address Code (Lab 10) ----------
PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2}


def infix_to_postfix(words):
    output, stack = [], []
    for word in words:
        if word == "(":
            stack.append(word)
        elif word == ")":
            while stack[-1] != "(":
                output.append(stack.pop())
            stack.pop()
        elif word in PRECEDENCE:
            while stack and stack[-1] != "(" and PRECEDENCE[stack[-1]] >= PRECEDENCE[word]:
                output.append(stack.pop())
            stack.append(word)
        else:
            output.append(word)
    return output + stack[::-1]


def generate_tac(postfix, result_name, temp_count=1):
    stack, tac = [], []
    for word in postfix:
        if word not in PRECEDENCE:
            stack.append(word)
        else:
            right, left = stack.pop(), stack.pop()
            temp = f"t{temp_count}"
            temp_count += 1
            tac.append(f"{temp} = {left} {word} {right}")
            stack.append(temp)
    tac.append(f"{result_name} = {stack.pop()}")
    return tac, temp_count


# ---------- Bonus: constant folding ----------
def optimize(tac):
    known, result = {}, []
    for line in tac:
        lhs, rhs = line.split(" = ")
        parts = [known.get(p, p) for p in rhs.split()]
        known.pop(lhs, None)
        if len(parts) == 3:
            try:
                a, op, b = float(parts[0]), parts[1], float(parts[2])
                value = a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else a / b
                parts = [f"{value:g}"]
                known[lhs] = parts[0]
            except (ValueError, ZeroDivisionError):
                pass
        result.append(f"{lhs} = {' '.join(parts)}")
    return result


# ---------- Phase 8: Target Code (Lab 12) ----------
OPERATORS = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV"}


def used_later(name, remaining):
    return any(name in line.split("=", 1)[1].split() for line in remaining)


def generate_target(tac):
    code, registers = [], {"R1": None, "R2": None}

    def get_register(value, remaining, keep=None):
        for reg, held in registers.items():
            if held == value:
                return reg
        free = [r for r in registers if r != keep]
        free.sort(key=lambda r: (registers[r] is not None, used_later(registers[r], remaining)))
        code.append(f"LOAD {free[0]}, {value}")
        registers[free[0]] = value
        return free[0]

    for i, line in enumerate(tac):
        lhs, rhs = line.split(" = ")
        parts, remaining = rhs.split(), tac[i:]
        reg = get_register(parts[0], remaining)
        if len(parts) == 3:
            right = get_register(parts[2], remaining, keep=reg)
            code.append(f"{OPERATORS[parts[1]]} {reg}, {right}")
        for r in registers:
            if registers[r] == lhs:
                registers[r] = None
        registers[reg] = lhs
        code.append(f"STORE {lhs}, {reg}")
    return code


def run_backend(tokens):
    """Runs phases 5-8, one statement at a time."""
    ll1, shift, tac, temp, current = [], [], [], 1, []
    for token in tokens:
        current.append(token)
        if token[1] != ";":
            continue
        rows, accepted = ll1_trace(current)
        ll1.append(rows)
        if accepted:
            expression = current[3:-1]
            shift.append(shift_reduce_trace(expression))
            lines, temp = generate_tac(infix_to_postfix([t[1] for t in expression]), current[1][1], temp)
            tac += lines
        current = []
    complete = all(rows[-1][3] == "ACCEPT" for rows in ll1)
    return ll1, shift, tac if complete else []