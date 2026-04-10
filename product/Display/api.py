# FastAPI routes for the SAT solver visualiser
from fastapi import APIRouter, HTTPException
from pydantic import AliasChoices, BaseModel, Field, field_validator
from .boolean_formula import BooleanFormulaError, parse_boolean_formula
from .dimacs import DimacsValidationError, parse_dimacs_text
from .generator import GenerationOptions, generate_random_formula
from .solver_adapters import SolverExecutionError, get_solver_catalog, run_solver_batch


router = APIRouter()


"""Payload for validating pasted DIMACS text before a run"""
class ValidateFormulaRequest(BaseModel):
    dimacs_text: str = Field(..., min_length=1)


"""Payload for random formula generation controls in the UI"""
class GenerateFormulaRequest(BaseModel):
    # Accept legacy `variable_count` from older frontend bundles for compatibility.
    lit_count: int = Field(..., ge=1, le=64, validation_alias=AliasChoices("lit_count", "variable_count"))  # Number of distinct lit in the formula
    clause_count: int = Field(..., ge=1, le=256)  # Number of clauses in the generated formula
    clause_length_min: int = Field(..., ge=1, le=64)  # Min clause length threshold
    clause_length_max: int = Field(..., ge=1, le=64)  # Max clause length threshold
    random_seed: int | None = None  # Seed for the random number generator
    satisfiable_bias: bool = False  # Bias for generator towards producing a formula with at least one known satisfying assignment

    # Keep the requested clause-length range internally consistent
    @field_validator("clause_length_max")
    @classmethod
    def validate_clause_lens(cls, val, info):
        clause_len = info.data.get("clause_length_min")
        if clause_len is not None and val < clause_len:
            raise ValueError("Maximum clause length must be at least the minimum clause length.")
        return val


"""Payload for executing one or more solvers on the same parsed formula."""
class RunSolverRequest(BaseModel):
    dimacs_text: str = Field(..., min_length=1)
    solver_ids: list[str] = Field(..., min_length=1, max_length=6)


"""Payload for parsing boolean-formula editor input into CNF"""
class ParseBooleanFormulaRequest(BaseModel):
    formula_text: str = Field(..., min_length=1)


"""Small liveness probe so the frontend can check whether the backend is up"""
@router.get("/health")
def health_check():
    return {"status": "ok"}


"""Return solver metadata used to build the solver-selection cards"""
@router.get("/solvers")
def list_solvers():
    return {"solvers": get_solver_catalog()}


"""Parse DIMACS input and return the normalized formula shape the UI expects"""
@router.post("/formulas/validate")
def validate_formula(payload: ValidateFormulaRequest):
    try:
        res = parse_dimacs_text(payload.dimacs_text)
    except DimacsValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"formula": res.as_dict()}


"""Generate a random CNF formula and return it in the same shape as manual input"""
@router.post("/formulas/generate")
def generate_formula(payload: GenerateFormulaRequest):
    try:
        res = generate_random_formula(
            GenerationOptions(
                lit_count=payload.lit_count,
                clause_count=payload.clause_count,
                clause_length_min=payload.clause_length_min,
                clause_length_max=payload.clause_length_max,
                random_seed=payload.random_seed,
                satisfiable_bias=payload.satisfiable_bias,
            )
        )
        formula_res = parse_dimacs_text(res["dimacs_text"])
    except (ValueError, DimacsValidationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "formula": formula_res.as_dict(),
        "generation": res,
    }


"""Convert an infix boolean expression into CNF and DIMACS text"""
@router.post("/formulas/from-boolean")
def parse_boolean_formula_route(payload: ParseBooleanFormulaRequest):
    try:
        return parse_boolean_formula(payload.formula_text)
    except (BooleanFormulaError, DimacsValidationError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


"""Parse the requested formula once and run each selected solver on it"""
@router.post("/solvers/run")
def run_solvers(payload: RunSolverRequest):
    try:
        formula_res = parse_dimacs_text(payload.dimacs_text)  # Normalise user input before solving
        res = run_solver_batch(payload.solver_ids, formula_res.clauses)  # Preserve user-selected order
    except DimacsValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SolverExecutionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "formula": formula_res.as_dict(),
        "runs": res,
    }
