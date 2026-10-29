import pandas as pd
import numpy as np
import json
import re
import os
from pathlib import Path


mapping_file = r'C:\Users\User\Project\ASD\BG\ID_Mapping.csv'

TARGET_OBJECTS = [
    'TeacherHead', 'XiaoXingHead', 'HostHead', 'YoyoHead', 'RedHead', 'GreenHead', 
    'HatHead', 'XiaoMeiHead', 'XiaoHuaHead', 'clock', 'BookCase', 'WorldTime', 
    'PigTime', 'TruckTime', 'RightBluePaper', 'RightRedPaper', 'LetfBluePaper', 
    'LetfGreenPaper', 'Fan', 'Balloon', 'NumberPoster', 'AlphabetPoster', 
    'ShapePoster', 'ColorPoster', 'AnimalPoster', 'FruitPoster'
]

def clean_id(raw_id):
    if not isinstance(raw_id, str):
        raw_id = str(raw_id)
    cleaned = re.sub(r'[\(\[\{].*?[\)\]\}]', '', raw_id)
    return cleaned.replace('(', '').replace(')', '').strip()

def level_mapping(mapping_file_path):
    if not os.path.exists(mapping_file_path):
        print(f"Warning: Mapping file not found at {mapping_file_path}. Skipping ID mapping.")
        return {}
    mapping_df = pd.read_csv(mapping_file_path)
    id_to_info = {}
    for _, row in mapping_df.iterrows():
        no_val = row['No.']
        lv1_id = clean_id(row['Lv1'])
        lv2_id = clean_id(row['Lv2'])
        if lv1_id: id_to_info[lv1_id] = (no_val, 'Lv1')
        if lv2_id: id_to_info[lv2_id] = (no_val, 'Lv2')
    return id_to_info

def calculate_em_metrics(df):
    metrics = {}
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
    
    # Dispersion
    metrics['X_mean'] = df['Eye_X'].mean()
    metrics['Y_mean'] = df['Eye_Y'].mean()
    metrics['X_std'] = df['Eye_X'].std()
    metrics['Y_std'] = df['Eye_Y'].std()
    
    # Movement Length
    dx = df['Eye_X'].diff()
    dy = df['Eye_Y'].diff()
    step_lengths = np.sqrt(dx**2 + dy**2)
    
    metrics['total_length'] = step_lengths.sum()
    metrics['max_step_length'] = step_lengths.max()
    
    # Blink and Openness
    metrics['blink_count'] = ((df['LeftEyeOpenness'] < 0.1) & (df['LeftEyeOpenness'].shift(1) >= 0.1)).sum()
    metrics['avg_openness'] = (df['LeftEyeOpenness'].mean() + df['RightEyeOpenness'].mean()) / 2
    
    return metrics

def calculate_focus_times(focus_data_list):
    if not focus_data_list:
        return {}
    
    df_focus = pd.DataFrame(focus_data_list)
    if df_focus.empty:
        return {}

    df_focus['Timestamp'] = pd.to_datetime(df_focus['Timestamp'])
    df_focus = df_focus.sort_values('Timestamp')

    df_focus['Duration'] = df_focus['Timestamp'].diff().shift(-1).dt.total_seconds()
    df_focus['Duration'] = df_focus['Duration'].fillna(0)

    calc_totals = df_focus.groupby('FocusName')['Duration'].sum().to_dict()
    
    return {name: duration for name, duration in calc_totals.items() if name in TARGET_OBJECTS}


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
    print("Processing EM files...")
    for file_path in events_dir.rglob("*.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            name_parts = file_path.stem.split('_')
            final_user_id = clean_id(name_parts[0])
            Reward = name_parts[-1]

            row = {'ID': final_user_id, 'Reward': Reward}

            if 'PicoLeftRightEyeData' in data:
                df = pd.DataFrame(data['PicoLeftRightEyeData'])
                row.update(calculate_em_metrics(df))
                results.append(row)

            elif 'EyeFocusData' in data:
                row.update(calculate_focus_times(data['EyeFocusData']))
                results.append(row)
                
        except Exception as e:
            print(f"Error processing {file_path.name}: {e}")

    if results:
        df_final = pd.DataFrame(results).groupby(['ID', 'Reward']).first().reset_index()
        if id_info_map:
            df_final['No.'] = df_final['ID'].map(lambda x: id_info_map.get(x, (None, None))[0])
            df_final['Level'] = df_final['ID'].map(lambda x: id_info_map.get(x, (None, None))[1])
            fixed_cols = ['No.', 'Level', 'ID', 'Reward']
            other_cols = [c for c in df_final.columns if c not in fixed_cols]
            df_final = df_final[fixed_cols + other_cols]
            df_lv1 = df_final[df_final['Level'] == 'Lv1'].sort_values(['No.', 'Reward'])
            df_lv2 = df_final[df_final['Level'] == 'Lv2'].sort_values(['No.', 'Reward'])
            output_xlsx = output_dir / "EM_Features.xlsx"
            with pd.ExcelWriter(output_xlsx) as writer:
                df_lv1.to_excel(writer, sheet_name='Level 1', index=False)
                df_lv2.to_excel(writer, sheet_name='Level 2', index=False)
            print(f"Success: {output_dir / 'EM_Features.xlsx'}")
    else:
        print("No valid EM data found.")

if __name__ == "__main__":
    main()