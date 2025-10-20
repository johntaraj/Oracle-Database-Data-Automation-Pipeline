import csv
import json
import os

def update_year_in_keys(data, year):
    """Recursevly update values for keys containing 'jahr' or 'year' (case-insensitive)"""
    if isinstance(data, dict):
        for key in list(data.keys()):
            if 'jahr' in key.lower() or 'year' in key.lower():
                data[key] = year
            update_year_in_keys(data[key], year)
    elif isinstance(data, list):
        for item in data:
            update_year_in_keys(item, year)

def main():
    # Get current Skript directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Read year input
    year = input("Wählen Sie das Jahr aus: ")
    while not (year.isdigit() and len(year) == 4):
        print("Ungültige Eingabe. Bitte geben Sie eine 4-stellige Zahl ein.")
        year = input("Wählen Sie das Jahr aus: ")

    # Read config.csv and get unique MainFolders
    config_path = os.path.join(script_dir, "config.csv")
    main_folders = set()
    
    try:
        with open(config_path, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                if row['MainFolder'].strip():
                    main_folders.add(row['MainFolder'].strip())
    except FileNotFoundError:
        print("Fehler: config.csv nicht gefunden!")
        return

    # Convvert to sorted list
    main_folders = sorted(main_folders)
    
    # Ask for folder selection
    print("\nWessen Auswertung möchten Sie das Jahr ändern?")
    for i, folder in enumerate(main_folders, 1):
        print(f"{i}: {folder}")
    
    selection = input("\nGeben Sie die Nummer ein oder 'all' für alle: ").strip().lower()

    # process sellection
    selected_folders = []
    if selection == 'all':
        selected_folders = main_folders
    else:
        try:
            index = int(selection) - 1
            if 0 <= index < len(main_folders):
                selected_folders.append(main_folders[index])
            else:
                print("Ungültige Auswahl!")
                return
        except ValueError:
            print("Ungültige Eingabe!")
            return

    # Process selected folders
    for folder in selected_folders:
        target_dir = os.path.join(script_dir, folder)
        
        if not os.path.exists(target_dir):
            print(f"\nOrdner '{folder}' existiert nicht. Überspringe...")
            continue
            
        print(f"\nVerarbeite Ordner: {folder}")
        
        # Walk through all subdirectories
        for root, _, files in os.walk(target_dir):
            for file in files:
                if file == "variable.json":
                    json_path = os.path.join(root, file)
                    
                    try:
                        with open(json_path, 'r+', encoding='utf-8') as f:
                            data = json.load(f)
                            update_year_in_keys(data, year)
                            f.seek(0)
                            json.dump(data, f, indent=4, ensure_ascii=False)
                            f.truncate()
                        print(f"Erfolgreich aktualisiert: {json_path}")
                    except Exception as e:
                        print(f"Fehler bei {json_path}: {str(e)}")

if __name__ == "__main__":
    main()