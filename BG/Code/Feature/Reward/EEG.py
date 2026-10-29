import pandas as pd
import numpy as np
import json
import re
from pathlib import Path

channels = ['FC3', 'FCz', 'Pz', 'Oz']
bands = ['Delta', 'Theta', 'Alpha', 'Beta', 'Gamma']
mapping_file = r'C:\Users\User\Project\ASD\BG\ID_Mapping.csv'

def clean_id(raw_id):
    if not isinstance(raw_id, str):
        raw_id = str(raw_id)
    cleaned = re.sub(r'[\(\[\{].*?[\)\]\}]', '', raw_id)
    return cleaned.replace('(', '').replace(')', '').strip()

def level_mapping(mapping_file_path):
    mapping_df = pd.read_csv(mapping_file_path)
    id_to_info = {}
    for _, row in mapping_df.iterrows():
        no_val = row['No.']
        lv1_id = clean_id(str(int(row['Lv1']))) if 'Lv1' in row and pd.notna(row['Lv1']) else None
        lv2_id = clean_id(str(int(row['Lv2']))) if 'Lv2' in row and pd.notna(row['Lv2']) else None
        if lv1_id: id_to_info[lv1_id] = (no_val, 'Lv1')
        if lv2_id: id_to_info[lv2_id] = (no_val, 'Lv2')
    return id_to_info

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
    id_info_map = level_mapping(mapping_file)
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
        
        if id_info_map:
            df_final['No.'] = df_final['ID'].map(lambda x: id_info_map.get(x, (None, None))[0])
            df_final['Level'] = df_final['ID'].map(lambda x: id_info_map.get(x, (None, None))[1])
            
            fixed_cols = ['No.', 'Level', 'ID', 'event_name']
            feature_cols = []
            channels = ['FC3', 'FCz', 'Pz', 'Oz']
            bands = ['Delta', 'Theta', 'Alpha', 'Beta', 'Gamma']
            
            for ch in channels:
                feature_cols.append(f'{ch}_intensity')
                for b in bands:
                    feature_cols.append(f'{ch}_{b}_power')
            
            ordered_cols = fixed_cols + [c for c in feature_cols if c in df_final.columns]
            other_cols = [c for c in df_final.columns if c not in ordered_cols]
            df_final = df_final[ordered_cols + other_cols]
            
            df_lv1 = df_final[df_final['Level'] == 'Lv1'].sort_values(['No.', 'event_name'])
            df_lv2 = df_final[df_final['Level'] == 'Lv2'].sort_values(['No.', 'event_name'])
            
            output_xlsx = output_dir / "EEG_Features.xlsx"
            with pd.ExcelWriter(output_xlsx) as writer:
                df_lv1.to_excel(writer, sheet_name='Level 1', index=False)
                df_lv2.to_excel(writer, sheet_name='Level 2', index=False)
                
            print(f"Success: {output_xlsx}")

    else:
        print("Error: No valid data processed. Please check the input files and structure.")

if __name__ == "__main__":
    main()