import os
import json
import glob
import pandas as pd
import re
from pathlib import Path

mapping_file = r'C:\Users\User\Project\ASD\BG\ID_Mapping.csv'

def clean_id(raw_id):
    """跟 HM.py 一模一樣的 ID 清理邏輯"""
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

def main_process():
    path_input = input("Enter Game Folder Path: ").strip()
    game_root = Path(path_input)
    data_dir = game_root / "Data"         
    output_dir = game_root / "Features" 

    if not data_dir.exists():
        print(f"Error: Folder not found in {game_root}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    id_info_map = level_mapping(mapping_file)
    final_summary = {}

    print("Processing GameResult files...")
    id_dirs = [d for d in data_dir.iterdir() if d.is_dir()]

    for id_dir in id_dirs:
        gf_list = glob.glob(str(id_dir / "*_GameResult.json"))
        if not gf_list: 
            continue
        
        for json_file in gf_list:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    rec_content = json.load(f)
                    game_list = next((rec_content[k] for k in rec_content if "gameresult" in k.lower()), None)
                
                if not game_list:
                    print(f"  [Warning] File {os.path.basename(json_file)} does not contain GameResult field")
                    continue
                
                for e in game_list:
                    subject_id = e.get("DataID") or e.get("UserID") or id_dir.name
                    subject_id = str(subject_id).strip()

                    if not subject_id:
                        continue
                
                    if subject_id.lower().startswith("asdpico"):
                        continue
                        
                    if "numOfRuby" in e or "numOfCoin" in e or "numOfHeart" in e:
                        cleaned_subject_id = clean_id(subject_id)
                        final_summary[cleaned_subject_id] = {
                            "ID": cleaned_subject_id,  
                            "numOfRuby": e.get("numOfRuby", 0),
                            "numOfCoin": e.get("numOfCoin", 0),
                            "numOfHeart": e.get("numOfHeart", 0)
                        }
                            
            except Exception as e:
                print(f"  [Error] File {os.path.basename(json_file)} Error: {e}")
            
    results = list(final_summary.values())
    
    if results:
        df_final = pd.DataFrame(results).groupby(['ID']).first().reset_index()
        
        if id_info_map:
            df_final['No.'] = df_final['ID'].map(lambda x: id_info_map.get(x, (None, None))[0])
            df_final['Level'] = df_final['ID'].map(lambda x: id_info_map.get(x, (None, None))[1])
            
            fixed_cols = ['No.', 'Level', 'ID']
            other_cols = [c for c in df_final.columns if c not in fixed_cols]
            df_final = df_final[fixed_cols + other_cols]
            
            df_lv1 = df_final[df_final['Level'] == 'Lv1'].sort_values(['No.'])
            df_lv2 = df_final[df_final['Level'] == 'Lv2'].sort_values(['No.'])
            
            output_xlsx = output_dir / "GameResult.xlsx"
            with pd.ExcelWriter(output_xlsx) as writer:
                df_lv1.to_excel(writer, sheet_name='Level 1', index=False)
                df_lv2.to_excel(writer, sheet_name='Level 2', index=False)
                
            print(f"Success: {output_xlsx}")
    else:
        print("No valid data found to save.")

if __name__ == "__main__":
    main_process()