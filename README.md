# Final Year Project - SAT Solver Implementation

[![Status][status-img]][status]
[![Language][language-img]][language]
[![Domain][domain-img]][domain]
[![Project Type][project-type-img]][project-type]
[![Maintained][maintained-img]][maintained]

An in-progress final year project focused on the design, implementation, and evaluation of SAT solving techniques, starting from CNF parsing and formula evaluation and progressing toward DPLL-based solving and more advanced methods such as CDCL.

## Table of Contents

- [Project Overview](#project-overview)
- [Focus Areas](#focus-areas)
- [Goals and Scope](#goals-and-scope)
- [Current Progress](#current-progress)
- [Current Repository Structure](#current-repository-structure)
- [How to Use](#how-to-use)
- [Planned Work and Roadmap](#planned-work-and-roadmap)
- [Documentation](#documentation)
- [Author](#author)

## Project Overview

This repository documents both the software implementation and technical development process for a SAT solver project. The work is structured to combine theoretical understanding with practical solver engineering, with an emphasis on correctness, testability, and iterative improvement.

## Focus Areas

- DIMACS CNF parsing and evaluation workflows
- Core SAT solving strategies using DPLL variants
- Verification through unit tests on representative CNF inputs
- Progressive development toward advanced conflict-driven solving techniques

## Goals and Scope

- Build a reliable SAT solving foundation starting from CNF evaluation
- Implement and compare DPLL-oriented solving approaches
- Establish a clear code and test structure suitable for academic reporting
- Extend the solver toward advanced techniques, including CDCL, as the project matures

## Current Progress

The repository currently contains a working SAT foundation with tested components and ongoing solver development:

- CNF evaluator implementation is available and tested
- DIMACS format parsing is implemented
- Truth assignment evaluation for CNF formulas is implemented
- DPLL-related implementation work is present in the product module
- Unit tests are included for core evaluator and DPLL components
- The broader direction is to progress from DPLL foundations toward more advanced SAT solving, including CDCL-style techniques

## Current Repository Structure

```text
PROJECT/
├── README.md                    # This file
├── diary.md                     # Development diary and progress log
├── documents/
│   └── README.md                # Documentation folder
└── product/
    ├── cnf_evaluator.py         # CNF evaluation implementation
    ├── DPLL_evaluator.py        # DPLL algorithm implementation
    ├── README.md                # Product documentation
    ├── data/
    │   ├── demo.cnf              # Sample CNF file
    │   └── with_pure_literal.cnf # CNF file for pure literal testing
    └── test/
        ├── test_cnf_evaluator.py   # CNF evaluator unit tests
        └── test_DPLL_evaluator.py  # DPLL evaluator unit tests
```

## How to Use

- Start with `product/README.md` for implementation-specific usage details.
- Use the sample CNF files in `product/data/` for initial validation.
- Run and extend tests in `product/test/` while adding new solver functionality.

## Planned Work and Roadmap

- Continue strengthening DPLL solver behavior and supporting procedures
- Expand test coverage for solver edge cases and larger CNF instances
- Add structured benchmarking and comparative evaluation
- Advance implementation toward conflict-driven techniques (CDCL)
- Consolidate findings into final technical and experimental project documentation

## Documentation

- `diary.md`: development log and project progress notes
- `documents/README.md`: documentation index and supporting write-ups
- `product/README.md`: product-level implementation and usage notes

## Author

- **Jared Tan**
- Last Updated: **22-3-2025**

[status-img]: https://img.shields.io/badge/status-in%20progress-0a7f5a?style=for-the-badge
[status]: #current-progress

[language-img]: https://img.shields.io/badge/language-python-3776ab?style=for-the-badge&logo=python&logoColor=white
[language]: #focus-areas

[domain-img]: https://img.shields.io/badge/domain-sat%20solving-1f4e79?style=for-the-badge
[domain]: #project-overview

[project-type-img]: https://img.shields.io/badge/project-final%20year%20project-5c4ee5?style=for-the-badge
[project-type]: #goals-and-scope

[maintained-img]: https://img.shields.io/badge/maintained-yes-2d7d46?style=for-the-badge
[maintained]: #planned-work-and-roadmap
