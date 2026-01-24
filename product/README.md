### Running the Applications
Make sure to navigate to the product directory:
```bash
cd PROJECT/product
```

#### CNF Evaluator
This is part of the early deliverables
```bash
python cnf_evaluator.py data/demo.cnf
```
Alternatively, you may press the start/run button on your IDE

#### DPLL Evaluator
This is part of the early deliverables
```bash
python DPLL_evaluator.py
```
Alternatively, you may press the start/run button on your IDE

### Running Tests
From the product directory:
```bash
python -m pytest test/ -v
```

Or run specific test files:
```bash
python -m pytest test/test_cnf_evaluator.py -v
python -m pytest test/test_DPLL_evaluator.py -v
```

## Documentation
See the documents folder for additional documentation and demo videos

---

*Last Updated: December 18, 2025* <br> 
*Author: Jared Tan*