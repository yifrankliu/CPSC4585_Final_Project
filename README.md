## Searching for Quicker Binary Decision Diagrams

This repository contains all materials for Frank and Kingsten's CPSC 4485 (probabilistic programming) project.
The code is as follows

- A0_syntax_tree.py: Recursive implementation of probabilistic keywords such as And, Observe, Let, etc. to form a probabilistic programming language a la Racket (functional programming).
- A1_base_inference.py: Implements inference via enumeration on all possible worlds.
- A2_bdd.py: Provides a class to make binary decision diagrams (BDDs) from either a probabilistic program as defined in A0, or a rule passed in the form of a Python function.
Includes a visualizing tool and an inference function.
- A3_var_ordering_algos.py: Contains two algorithms (naive brute force, Rudell sifting) for finding variable orderings that minimize BDD size.
- A4_experiments.py: A working file that contains some rules and programs to run to above code on.
- A5_gen_experiments.py: A suite of generalized functions for running experiements.