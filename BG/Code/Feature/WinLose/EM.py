import pandas as pd
import numpy as np
import json
import re
from pathlib import Path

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

def calculate_em_metrics(df):
    metrics = {}
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
    
    metrics['X_mean'] = df['Eye_X'].mean()
    metrics['Y_mean'] = df['Eye_Y'].mean()
    metrics['X_std'] = df['Eye_X'].std()
    metrics['Y_std'] = df['Eye_Y'].std()
    
    dx = df['Eye_X'].diff()
    dy = df['Eye_Y'].diff()
    step_lengths = np.sqrt(dx**2 + dy**2)
    
    metrics['total_length'] = step_lengths.sum()
    metrics['max_step_length'] = step_lengths.max()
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
    events_dir = game_root / "WinLose" # 已修正指向 WinLose
    output_dir = game_root / "Features"
    
    if not events_dir.exists():
        print(f"Error: Folder not found in {events_dir}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    print("Processing EM files...")
    
    for file_path in events_dir.rglob("*.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            name_parts = file_path.stem.split('_')
            final_user_id = clean_id(name_parts[0])
            event_name = file_path.parent.name # Win 或 Lose

            row = {'ID': final_user_id, 'Event': event_name}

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
        df_final = pd.DataFrame(results)
        output_xlsx = output_dir / "EM_Features_Level2.xlsx"
        df_final.to_excel(output_xlsx, sheet_name='Level 2', index=False)
        print(f"Success: {output_xlsx}")
    else:
        print("No valid EM data found.")

if __name__ == "__main__":
    main()