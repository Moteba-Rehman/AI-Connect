import pandas as pd
import os
import re
from enum import Enum


class DataParser:
    def __init__(self, testcase=0, path=None):
        self.houses = []
        self.enums = []
        self.constraints = []
        self.csp_domains = {}
        self._houses = None
        self.list_values = {}
        self.categories = []
        self.categories_norm = []

        # Robust path finding
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # Go up until the CSV is found (adjust the number of ".." if your structure changes)
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
        self.path = path or os.path.join(BASE_DIR, "Test_100_Puzzles.csv")

        self.setup(testcase)

    # Constraint operators
    equal = lambda self, x, y: x == y
    nequal = lambda self, x, y: x != y
    left = lambda self, x, y: x < y
    right = lambda self, x, y: x > y
    dleft = lambda self, x, y: x - y == -1
    dright = lambda self, x, y: x - y == 1
    nextto = lambda self, x, y: abs(x - y) == 1
    betw = lambda self, x, y: abs(x - y) == 2

    def setup(self, testcase):
        k = testcase
        if not os.path.exists(self.path):
            raise FileNotFoundError(f"Could not find CSV at {self.path}")

        df = pd.read_csv(self.path)
        puzzle_raw = df["puzzle"].iloc[k]
        self.puzzle_id = df["id"].iloc[k]

        # Robustly split into Header and Clues
        if "Clues:" in puzzle_raw:
            parts = puzzle_raw.split("Clues:", 1)
        else:
            # Fallback for different casing or formatting
            parts = re.split(r'clues:', puzzle_raw, flags=re.IGNORECASE)

        header_part = parts[0]
        clues_part = parts[1] if len(parts) > 1 else ""

        # Get house count from size (e.g., "3*3")
        size_str = df["size"].iloc[k]
        houses_amount = int(str(size_str).split("*")[0])
        self.get_houses(houses_amount)

        # Parse categories and values from header
        lines = header_part.strip().splitlines()
        count = 1
        for line in lines:
            if ":" in line and "house" not in line.lower():
                values_enums = self.get_enums(line, count)
                if values_enums:
                    self.list_values[self.enums[-1]] = values_enums
                    count += 1

        self.csp_domains = {h: {cat: vals.copy() for cat, vals in self.list_values.items()} for h in self.houses}

        # Parse Clues
        clues = clues_part.strip().splitlines()
        self.get_constraints(clues)
        self.categories = list(self.list_values.keys())

    def get_houses(self, h):
        self.houses = [f"H{i}" for i in range(1, int(h) + 1)]
        self._houses = Enum("Houses", self.houses)
        self.houses = [self._houses[h_name] for h_name in self.houses]
        return self.houses

    def get_enums(self, text, count):
        # Handle "Category: val1, val2" or "Category: `val1`, `val2`"
        name_part, val_part = text.split(":", 1)

        values = re.findall(r"`(.*?)`", val_part)
        if not values:
            # Fallback to comma-separated values if backticks are missing
            values = [v.strip().lower().rstrip(".") for v in val_part.split(",")]

        values = [v for v in values if v]  # Remove empty strings

        name_list = [s for s in name_part.split() if s not in ["", "-"]]
        category_norm = "_".join(name_list)

        # Create unique Enum names (replacing spaces with underscores)
        enum_members = {v.replace(" ", "_"): v for v in values}
        new_enum = Enum(category_norm, enum_members)
        self.enums.append(new_enum)

        return list(new_enum)

    def get_constraints(self, clues):
        # [Existing logic remains mostly the same, ensuring it uses the new lists]
        house_keywords = ["first house", "second house", "third house", "fourth house", "fifth house", "sixth house"]

        for c in clues:
            if not c.strip(): continue

            val = []
            for category_enum in self.list_values:
                for enum_val in self.list_values[category_enum]:
                    if re.search(r'\b' + re.escape(enum_val.value) + r'\b', c, re.IGNORECASE):
                        val.extend([category_enum, enum_val])

            # Logic to handle 2-value constraints (standard CSP)
            if len(val) >= 4:
                # Keep order consistent with clue text
                if c.lower().find(val[1].value.lower()) > c.lower().find(val[3].value.lower()):
                    val[0], val[2], val[1], val[3] = val[2], val[0], val[3], val[1]

            # Check for fixed house assignments ("first house", etc.)
            assigned_house = False
            for i, keyword in enumerate(house_keywords):
                if keyword in c.lower():
                    if len(val) >= 2:
                        self.reduce_domains(i + 1, val[0], val[1])
                    assigned_house = True
                    break

            if assigned_house or len(val) < 4: continue

            # Directional/Relative Constraints
            if "left" in c.lower():
                val.insert(0, self.dleft if "directly" in c.lower() else self.left)
            elif "right" in c.lower():
                val.insert(0, self.dright if "directly" in c.lower() else self.right)
            elif "next to" in c.lower():
                val.insert(0, self.nextto)
            elif "between" in c.lower():
                val.insert(0, self.betw)
            elif "not" in c.lower():
                val.insert(0, self.nequal)
            else:
                val.insert(0, self.equal)

            self.constraints.append(val)

    def reduce_domains(self, house_nr, category, value):
        target_house = self.houses[house_nr - 1]
        self.csp_domains[target_house][category] = [value]
        for h_key in self.houses:
            if h_key != target_house:
                if value in self.csp_domains[h_key][category]:
                    self.csp_domains[h_key][category].remove(value)