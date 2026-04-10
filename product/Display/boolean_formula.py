"""Boolean formula parsing and CNF conversion helpers."""
from .dimacs import ParsedFormula, build_dimacs_text, parse_dimacs_text


"""Raised when the boolean formula editor input is invalid."""
class BooleanFormulaError(ValueError):
    pass


"""Tiny AST node used while parsing and normalizing boolean formulas."""
class Node:
    def __init__(self, kind, val=None, left=None, right=None):
        self.kind = kind
        self.val = val
        self.left = left
        self.right = right


"""Split the editor text into vars, operators, and parentheses."""
def tokenize_boolean_formula(text):
    toks = []
    index = 0
    while index < len(text):
        char = text[index]
        if char.isspace():
            index += 1
            continue
        if char in "()&|!~¬∧∨":
            toks.append(char)
            index += 1
            continue
        if char.isalpha() or char == "_":
            start = index
            index += 1
            while index < len(text) and (text[index].isalnum() or text[index] == "_"):
                index += 1
            tok = text[start:index]  # Vars can be multi-character, so keep consuming letters/digits/_.
            upper_tok = tok.upper()  # Treat word operators case-insensitively.
            if upper_tok in {"AND", "OR", "NOT"}:
                toks.append(upper_tok)
            else:
                toks.append(tok)
            continue
        raise BooleanFormulaError(f"Unexpected character '{char}' in boolean formula.")
    return toks


"""Small recursive-descent parser for the boolean formula editor."""
class BooleanFormulaParser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.index = 0

    """Parse the whole token stream and reject any trailing junk."""
    def parse(self):
        if not self.tokens:
            raise BooleanFormulaError("Boolean formula input is empty.")
        expr = self.parse_or()
        if self.peek() is not None:
            raise BooleanFormulaError(f"Unexpected token '{self.peek()}' at the end of the formula.")
        return expr

    def peek(self):
        if self.index >= len(self.tokens):
            return None
        return self.tokens[self.index]

    """Consume the next token, optionally checking that it is the one we expected."""
    def consume(self, expected=None):
        token = self.peek()
        if token is None:
            raise BooleanFormulaError("Unexpected end of formula.")
        if expected is not None and token != expected:
            raise BooleanFormulaError(f"Expected '{expected}' but found '{token}'.")
        self.index += 1
        return token

    """Lowest-precedence layer: OR chains together fully parsed AND groups."""
    def parse_or(self):
        node = self.parse_and()
        while self.peek() in {"|", "∨", "OR"}:
            self.consume()
            node = Node("or", left=node, right=self.parse_and())
        return node

    """Middle-precedence layer: AND binds tighter than OR."""
    def parse_and(self):
        node = self.parse_not()
        while self.peek() in {"&", "∧", "AND"}:
            self.consume()
            node = Node("and", left=node, right=self.parse_not())
        return node

    """Highest-precedence unary layer for NOT."""
    def parse_not(self):
        if self.peek() in {"!", "~", "¬", "NOT"}:
            self.consume()
            return Node("not", left=self.parse_not())
        return self.parse_primary()

    """Parse either a parenthesized sub-expression or a plain var token."""
    def parse_primary(self):
        token = self.peek()
        if token is None:
            raise BooleanFormulaError("Formula ended unexpectedly while parsing a term.")
        if token == "(":
            self.consume("(")
            node = self.parse_or()
            self.consume(")")
            return node
        if token in {")", "&", "∧", "AND", "|", "∨", "OR"}:
            raise BooleanFormulaError(f"Expected a var or sub-expression but found '{token}'.")
        self.consume()
        return Node("var", val=token)


