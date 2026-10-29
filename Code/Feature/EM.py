import pandas as pd
import numpy as np
import json
import re
import os
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns

mapping_file = r'C:\Users\User\Project\ASD\BG\ID_Mapping.csv'
# 主熱圖輸出根目錄
BASE_HEATMAP_DIR = Path(r'C:\Users\User\Project\ASD\BG\Heatmap')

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

def draw_heatmaps(df_eye, user_id, event_name, base_dir):
    """
    依據 ID 分資料夾再依事件分資料夾，並將 KDE 與 Hist2D 放入
    """
    df_eye['Eye_X'] = pd.to_numeric(df_eye['Eye_X'], errors='coerce')
    df_eye['Eye_Y'] = pd.to_numeric(df_eye['Eye_Y'], errors='coerce')
    df_eye = df_eye.dropna(subset=['Eye_X', 'Eye_Y'])
    
    # 資料點太少則直接跳過
    if len(df_eye) < 3:
        return

    # 【核心修改】動態產生指定結構的資料夾路徑：Heatmap / ID / event_name
    target_folder = base_dir / user_id / event_name
    target_folder.mkdir(parents=True, exist_ok=True)

    # 檢查並處理零變異數（避免 KDE 噴 UserWarning）
    is_singular = (df_eye['Eye_X'].std() == 0 or df_eye['Eye_Y'].std() == 0)
    df_plot = df_eye.copy()
    if is_singular:
        df_plot['Eye_X'] += np.random.normal(0, 1e-6, size=len(df_plot))
        df_plot['Eye_Y'] += np.random.normal(0, 1e-6, size=len(df_plot))

    fig1, ax1 = plt.subplots(figsize=(8, 6))
    try:
        sns.kdeplot(
            data=df_plot, 
            x='Eye_X', 
            y='Eye_Y', 
            fill=True, 
            cmap='rocket_r', 
            thresh=0, 
            levels=100, 
            warn_singular=False,
            ax=ax1
        )
        ax1.set_title(f'{user_id} {event_name}', fontsize=12, pad=10)
        ax1.set_xlabel('Norm_X')
        ax1.set_ylabel('Norm_Y')
        ax1.set_xlim(0, 1)
        ax1.set_ylim(0, 1)
        ax1.invert_yaxis()
        plt.tight_layout()
        fig1.savefig(target_folder / "KDE.png", dpi=200)
    except Exception as e:
        print(f"  [KDE Skipped] {user_id}_{event_name} failed: {e}")
    finally:
        plt.close(fig1)

    fig2, ax2 = plt.subplots(figsize=(8, 6))
    try:
        counts, xedges, yedges, im = ax2.hist2d(
            df_eye['Eye_X'], 
            df_eye['Eye_Y'], 
            bins=25, 
            cmap='viridis', 
            range=[[0, 1], [0, 1]]
        )
        cbar = fig2.colorbar(im, ax=ax2)
        cbar.set_label('Gaze Count')
        
        ax2.set_title(f'{user_id} {event_name}', fontsize=12, pad=10)
        ax2.set_xlabel('NormX')
        ax2.set_ylabel('NormY')
        ax2.invert_yaxis()
        plt.tight_layout()
        fig2.savefig(target_folder / "Hist2D.png", dpi=200)
    except Exception as e:
        print(f"  [Hist2D Skipped] {user_id}_{event_name} failed: {e}")
    finally:
        plt.close(fig2)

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

    print(f"Processing EM files and organizing heatmaps in {BASE_HEATMAP_DIR}...")
    for file_path in events_dir.rglob("*.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            name_parts = file_path.stem.split('_')
            final_user_id = clean_id(name_parts[0])
            event_name = name_parts[-1]

            row = {'ID': final_user_id, 'event_name': event_name}

            if 'PicoLeftRightEyeData' in data:
                df = pd.DataFrame(data['PicoLeftRightEyeData'])
                row.update(calculate_em_metrics(df))
                results.append(row)
            
                draw_heatmaps(df, final_user_id, event_name, BASE_HEATMAP_DIR)

            elif 'EyeFocusData' in data:
                row.update(calculate_focus_times(data['EyeFocusData']))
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
            output_xlsx = output_dir / "EM_Features.xlsx"
            with pd.ExcelWriter(output_xlsx) as writer:
                df_lv1.to_excel(writer, sheet_name='Level 1', index=False)
                df_lv2.to_excel(writer, sheet_name='Level 2', index=False)
            print(f"Success! Features saved to: {output_dir / 'EM_Features.xlsx'}")
            print(f"Success! Structured heatmaps exported to: {BASE_HEATMAP_DIR}")
    else:
        print("No valid EM data found.")

if __name__ == "__main__":
    main()