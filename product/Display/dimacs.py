"""DIMACS CNF parsing and formatting helpers."""


"""Raised when DIMACS CNF input is invalid."""
class DimacsValidationError(ValueError):
    pass


"""Normalized DIMACS payload shared by validation, generation, and solver runs."""
class ParsedFormula:
    def __init__(self, clauses, lit_count, clause_count, source_text, warnings):
        self.clauses = clauses                  # Clauses parsed from DIMACS input.
        self.lit_count = lit_count              # Number of distinct lit in the formula.
        self.clause_count = clause_count        # Number of clauses in the generated formula.
        self.source_text = source_text          # Normalized DIMACS text.
        self.warnings = warnings                # Non-fatal parse warnings.

    """Return plain Python types so FastAPI can JSON-serialize the payload cleanly."""
    def as_dict(self):
        return {
            "clauses": [list(clause) for clause in self.clauses],
            "lit_count": self.lit_count,
            "clause_count": self.clause_count,
            "source_text": self.source_text,
            "warnings": list(self.warnings),
        }


"""Parse raw DIMACS text, validate it, and return a normalized formula object."""
def parse_dimacs_text(text):
    if not text or not text.strip():
        raise DimacsValidationError("DIMACS input is empty.")

    clauses = []
    warnings = []
    declared_vars = None
    declared_clauses = None
    curr_clause = []

    for line_no, raw_ln in enumerate(text.splitlines(), start=1):
        line = raw_ln.strip()
        if not line:
            continue
        if line.startswith("c"):
            continue  # DIMACS comment line.
        if line.startswith("p"):
            parts = line.split()
            if len(parts) != 4 or parts[1].lower() != "cnf":
                raise DimacsValidationError(
                    f"Invalid problem line on line {line_no}. Expected 'p cnf <vars> <clauses>'."
                )
            try:
                declared_vars = int(parts[2])
                declared_clauses = int(parts[3])
            except ValueError as exc:
                raise DimacsValidationError(
                    f"Problem line on line {line_no} contains non-integer counts."
                ) from exc
            if declared_vars < 0 or declared_clauses < 0:
                raise DimacsValidationError("Problem line counts cannot be negative.")
            continue

        toks = line.split()
        for tok in toks:
            try:
                lit = int(tok)
            except ValueError as exc:
                raise DimacsValidationError(
                    f"Invalid lit '{tok}' on line {line_no}. DIMACS lits must be integers."
                ) from exc

            if lit == 0:
                clauses.append(curr_clause)  # 0 terminates the current clause in DIMACS.
                curr_clause = []
                continue

            curr_clause.append(lit)

    if curr_clause:
        raise DimacsValidationError(
            "DIMACS input ended before a clause terminator '0'. Every clause must end with 0."
        )

    if not clauses:
        raise DimacsValidationError("No clauses were found in the DIMACS input.")

    discovered_lit_count = max((abs(lit) for clause in clauses for lit in clause), default=0)

    if declared_vars is not None and discovered_lit_count > declared_vars:
        raise DimacsValidationError(
            f"Problem line declares {declared_vars} vars but the formula uses var {discovered_lit_count}."
        )

    if declared_clauses is not None and len(clauses) != declared_clauses:
        raise DimacsValidationError(
            f"Problem line declares {declared_clauses} clauses but {len(clauses)} clauses were parsed."
        )

    if declared_vars is not None and declared_vars > discovered_lit_count:
        warnings.append(
            "The problem line declares more vars than are used by the clauses."
        )

    lit_count = declared_vars if declared_vars is not None else discovered_lit_count
    normalised_text = build_dimacs_text(clauses, lit_count)  # Rebuild text so spacing/header formatting is stable.
    res = ParsedFormula(
        clauses=clauses,
        lit_count=lit_count,
        clause_count=len(clauses),
        source_text=normalised_text,
        warnings=warnings,
    )
    return res


"""Turn an in-memory clause list back into canonical DIMACS text."""
def build_dimacs_text(clauses, lit_count=None, comments=None):
    max_var = max((abs(lit) for clause in clauses for lit in clause), default=0)
    declared_vars = max_var if lit_count is None else max(lit_count, max_var)

    lines = []
    for comment in comments or []:
        lines.append(f"c {comment}")  # Preserve comments.
    lines.append(f"p cnf {declared_vars} {len(clauses)}")  # Standard DIMACS problem line.

    for clause in clauses:
        if clause:
            lines.append(" ".join(str(lit) for lit in clause) + " 0")
        else:
            lines.append("0")

    return "\n".join(lines)