"""Push negations down until only vars are negated (NNF = negation normal form)."""
def _to_nnf(node, negated=False):
    if node.kind == "var":
        if negated:
            return Node("not", left=Node("var", val=node.val))
        return Node("var", val=node.val)
    if node.kind == "not":
        if node.left is None:
            raise BooleanFormulaError("Malformed negation.")
        return _to_nnf(node.left, not negated)
    if node.kind == "and":
        if node.left is None or node.right is None:
            raise BooleanFormulaError("Malformed conjunction.")
        kind = "or" if negated else "and"
        return Node(kind, left=_to_nnf(node.left, negated), right=_to_nnf(node.right, negated))
    if node.kind == "or":
        if node.left is None or node.right is None:
            raise BooleanFormulaError("Malformed disjunction.")
        kind = "and" if negated else "or"
        return Node(kind, left=_to_nnf(node.left, negated), right=_to_nnf(node.right, negated))
    raise BooleanFormulaError("Unsupported boolean formula node.")


"""Merge two symbolic clauses, unless they create a tautology like x ∨ ¬x."""
def _merge_clause(left, right):
    merged = {}
    for var, positive in [*left, *right]:
        if var in merged and merged[var] != positive:
            return None
        merged[var] = positive
    return [(var, positive) for var, positive in merged.items()]


"""Convert an NNF tree into symbolic CNF by recursively distributing OR over AND."""
def _to_cnf_symbols(node):
    if node.kind == "var":
        return [[(str(node.val), True)]]
    if node.kind == "not":
        if node.left is None or node.left.kind != "var":
            raise BooleanFormulaError("Negation can only apply directly to a var after normalization.")
        return [[(str(node.left.val), False)]]
    if node.kind == "and":
        if node.left is None or node.right is None:
            raise BooleanFormulaError("Malformed conjunction.")
        return _to_cnf_symbols(node.left) + _to_cnf_symbols(node.right)
    if node.kind == "or":
        if node.left is None or node.right is None:
            raise BooleanFormulaError("Malformed disjunction.")
        left_clauses = _to_cnf_symbols(node.left)
        right_clauses = _to_cnf_symbols(node.right)
        distributed = []
        for left_clause in left_clauses:
            for right_clause in right_clauses:
                merged_clause = _merge_clause(left_clause, right_clause)  # Distribution forms the Cartesian product.
                if merged_clause is not None:
                    distributed.append(merged_clause)
        if not distributed:
            raise BooleanFormulaError("The formula simplifies to a tautology and cannot be shown as a finite CNF trace.")
        return distributed
    raise BooleanFormulaError("Unsupported boolean formula node.")

"""Parse the editor text and convert it to DIMACS, validating along the way."""
def _format_symbolic_clause(clause):
    return "(" + " ∨ ".join(f"{'' if positive else '¬'}{var}" for var, positive in clause) + ")"


"""Format the symbolic CNF clauses into a human-readable expression for display."""
def _format_symbolic_formula(clauses):
    return " ∧ ".join(_format_symbolic_clause(clause) for clause in clauses)


"""Preserve first-seen var order so DIMACS numbering stays stable and readable."""
def _collect_var_order(clauses):
    seen = set()
    ordered = []
    for clause in clauses:
        for var, _positive in clause:
            if var in seen:
                continue
            seen.add(var)
            ordered.append(var)
    return ordered


"""Full editor pipeline: tokenize -> parse -> normalize -> convert -> validate as DIMACS."""
def parse_boolean_formula(text):
    toks = tokenize_boolean_formula(text)
    parser = BooleanFormulaParser(toks)
    tree = parser.parse()
    nnf = _to_nnf(tree)
    symbolic_clauses = _to_cnf_symbols(nnf)
    var_order = _collect_var_order(symbolic_clauses)
    var_map = {var: idx for idx, var in enumerate(var_order, start=1)}

    numeric_clauses = []
    for clause in symbolic_clauses:
        numeric_clause = []
        for var, positive in clause:
            lit = var_map[var]  # Map human-friendly var names to DIMACS var numbers.
            numeric_clause.append(lit if positive else -lit)
        numeric_clauses.append(numeric_clause)

    dimacs_text = build_dimacs_text(numeric_clauses, lit_count=len(var_order))
    res = parse_dimacs_text(dimacs_text)
    return {
        "formula": res.as_dict(),
        "boolean_formula": text.strip(),
        "cnf_expression": _format_symbolic_formula(symbolic_clauses),
        "variable_order": var_order,
        "variable_map": var_map,
    }
