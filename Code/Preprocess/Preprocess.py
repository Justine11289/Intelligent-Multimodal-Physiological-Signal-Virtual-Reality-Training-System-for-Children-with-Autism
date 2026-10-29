import os
import glob
import json
import concurrent.futures
from pathlib import Path
import EEG, EM, HM

def process_single(id_dir, root_path, output_root, processors):
    """
    Perform parallel preprocessing for a single subject ID without overwriting original files.
    """
    input_path = os.path.join(root_path, id_dir)
    output_path = os.path.join(output_root, id_dir)
    os.makedirs(output_path, exist_ok=True)
    # Define tasks: (module, file_suffix, json_root_key)
    for mode, (module, file_key, json_key) in processors.items():
        t_files = glob.glob(os.path.join(input_path, f"*{file_key}.json"))
        if not t_files:
            continue
        
        target_file = t_files[0]
        try:
            processed_data = module.process(target_file)
            if processed_data:
                new_filename = f"{id_dir}_{mode}.json"
                save_path = os.path.join(output_path, new_filename)
                
                with open(save_path, 'w', encoding='utf-8') as f:
                    json.dump({json_key: processed_data}, f, ensure_ascii=False, indent=4)
                print(f"  [SAVED] ID: {id_dir} | Task: {mode} | File: {new_filename}")
        except Exception as e:
            print(f"  [FAILED] ID: {id_dir} | Task: {mode} | Error: {e}")

def run_preprocess():
    # Prompt for the root data directory
    root_path = input("Enter the Data folder path: ").strip().strip('"')
    if not os.path.exists(root_path):
        print("Path error, please verify and try again.")
        return
    output_root = Path(root_path).parent / "Preprocess"
    # Configuration for different data types
    processors = {
        "EEG": (EEG, "_EEGDataClass", "EEGDataClass"),       # 5th-order Butterworth Filter
        "EM": (EM, "_PicoLeftRightEyeData", "PicoLeftRightEyeData"), # Eye-tracking Coord Conversion
        "HM": (HM, "_JointTrackingData", "JointTrackingData")   # Head-motion Euler Conversion
    }

    # Retrieve all ID subdirectories
    id_folders = [d for d in os.listdir(root_path) if os.path.isdir(os.path.join(root_path, d))]
    
    print(f"Starting parallel processing for {len(id_folders)} folders...")

    # Utilize multi-threading to improve processing speed
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = [
            executor.submit(process_single, id_dir, str(root_path), str(output_root), processors) 
            for id_dir in id_folders
        ]
        
        for future in concurrent.futures.as_completed(futures):
            try:
                # Output completion message for each thread
                future.result()
            except Exception as e:
                print(f"Thread exception: {e}")

    print("\nAll preprocessing tasks completed.")

if __name__ == "__main__":
    run_preprocess()