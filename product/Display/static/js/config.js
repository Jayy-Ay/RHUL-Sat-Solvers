const DEFAULT_GENERATOR = {
  lit_count: 5,
  clause_count: 7,
  clause_length_min: 2,
  clause_length_max: 3,
  random_seed: 7,
  satisfiable_bias: true,
};

const BOOLEAN_FORMULA_EXAMPLE = "(A ∨ B) ∧ (¬A ∨ C) ∧ (¬B ∨ C)";

const FORMULA_INPUT_MODES = [
  { id: "generator", label: "Random Formula Generator" },
  { id: "upload", label: "Upload File" },
  { id: "dimacs", label: "DIMACS Editor" },
  { id: "boolean", label: "Boolean Formula Editor" },
];

const PLAYBACK_SPEEDS = [
  { label: "0.5x", value: "1800" },
  { label: "1x", value: "1000" },
  { label: "2x", value: "450" },
  { label: "4x", value: "180" },
];

const STAGES = [
  {
    id: "formula",
    title: "Formula Setup",
    helper: "Build, upload, or preview the CNF formula students will explore.",
  },
  {
    id: "solvers",
    title: "Solver Selection",
    helper: "Choose one solver for close reading or several for comparison.",
  },
  {
    id: "summary",
    title: "Run and Summary",
    helper: "Runs start automatically when this step opens and the formula is ready.",
  },
  {
    id: "trace",
    title: "Trace Explorer",
    helper: "Step through decisions, propagations, conflicts, and learned clauses.",
  },
];

const SOLVER_UI_META = {
  dpll_classical: {
    name: "DPLL Classical",
    era: "1961",
    historical_note: "The original backtracking SAT procedure used for teaching the search basics.",
    detail:
      "DPLL Classical shows the foundational SAT workflow: branch on a variable, propagate unit clauses, simplify, and chronologically backtrack when a branch fails.",
    teaching_points: [
      "Best for seeing the original DPLL loop in its clearest form.",
      "Backtracking is chronological, so the trace follows the search tree directly.",
      "No learned clauses are added, which makes cause-and-effect easy to follow.",
    ],
  },
  dpll_modern: {
    name: "DPLL Modern",
    era: "Teaching variant",
    historical_note: "Highlights the pure literal rule more explicitly before and during search.",
    detail:
      "DPLL Modern keeps the same core search style as DPLL Classical, but makes preprocessing behaviour more visible so students can compare how simplifications affect the remaining search.",
    teaching_points: [
      "Useful when you want to contrast basic branching with explicit simplification steps.",
      "Still chronologically backtracks, so it stays close to the search tree.",
      "Shows how pure literals can shrink the formula before harder reasoning begins.",
    ],
  },
  cdcl_classical: {
    name: "CDCL Classical",
    era: "1990s",
    historical_note: "Introduces implication reasons, conflict analysis, and learned clauses.",
    detail:
      "CDCL Classical extends DPLL with implication tracking and clause learning. When a conflict occurs, the solver analyses its cause, learns a clause, and can jump back to an earlier decision level.",
    teaching_points: [
      "Best for learning why CDCL is more powerful than plain chronological backtracking.",
      "Reason clauses turn propagations into a causal graph that students can inspect step-by-step.",
      "Backjumping and learning make the solver revisit fewer failing branches.",
    ],
  },
  cdcl_restart: {
    name: "CDCL Restart",
    historical_note: "A restart-oriented view with learning plus modern restart behaviour.",
    detail:
      "CDCL Restart keeps the classical CDCL machinery, then adds the restart patterns associated with modern high-performance SAT solvers. It is useful for seeing how engineering choices change solver behaviour.",
    teaching_points: [
      "Shows the same implication and learning logic as CDCL Classical.",
      "Restarts illustrate how practical SAT solvers regularly revisit the search with learned knowledge intact.",
      "Helpful for discussing how research solvers move beyond textbook DPLL-style search.",
    ],
  },
};

const SUBSCRIPT_DIGITS = {
  0: "₀",
  1: "₁",
  2: "₂",
  3: "₃",
  4: "₄",
  5: "₅",
  6: "₆",
  7: "₇",
  8: "₈",
  9: "₉",
  "-": "₋",
};

export {
  DEFAULT_GENERATOR,
  BOOLEAN_FORMULA_EXAMPLE,
  FORMULA_INPUT_MODES,
  PLAYBACK_SPEEDS,
  STAGES,
  SOLVER_UI_META,
  SUBSCRIPT_DIGITS,
};
