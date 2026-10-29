import os
import re
import glob
import json
import concurrent.futures
from pathlib import Path
import EEG, EM, HM

def process_single(id_dir, root_path, output_root, processors):
    clean_id = re.sub(r'\s*\(.*?\)', '', id_dir).strip()

    input_path = os.path.join(root_path, id_dir)
    output_path = os.path.join(output_root, clean_id) 
    os.makedirs(output_path, exist_ok=True)
    
    processed_any = False
    
    # Define tasks: (module, file_suffix, json_root_key)
    for mode, (module, file_key, json_key) in processors.items():
        t_files = glob.glob(os.path.join(input_path, f"*{file_key}.json"))
        if not t_files:
            continue
        
        target_file = t_files[0]
        try:
            processed_data = module.process(target_file)
            if processed_data:
                # Save using the clean ID instead of the bracketed folder name
                new_filename = f"{clean_id}_{mode}.json"
                save_path = os.path.join(output_path, new_filename)
                
                with open(save_path, 'w', encoding='utf-8') as f:
                    json.dump({json_key: processed_data}, f, ensure_ascii=False, indent=4)
                print(f"[SAVED] {clean_id} | Task: {mode} | File: {new_filename}")
                processed_any = True
        except Exception as e:
            print(f"[FAILED] {clean_id} | Task: {mode} | Error: {e}")
            processed_any = True

    if not processed_any:
        print(f"[FAILED] {clean_id} -> No matching EEG, EM, or HM files found in folder.")

def run_preprocess():
    root_path = r"C:\Users\User\Project\ASD\BG\Data"
    
    if not os.path.exists(root_path):
        print(f"Path error: Target directory does not exist -> {root_path}")
        return
        
    output_root = Path(root_path).parent / "Preprocess"
    
    processors = {
        "EEG": (EEG, "_EEGDataClass", "EEGDataClass"),               
        "EM": (EM, "_PicoLeftRightEyeData", "PicoLeftRightEyeData"), 
        "HM": (HM, "_JointTrackingData", "JointTrackingData")        
    }

    ignore_set = {"__pycache__", "code", "data", "preprocess", "rewards", "script", "scripts", ".git", ".idea"}
    
    id_folders = []
    for d in os.listdir(root_path):
        full_path = os.path.join(root_path, d)
        if (os.path.isdir(full_path) and 
            d.lower() not in ignore_set and 
            not d.endswith('.py')):
            id_folders.append(d)
    
    print(f"Starting parallel processing for {len(id_folders)} valid subject folders...")
    if not id_folders:
        print("No valid subject folders found. Exiting.")
        return

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = [
            executor.submit(process_single, id_dir, str(root_path), str(output_root), processors) 
            for id_dir in id_folders
        ]
        
        for future in concurrent.futures.as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print(f"Thread exception occurred: {e}")

    print("\nAll preprocessing tasks completed.")

if __name__ == "__main__":
    run_preprocess()