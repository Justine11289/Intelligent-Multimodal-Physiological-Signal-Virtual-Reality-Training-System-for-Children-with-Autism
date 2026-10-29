import pandas as pd
import json
import re
from pathlib import Path
mapping_file = r'C:\Users\User\Project\ASD\BG\ID_Mapping.csv'

def clean_id(raw_id):
    """Removes brackets and their contents from the ID (e.g., '10020(1)' -> '10020')."""
    if not isinstance(raw_id, str):
        raw_id = str(raw_id)
    cleaned = re.sub(r'[\(\[\{].*?[\)\]\}]', '', raw_id)
    return cleaned.replace('(', '').replace(')', '').strip()

def level_mapping(mapping_file_path):
    mapping_df = pd.read_csv(mapping_file_path)
    id_to_info = {}
    for _, row in mapping_df.iterrows():
        no_val = row['No.']
        lv1_id = clean_id(row['Lv1'])
        lv2_id = clean_id(row['Lv2'])
        if lv1_id: id_to_info[lv1_id] = (no_val, 'Lv1')
        if lv2_id: id_to_info[lv2_id] = (no_val, 'Lv2')
    return id_to_info

def calculate_hm_metrics(df):
    """Calculates head movement features without the 'hm_' prefix."""
    metrics = {}
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
    
    # Rotation Features (Degrees)
    for axis in ['Roll', 'Pitch', 'Yaw']:
        metrics[f'{axis.lower()}_range'] = df[axis].max() - df[axis].min()
        metrics[f'{axis.lower()}_std'] = df[axis].std()
        
    # Positional Features (Spatial Movement)
    for pos in ['pos_X', 'pos_Y', 'pos_Z']:
        metrics[f'{pos.lower()}_range'] = df[pos].max() - df[pos].min()
        metrics[f'{pos.lower()}_std'] = df[pos].std()    
    return metrics

def main():
    path_input = input("Enter Game Folder Path: ").strip()
    game_root = Path(path_input)
    events_dir = game_root / "Rewards"
    output_dir = game_root / "Features"

    if not events_dir.exists():
        print(f"Error: Folder not found in {game_root}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    id_info_map = level_mapping(mapping_file)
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
                event_name = name_parts[-1]
                
                row = {
                    'ID': final_ID,
                    'event_name': event_name
                }
                
                row.update(calculate_hm_metrics(df))
                results.append(row)
                
        except Exception as e:
            print(f"Error processing {file_path.name}: {e}")

    if results:
        df_final = pd.DataFrame(results).groupby(['ID', 'event_name']).first().reset_index()
        if id_info_map:
            df_final['No.'] = df_final['ID'].map(lambda x: id_info_map.get(x, (None, None))[0])
            df_final['Level'] = df_final['ID'].map(lambda x: id_info_map.get(x, (None, None))[1])
            fixed_cols = ['No.', 'Level', 'ID', 'event_name']
            other_cols = [c for c in df_final.columns if c not in fixed_cols]
            df_final = df_final[fixed_cols + other_cols]
            df_lv1 = df_final[df_final['Level'] == 'Lv1'].sort_values(['No.', 'event_name'])
            df_lv2 = df_final[df_final['Level'] == 'Lv2'].sort_values(['No.', 'event_name'])
            output_xlsx = output_dir / "HM_Features.xlsx"
            with pd.ExcelWriter(output_xlsx) as writer:
                df_lv1.to_excel(writer, sheet_name='Level 1', index=False)
                df_lv2.to_excel(writer, sheet_name='Level 2', index=False)
            print(f"Success! Features saved to: {output_dir / 'HM_Features.xlsx'}")
    else:
        print("No HM data files found.")

if __name__ == "__main__":
    main()