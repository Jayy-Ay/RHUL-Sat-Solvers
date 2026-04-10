"""
Shared utility helpers used by SAT solver implementations.
This module keeps common DIMACS parsing and tracing helpers in one place so
solver files can stay focused on search logic.
"""


"""Parse a DIMACS CNF file into a plain clause list."""
def scan_dimacs_file(file_path):
    parsed_formula = []
    with open(file_path, "r", encoding="utf-8") as file:
        current_clause = []
        for line in file:
            stripped = line.strip()
            if not stripped or stripped.startswith("c") or stripped.startswith("p"):
                continue  # Skip blank lines, comments, and the DIMACS problem line.
            if stripped.startswith("%"):
                break  # '%' marks end of formula section in DIMACS format, stop parsing

            for literal_text in stripped.split():
                lit = int(literal_text)
                if lit == 0:
                    parsed_formula.append(current_clause)  # 0 marks end of the current clause
                    current_clause = []
                    continue
                current_clause.append(lit)

    return parsed_formula


"""Return a defensive copy so solvers can learn/edit clauses safely."""
def clone_formula(clauses):
    return [list(clause) for clause in clauses]  # Copy each clause so callers can mutate without aliasing.


"""Only build the website trace collector when tracing is enabled."""
def create_trace_collector(enabled, solver_id, solver_name, snapshot_builder, collector_type):
    # When tracing is off, return None so solver code can still call emit_trace safely.
    return collector_type(solver_id, solver_name, snapshot_builder) if enabled else None


"""Send a trace event if a collector is active."""
def emit_trace(collector, event_type, message, **payload):
    if collector is not None:
        collector.emit(event_type, message, **payload)  # No-op when tracing is disabled.
