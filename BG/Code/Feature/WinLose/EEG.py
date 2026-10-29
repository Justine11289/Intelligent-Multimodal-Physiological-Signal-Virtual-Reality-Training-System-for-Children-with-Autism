import pandas as pd
import numpy as np
import json
import re
from pathlib import Path

channels = ['FC3', 'FCz', 'Pz', 'Oz']
bands = ['Delta', 'Theta', 'Alpha', 'Beta', 'Gamma']

def clean_id(raw_id):
    if not isinstance(raw_id, str):
        raw_id = str(raw_id)
    cleaned = re.sub(r'[\(\[\{].*?[\)\]\}]', '', raw_id)
    return cleaned.replace('(', '').replace(')', '').strip()

def calculate_time_domain(df):
    metrics = {}
    df.columns = [str(c).strip() for c in df.columns]
    if 'Timestamp' not in df.columns:
        return metrics
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
    start_time = df['Timestamp'].min()
    df['Rel_Sec'] = (df['Timestamp'] - start_time).dt.total_seconds()
    for ch_key in channels:
        series = pd.to_numeric(df[ch_key], errors='coerce').dropna()
        if not series.empty:
            max_idx = series.idxmax()
            min_idx = series.idxmin()
            metrics[f'{ch_key}_max_val'] = series[max_idx]
            metrics[f'{ch_key}_max_time'] = df.loc[max_idx, 'Rel_Sec']
            metrics[f'{ch_key}_min_val'] = series[min_idx]
            metrics[f'{ch_key}_min_time'] = df.loc[min_idx, 'Rel_Sec']
    return metrics

def calculate_freq_domain(df):
    metrics = {}
    for ch in channels:
        for b in bands:
            target_key = f"{ch}_{b}"
            series = pd.to_numeric(df[target_key], errors='coerce').dropna()
            if not series.empty:
                metrics[f'{ch}_{b}_power'] = series.mean()
    return metrics

def main():
    path_input = input("Enter Game Folder Path: ").strip()
    game_root = Path(path_input)
    
    td_path = game_root / "TimeDomain"
    fd_path = game_root / "FreqDomain"
    output_dir = game_root / "Features"

    output_dir.mkdir(parents=True, exist_ok=True)
    results = []

    if td_path.exists():
        print("Processing Time Domain files...")
        for file_path in td_path.rglob("*.json"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                final_user_id = clean_id(file_path.parent.parent.name)
                event_name = file_path.parent.name

                if 'EEGDataClass' in data:
                    df = pd.DataFrame(data['EEGDataClass'])
                    row = {'ID': final_user_id, 'event_name': event_name}
                    row.update(calculate_time_domain(df))
                    results.append(row)
                    
            except Exception as e:
                print(f"Error processing {file_path.name}: {e}")

    if fd_path.exists():
        print("Processing Frequency Domain files...")
        for file_path in fd_path.rglob("*.json"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                final_user_id = clean_id(file_path.parent.parent.name)
                event_name = file_path.parent.name

                if 'EEGDataClass' in data:
                    df = pd.DataFrame(data['EEGDataClass'])
                    row = {'ID': final_user_id, 'event_name': event_name}
                    row.update(calculate_freq_domain(df))
                    results.append(row)
            except Exception as e:
                print(f"Error processing {file_path.name}: {e}")

    if results:
        df_final = pd.DataFrame(results)
        df_final = df_final.groupby(['ID', 'event_name']).first().reset_index()
        
        # 直接輸出 Level 2 結果，不需 Mapping
        output_xlsx = output_dir / "EEG_Features_Level2.xlsx"
        df_final.to_excel(output_xlsx, sheet_name='Level 2', index=False)
        print(f"Success: {output_xlsx}")
    else:
        print("Error: No valid data processed.")

if __name__ == "__main__":
    main()