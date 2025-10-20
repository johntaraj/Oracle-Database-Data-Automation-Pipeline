#!/usr/bin/env python
import os
import re
import json
import csv
import itertools

def read_config(config_path):
    with open(config_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return list(reader)

def list_unique(items):
    seen = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return seen

def extract_variables_from_file(file_path):
    pattern = re.compile(r'&+([a-zA-Z_]\w*)')
    variables = set()
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
        for var in pattern.findall(content):
            variables.add(var)
    return list(variables)

def generate_combinations(variables_dict):
    """
    Given a dict of variables with their string values (possibly comma‐separated),
    split each value and produce a list of combination dictionaries.
    """
    var_lists = {}
    for var, val in variables_dict.items():
        if val.strip() == "":
            var_lists[var] = [""]
        else:
            # Split on comma and remove extra spaces
            var_lists[var] = [v.strip() for v in val.split(",") if v.strip()]
    keys = sorted(var_lists.keys())
    lists = [var_lists[k] for k in keys]
    combos = []
    for prod in itertools.product(*lists):
        combo = {k: v for k, v in zip(keys, prod)}
        combos.append(combo)
    return combos

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(script_dir, "config.csv")
    if not os.path.exists(config_file):
        print("config.csv not found!")
        return
    configs = read_config(config_file)
    
    # List unique MainFolders from CSV.
    main_folders = list_unique([row['MainFolder'].strip() for row in configs if row.get('MainFolder')])
    print("Select a MainFolder:")
    for i, mf in enumerate(main_folders, 1):
        print(f"{i}. {mf}")
    choice = input("Enter number: ").strip()
    try:
        selected_main = main_folders[int(choice)-1]
    except Exception as e:
        print("Invalid selection.")
        return

    # Filter configs for the selected MainFolder.
    configs_main = [row for row in configs if row['MainFolder'].strip() == selected_main]
    # List unique SkriptFolder values.
    skript_folders = list_unique([row['SkriptFolder'].strip() for row in configs_main if row.get('SkriptFolder')])
    print("Select SkriptFolder(s) to process (comma separated numbers or 'all'):")
    for i, sf in enumerate(skript_folders, 1):
        print(f"{i}. {sf}")
    choice = input("Enter selection: ").strip()
    if choice.lower() == "all":
        selected_skript_folders = skript_folders
    else:
        try:
            indices = [int(x.strip()) for x in choice.split(",")]
            selected_skript_folders = [skript_folders[i-1] for i in indices]
        except Exception as e:
            print("Invalid selection.")
            return

    # Process each selected SkriptFolder.
    for sf in selected_skript_folders:
        # Filter CSV rows for this MainFolder and SkriptFolder.
        configs_sf = [row for row in configs_main if row['SkriptFolder'].strip() == sf]
        # Group by Template.
        templates = list_unique([row['Template'].strip() for row in configs_sf if row.get('Template')])
        variable_data = {}  # Structure: { Template: { SQLscript: { var: "" } } }
        for tmpl in templates:
            variable_data[tmpl] = {}
            configs_tmpl = [row for row in configs_sf if row['Template'].strip() == tmpl]
            for row in configs_tmpl:
                sql_file = row['SQLscript'].strip()
                # SQL file path: MainFolder/SkriptFolder/SQLscript
                file_path = os.path.join(script_dir, selected_main, sf, sql_file)
                if os.path.exists(file_path):
                    vars_extracted = extract_variables_from_file(file_path)
                    variable_data[tmpl][sql_file] = {var: "" for var in vars_extracted}
                else:
                    print(f"SQL file {file_path} not found.")
        # Save extracted variables to a JSON file in the SkriptFolder.
        output_path = os.path.join(script_dir, selected_main, sf, "variable.json")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(variable_data, f, indent=4)
        print(f"Extracted variables saved to {output_path}")
        print("Please edit the file and fill in the variable values as desired. Then press Enter to continue...")
        input()  # Wait for user to update the file

        # Reload the updated variable.json from disk.
        with open(output_path, 'r', encoding='utf-8') as f:
            updated_vars = json.load(f)

        # Optionally generate combination files.
        gen_combo = input("Generate combination files based on variable values? (y/n): ").strip().lower()
        if gen_combo == 'y':
            for tmpl, sql_dict in updated_vars.items():
                merged = {}
                for sql, vars_dict in sql_dict.items():
                    for var, val in vars_dict.items():
                        if var in merged:
                            existing = merged[var]
                            new_vals = val.strip()
                            if new_vals and new_vals not in existing:
                                merged[var] = existing + "," + new_vals
                        else:
                            merged[var] = val.strip()
                combos = generate_combinations(merged)
                if not combos:
                    print(f"No combinations generated for template {tmpl}. Check your variable values.")
                for idx, combo in enumerate(combos, 1):
                    combo_file = os.path.join(script_dir, selected_main, sf, f"variable_combination_{tmpl}_{idx}.json")
                    with open(combo_file, 'w', encoding='utf-8') as f:
                        json.dump(combo, f, indent=4)
                    print(f"Combination file created: {combo_file}")

if __name__ == '__main__':
    main()
