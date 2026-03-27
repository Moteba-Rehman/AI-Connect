import csv
import os
import json

HEADER = ["id", "grid_solution", "steps"]


def append_results_csv(filename, test_id, domains, houses, categories, steps=0):
    # 1. Force absolute path to the same folder as Main.py
    # This ensures the file is created exactly where the script is running.
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_dir, filename)

    file_exists = os.path.exists(file_path)

    # 2. Build header exactly as required for the internal JSON grid
    # Uses the Enum class name (e.g., "Color", "Pet")
    header = ["House"] + [cat.__name__ for cat in categories]
    rows = []

    # 3. Sort houses to ensure they appear as H1, H2, H3...
    for h in sorted(houses, key=lambda x: getattr(x, 'value', 0)):
        # Extract house number (e.g., 1, 2, 3)
        h_val = getattr(h, 'value', str(h))
        row = [str(h_val)]

        for cat in categories:
            # Safely get the list of values for this house/category
            domain_list = domains.get(h, {}).get(cat, [])

            if domain_list:
                # Take the first possible value
                val_obj = domain_list[0]

                # Get string representation (works for Enums or strings)
                # We use .name for the key (e.g. RED) or .value for display (e.g. red)
                # You requested .name in your snippet, so we use that.
                raw_value = getattr(val_obj, 'name', str(val_obj))

                # Apply your specific casing rules
                cat_name_lower = cat.__name__.lower()
                display_string = raw_value.replace("_", " ")  # clean up underscores

                if any(k in cat_name_lower for k in ["name", "person", "nationality"]):
                    row.append(display_string.capitalize())
                else:
                    row.append(display_string.lower())
            else:
                row.append("")  # Fallback for unsolved domains

        rows.append(row)

    # 4. Create the JSON grid string
    grid_solution = json.dumps({
        "header": header,
        "rows": rows
    }, indent=None)  # Keep it compact

    # 5. Write to CSV with immediate flush
    try:
        with open(file_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(HEADER)
            writer.writerow([test_id, grid_solution, steps])
            f.flush()  # Ensure it writes to disk immediately
    except Exception as e:
        print(f"Error writing to {filename}: {e}")