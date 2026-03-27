from data_parser import DataParser
from BacktrackingSolver import BacktrackingSolver
from results_writer import append_results_csv
import os

# Clean up old results
OUTPUT_FILE = "results.csv"
if os.path.exists(OUTPUT_FILE):
    os.remove(OUTPUT_FILE)

TOTAL_TESTS = 100

for i in range(TOTAL_TESTS):
    print(f"\n=== Solving testcase {i} ===")

    try:
        # Initializing the parser with the current index 'i' ensures order
        dataparser = DataParser(testcase=i)

        CSP_DOMAINS = dataparser.csp_domains
        houses = dataparser.houses
        constraints = dataparser.constraints

        backtracker = BacktrackingSolver(CSP_DOMAINS, constraints, houses)
        solved = backtracker.solve(use_ac3_preprocess=True)

        steps = backtracker.steps
        if solved:
            print(f"Testcase {i} solved in {steps} steps")
        else:
            print(f"Testcase {i} failed")

        # Writing results immediately after solving each case keeps them in order
        append_results_csv(
            filename=OUTPUT_FILE,
            test_id=dataparser.puzzle_id,
            domains=CSP_DOMAINS,
            houses=houses,
            categories=dataparser.categories,
            steps=steps
        )
    except FileNotFoundError as e:
        print(f"Error: {e}")
        break

print("\n=== ALL DONE ===")