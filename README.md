# Final Year Project - SAT Solver Implementation

This repository has been created to store your final year project.

You may edit it as you like, but please do not remove the default topics or the project members list. These need to stay as currently defined in order for your supervisor to be able to find your project.

A markdown file explains your repository and how to deploy your code.
<!-- 
## Project Deliverables Checklist

### Early Deliverables

- [ ] **Problem Description Report**
  - [ ] Full formal description of the SAT problem
  - [ ] Problem definition and scope
  - [ ] Research motivation and objectives

- [ ] **Theoretical Foundation Report**
  - [ ] P vs NP explanation
  - [ ] NP-completeness theory
  - [ ] NP-hardness concepts
  - [ ] Relationship between complexity classes

- [x] **CNF Evaluator Program**
  - [x] Read CNF from DIMACS format file
  - [x] Evaluate if assignment satisfies CNF
  - [x] Output true/false result
  - [x] Generate random truth assignments
  - [x] Testing and validation

- [ ] **DPLL Algorithm Investigation Report**
  - [ ] DPLL algorithm explanation
  - [ ] Pseudocode implementation
  - [ ] Manual worked examples
  - [ ] Diagrammatic examples on simple CNF formulas
  - [ ] Running time analysis
  - [ ] Complexity discussion

- [ ] **CNF Manipulation Procedures**
  - [ ] Partial assignment application function
  - [ ] Clause simplification (remove satisfied clauses)
  - [ ] Unsatisfiable detection (return False when appropriate)
  - [ ] Unit propagation support
  - [ ] Pure literal elimination

### Final Deliverables

- [ ] **DPLL SAT Solver**
  - [ ] Complete DPLL algorithm implementation
  - [ ] Efficient data structures
  - [ ] Variable selection heuristics
  - [ ] Backtracking mechanism
  - [ ] Performance optimization

- [ ] **Benchmarking and Testing**
  - [ ] Run solver on substantial benchmark instances
  - [ ] Performance measurement framework
  - [ ] Results documentation
  - [ ] Comparison with known results

- [ ] **Conflict-Driven Clause Learning (CDCL)**
  - [ ] CDCL theory investigation
  - [ ] Manual worked examples in report
  - [ ] CDCL pseudocode documentation
  - [ ] Conflict analysis explanation

- [ ] **Enhanced Solver with Clause Learning**
  - [ ] Simple clause learning heuristic implementation
  - [ ] Justification for chosen heuristic
  - [ ] Performance improvement demonstration
  - [ ] Benchmark comparison (before/after)

- [ ] **Comprehensive Experimental Report**
  - [ ] Experimental methodology
  - [ ] Multiple SAT solver comparisons
  - [ ] Benchmark library results analysis
  - [ ] Algorithm suitability conclusions
  - [ ] Performance in different situations
  - [ ] Future improvement suggestions -->

## Current Project Structure

```
PROJECT/
├── README.md                    # This file
├── diary.md                     # Development diary and progress log
├── documents/
│   └── README.md               # Documentation folder
└── product/
    ├── cnf_evaluator.py        # CNF evaluation implementation
    ├── DPLL_evaluator.py       # DPLL algorithm implementation
    ├── README.md               # Product documentation
    ├── data/
    │   ├── demo.cnf            # Sample CNF file
    │   └── with_pure_literal.cnf # CNF file for pure literal testing
    └── test/
        ├── test_cnf_evaluator.py  # CNF evaluator unit tests
        └── test_DPLL_evaluator.py # DPLL evaluator unit tests
```

## How to Use

### Running the CNF Evaluator
```bash
python cnf_evaluator.py data/demo.cnf
```

### Running Tests
```bash
python -m pytest test/
```

---

*Last Updated: December 18, 2025* <br>
*Author: Jared Tan*
