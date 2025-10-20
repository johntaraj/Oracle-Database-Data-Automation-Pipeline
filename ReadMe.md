

# Automated Data-to-Excel Reporting Pipeline

This project is a configuration-driven Python pipeline designed to automate the process of fetching data from a database (specifically Oracle) and populating pre-formatted Excel templates. It streamlines recurring reporting tasks, saving time and reducing manual errors.

## Core Concept

The entire workflow is controlled by a central `config.csv` file. Each row in this file defines a task: which SQL query to run, which Excel template and sheet to use, and where to insert the data. This approach makes the pipeline highly flexible and easy to manage without changing any code.

## Features

-   **Configuration-Driven:** No hardcoded paths or queries. Manage the entire workflow from `config.csv`.
-   **Dynamic SQL:** Use variables (e.g., `&year`, `&region_id`) in your SQL files, which are populated from a JSON file at runtime.
-   **Automated Variable Handling:** A helper script scans your SQL files and generates a `variable.json` file for you to fill in.
-   **Combinatorial Reports:** Provide multiple comma-separated values for a variable (e.g., months `1,2,3`) to automatically generate a separate report for each value combination.
-   **Batch Processing:** Run multiple reports for different templates in a single execution.

## Project Structure

A typical project setup is organized into a main folder containing script groups:

```
.
├── Project_Alpha/                  # MainFolder: A container for a set of reports
│   ├── Scripts_Group_A/            # SkriptFolder: Contains files for a specific report
│   │   ├── template.xlsx           # Your Excel template file
│   │   ├── query.sql               # Your SQL script with optional variables
│   │   └── variable.json           # Auto-generated file for variable values
│   └── Output/                     # Generated output files will be saved here
│       └── output_template.xlsx
│
├── config.csv                      # The master configuration file for all projects
├── 1_variable.py                   # Script to find variables in SQL files
├── 3_main.py                       # The main script to execute the pipeline
├── 4_jahr.py                       # Utility script to quickly update year variables
└── README.md
```

## How to Use

### Step 1: Configuration

1.  **Set up Folders:** Create your `MainFolder` and `SkriptFolder` structure. Place your `.xlsx` templates and `.sql` scripts inside the appropriate `SkriptFolder`.
2.  **Edit `config.csv`:** Add a row for each data-writing task. Specify the folders, files, and target location (start row/column) for the data.

| MainFolder | SkriptFolder | Template | Sheet | SQLscript | StartRow | StartColumn |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Project_Alpha | Scripts_Group_A | template.xlsx | Sheet1 | query.sql | 2 | 1 |

### Step 2: Generate and Fill Variables

1.  Run the variable generator script:
    ```bash
    python 1_variable.py
    ```
2.  The script will prompt you to select your folders and will create a `variable.json` inside each `SkriptFolder`.
3.  Open the `variable.json` and provide values for the variables found in your SQL scripts.
    ```json
    {
        "template.xlsx": {
            "query.sql": {
                "year": "2024",
                "status": "active"
            }
        }
    }
    ```

### Step 3: Run the Pipeline

1.  Execute the main script:
    ```bash
    python 3_main.py
    ```
2.  Enter your database password when prompted and select the `MainFolder` and `Template`(s) to process.
3.  The script will generate the populated Excel files and save them in the `Output` directory.

### (Optional) Quick Year Update

To prepare for a new year's reports, use the helper script to update all year-related variables at once.
```bash
python 4_jahr.py
```

## Prerequisites

-   Python 3.x
-   Required libraries: `oracledb`, `openpyxl`

```bash
pip install oracledb openpyxl
```

You will also need to configure your database DSN (Data Source Name) inside the `3_main.py` script.

## Contributing

Feel free to open an issue or submit a pull request for any improvements or bug fixes.

## License

This project is open-source and available under the [MIT License](LICENSE).