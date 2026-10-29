import os
import shutil
from pathlib import Path

def copy_visualization_files(data_path):
    """
    Copies .fig and .png files from 'Preprocess' to a new 'Visualization' folder.
    Organizes them into subfolders based on Subject ID while keeping originals in Preprocess.
    """
    # 1. Setup Dynamic Paths based on user input
    data_dir = Path(data_path)
    project_root = data_dir.parent
    preprocess_dir = project_root / "Preprocess"
    visualization_root = project_root / "Visualization"

    if not preprocess_dir.exists():
        print(f"Error: Preprocess folder not found at {preprocess_dir}")
        return

    print(f"Scanning: {preprocess_dir}")
    print(f"Destination: {visualization_root}\n")

    copied_count = 0

    # 2. Iterate through ID folders in Preprocess
    for id_folder in preprocess_dir.iterdir():
        if id_folder.is_dir():
            id_name = id_folder.name
            
            # Find all .fig and .png files
            files_to_copy = list(id_folder.glob("*.fig")) + list(id_folder.glob("*.png"))
            
            if files_to_copy:
                # Create the specific ID folder in Visualization if it doesn't exist
                target_id_dir = visualization_root / id_name
                target_id_dir.mkdir(parents=True, exist_ok=True)
                
                for file_path in files_to_copy:
                    target_file_path = target_id_dir / file_path.name
                    
                    # Use shutil.copy2 to copy the files (preserves metadata)
                    try:
                        shutil.copy2(str(file_path), str(target_file_path))
                        print(f"  [COPIED] {file_path.name} -> Visualization/{id_name}/")
                        copied_count += 1
                    except Exception as e:
                        print(f"  [FAILED] Could not copy {file_path.name}: {e}")

    print(f"\n--- Task Complete ---")
    print(f"Total files copied to Visualization: {copied_count}")

if __name__ == "__main__":
    # User inputs the Data path to establish the project root
    print("--- ASD Plot Copier ---")
    user_input = input("Enter the RAW DATA folder path: ").strip().strip('"')
    
    if os.path.exists(user_input):
        copy_visualization_files(user_input)
    else:
        print("Invalid path. Execution aborted.")