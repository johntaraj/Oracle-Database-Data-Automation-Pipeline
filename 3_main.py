import oracledb
import openpyxl
import csv
import re
import logging
import getpass
import os
import json
import itertools

def read_config(filename):
    # Expected columns: MainFolder,SkriptFolder,Template,Sheet,SQLscript,StartRow,StartColumn,RowNumber
    with open(filename, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return list(reader)

def split_sql_statements(sql_text):
    """
    Splits a SQL script into a list of individual statements.
    Handles semicolons within string literals correctly.
    """
    statements = []
    current_statement = ""
    in_string = False
    
    for char in sql_text:
        current_statement += char
        if char == "'":
            in_string = not in_string
        elif char == ';' and not in_string:
            # We found the end of a statement
            trimmed_statement = current_statement.strip()
            if trimmed_statement:
                statements.append(trimmed_statement)
            current_statement = ""
            
    # Add the last statement if it doesn't end with a semicolon
    last_trimmed = current_statement.strip()
    if last_trimmed:
        statements.append(last_trimmed)
        
    return statements

def process_sql_file(filename, var_values):
    """
    Reads a SQL file, substitutes variables, and splits it into a list of executable statements.
    """
    with open(filename, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    # Substitute variables first
    def repl(match):
        param_name = match.group(1)
        return var_values.get(param_name, "")
    
    processed_sql = re.sub(r'&+([a-zA-Z_]\w*)', repl, sql_content)
    
    # Split the content into individual statements
    sql_statements = split_sql_statements(processed_sql)
    
    # Clean each individual statement (removes comments, trailing semicolons, etc.)
    cleaned_statements = [clean_sql(stmt) for stmt in sql_statements if clean_sql(stmt)]
    
    return cleaned_statements

def clean_sql(sql):
    cleaned_lines = []
    for line in sql.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('--') or re.match(r'(?i)^DEF\b', stripped):
            continue
        cleaned_lines.append(line)
    cleaned_sql = "\n".join(cleaned_lines).strip()
    # Remove a trailing semicolon if it exists
    if cleaned_sql.endswith(';'):
        cleaned_sql = cleaned_sql[:-1].strip()
    return cleaned_sql

def load_json(filepath):
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except:
                return {}
    return {}

def write_json(filepath, data):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)

def write_data_to_sheet(ws, start_row, start_col, rows):
    current_row = start_row
    for row in rows:
        current_col = start_col
        for value in row:
            ws.cell(row=current_row, column=current_col, value=value)
            current_col += 1
        current_row += 1

def compute_combinations(var_values):
    lists = {}
    for k, v in var_values.items():
        if isinstance(v, str) and ',' in v:
            lists[k] = [item.strip() for item in v.split(',') if item.strip()]
        else:
            lists[k] = [v.strip()] if isinstance(v, str) else [v]
    keys = sorted(lists.keys())
    product = list(itertools.product(*(lists[k] for k in keys)))
    combinations = []
    for tup in product:
        combo = {k: val for k, val in zip(keys, tup)}
        combinations.append(combo)
    return combinations

def merge_var_values(v1, v2):
    result = v1.copy()
    result.update(v2)
    return result

def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(script_dir, 'config.csv')
    if not os.path.exists(config_file):
        logging.error("Config file not found.")
        return
    configs = read_config(config_file)
    if not configs:
        logging.error("No configurations found.")
        return

    # Select MainFolder from CSV.
    main_folders = sorted(list({row['MainFolder'].strip() for row in configs}))
    print("Select MainFolder:")
    for i, mf in enumerate(main_folders, 1):
        print(f"{i}. {mf}")
    try:
        choice = input("Enter number: ").strip()
        selected_main = main_folders[int(choice)-1]
    except Exception as e:
        logging.error("Invalid selection.")
        return

    # Create the Output directory inside the selected MainFolder
    output_dir = os.path.join(script_dir, selected_main, "Output")
    os.makedirs(output_dir, exist_ok=True)
    logging.info(f"Output directory created at: {output_dir}")

    configs_main = [row for row in configs if row['MainFolder'].strip() == selected_main]
    # Select Template(s) to fill.
    templates = sorted(list({row['Template'].strip() for row in configs_main}))
    print("Select Template(s) to fill (comma separated or 'all'):")
    for i, tmpl in enumerate(templates, 1):
        print(f"{i}. {tmpl}")
    tmpl_choice = input("Enter selection: ").strip()
    if tmpl_choice.lower() == "all":
        selected_templates = templates
    else:
        try:
            indices = [int(x.strip()) for x in tmpl_choice.split(",")]
            selected_templates = [templates[i-1] for i in indices]
        except Exception as e:
            logging.error("Invalid selection.")
            return

    configs_selected = [row for row in configs_main if row['Template'].strip() in selected_templates]

    # Group by (SkriptFolder, Template) because files are in MainFolder/SkriptFolder.
    grouped = {}
    for row in configs_selected:
        key = (row['SkriptFolder'].strip(), row['Template'].strip())
        grouped.setdefault(key, []).append(row)

    # Set up Oracle DB connection.
    dsn = "<your_dsn_here>"
    user = ""
    password = getpass.getpass("Enter DB Password: ")
    try:
        connection = oracledb.connect(user=user, password=password, dsn=dsn)
        logging.info("Database connection established.")
    except Exception as e:
        logging.error(f"Database connection failed: {e}")
        return

    overall_report = {}
    for (skr_folder, tmpl) in grouped:
        overall_report.setdefault(tmpl, [])
        template_path = os.path.join(script_dir, selected_main, skr_folder, tmpl)
        if not os.path.exists(template_path):
            logging.error(f"Template file {template_path} not found.")
            continue

        var_json_path = os.path.join(script_dir, selected_main, skr_folder, "variable.json")
        var_data = load_json(var_json_path)

        rep_vars = None
        for row in grouped[(skr_folder, tmpl)]:
            sql_file = row['SQLscript'].strip()
            if tmpl in var_data and sql_file in var_data[tmpl]:
                rep_vars = var_data[tmpl][sql_file]
                break
        if rep_vars is None:
            rep_vars = {}

        combo_list = compute_combinations(rep_vars)
        if len(combo_list) > 1:
            logging.info(f"Found {len(combo_list)} combinations for template {tmpl}.")
        else:
            logging.info(f"No multi-value variables found for template {tmpl}.")
        
        for combo_index, combo in enumerate(combo_list, start=1):
            wb = openpyxl.load_workbook(template_path)
            for row in grouped[(skr_folder, tmpl)]:
                sheet_name = row['Sheet'].strip()
                if sheet_name not in wb.sheetnames:
                    logging.error(f"Sheet {sheet_name} not found in {template_path}.")
                    continue
                ws = wb[sheet_name]
                sql_file = row['SQLscript'].strip()
                sql_path = os.path.join(script_dir, selected_main, skr_folder, sql_file)
                if not os.path.exists(sql_path):
                    logging.error(f"SQL file {sql_path} not found.")
                    continue

                var_values = {}
                if tmpl in var_data and sql_file in var_data[tmpl]:
                    var_values = var_data[tmpl][sql_file]
                
                var_values_updated = var_values.copy()
                for k, v in combo.items():
                    var_values_updated[k] = v

                # process_sql_file now returns a list of statements
                sql_statements = process_sql_file(sql_path, var_values_updated)
                
                if not sql_statements:
                    logging.warning(f"No executable SQL found in {sql_file} after processing. Skipping.")
                    continue

                logging.info(f"Executing {len(sql_statements)} statement(s) from {sql_file} for Template {tmpl}, Sheet {sheet_name} using combination {combo}.")
                
                try:
                    cursor = connection.cursor()
                    
                    # Execute all preliminary statements (if any)
                    for i, preliminary_sql in enumerate(sql_statements[:-1]):
                        logging.info(f"  -> Executing preliminary statement #{i+1}...")
                        cursor.execute(preliminary_sql)

                    # Execute the final statement and fetch its results
                    final_sql = sql_statements[-1]
                    logging.info(f"  -> Executing final statement to fetch data...")
                    cursor.execute(final_sql)
                    
                    rows_fetched = cursor.fetchall()
                    cursor.close()
                    logging.info(f"Fetched {len(rows_fetched)} rows from the final statement in {sql_file}.")
                
                except Exception as e:
                    logging.error(f"SQL execution error in {sql_file}: {e}")
                    # Ensure cursor is closed on error if it was opened
                    if 'cursor' in locals() and cursor:
                        cursor.close()
                    continue
                
                try:
                    start_row = int(row.get('StartRow', 1))
                    start_col = int(row.get('StartColumn', 1))
                except Exception as e:
                    logging.error(f"Invalid start row/column in config: {e}")
                    continue
                
                # Directly write data without checking for mapping
                write_data_to_sheet(ws, start_row, start_col, rows_fetched)
                
                expected = row.get('RowNumber', '').strip() or "Not specified"
                overall_report[tmpl].append({
                    'SQLscript': sql_file,
                    'fetched': len(rows_fetched),
                    'expected': expected,
                    'combo': combo
                })
            
            base_name = os.path.splitext(os.path.basename(tmpl))[0]
            if len(combo_list) > 1:
                output_filename = f"output_{base_name}_combo_{combo_index}.xlsx"
            else:
                output_filename = f"output_{base_name}.xlsx"
            
            # Save the file to the new "Output" directory
            output_file = os.path.join(output_dir, output_filename)
            wb.save(output_file)
            logging.info(f"Saved output Excel file: {output_file}")

    connection.close()
    logging.info("Database connection closed.")
    logging.info("\n======== FINAL REPORT ========")
    for tmpl, entries in overall_report.items():
        logging.info(f"\nTemplate: {tmpl}")
        for entry in entries:
            logging.info(f"Script {entry['SQLscript']} fetched {entry['fetched']} rows (Expected: {entry['expected']}). Combination used: {entry['combo']}")
    logging.info("======== END OF REPORT ========")

if __name__ == '__main__':
    main()