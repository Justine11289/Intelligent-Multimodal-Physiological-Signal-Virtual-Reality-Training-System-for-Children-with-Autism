import pandas as pd
import json
import re
from pathlib import Path

def clean_id(raw_id):
    if not isinstance(raw_id, str):
        raw_id = str(raw_id)
    cleaned = re.sub(r'[\(\[\{].*?[\)\]\}]', '', raw_id)
    return cleaned.replace('(', '').replace(')', '').strip()

def calculate_hm_metrics(df):
    metrics = {}
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
    
    for axis in ['Roll', 'Pitch', 'Yaw']:
        metrics[f'{axis.lower()}_range'] = df[axis].max() - df[axis].min()
        metrics[f'{axis.lower()}_std'] = df[axis].std()
        
    for pos in ['pos_X', 'pos_Y', 'pos_Z']:
        metrics[f'{pos.lower()}_range'] = df[pos].max() - df[pos].min()
        metrics[f'{pos.lower()}_std'] = df[pos].std()    
    return metrics

def main():
    path_input = input("Enter Game Folder Path: ").strip()
    game_root = Path(path_input)
    events_dir = game_root / "WinLose" # 已修正指向 WinLose
    output_dir = game_root / "Features"

    if not events_dir.exists():
        print(f"Error: Folder not found in {events_dir}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    results = []

    print("Processing HM files...")
    for file_path in events_dir.rglob("*.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if 'JointTrackingData' in data:
                df = pd.DataFrame(data['JointTrackingData'])
                
                name_parts = file_path.stem.split('_')
                final_ID = clean_id(name_parts[0])
                event_name = file_path.parent.name
                
                row = {
                    'ID': final_ID,
                    'Event': event_name
                }
                
                row.update(calculate_hm_metrics(df))
                results.append(row)
                
        except Exception as e:
            print(f"Error processing {file_path.name}: {e}")

    if results:
        df_final = pd.DataFrame(results)
        output_xlsx = output_dir / "HM_Features_Level2.xlsx"
        df_final.to_excel(output_xlsx, sheet_name='Level 2', index=False)
        print(f"Success: {output_xlsx}")
    else:
        print("No HM data files found.")

if __name__ == "__main__":
    main()