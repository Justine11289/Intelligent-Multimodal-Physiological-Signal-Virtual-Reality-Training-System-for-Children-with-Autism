import os
import json
import glob
import re
from datetime import datetime, timedelta

def parse_timestamp(ts):
    if not isinstance(ts, str): return ts
    try:
        base = ts.split('+')[0]
        if '.' in base:
            t, m = base.split('.')
            base = f"{t}.{m[:6]}"
        return datetime.strptime(base, '%Y-%m-%dT%H:%M:%S.%f')
    except: return None

def safe_load_game_record(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)["GameRecordData"]
    except Exception:
        # 物理救治：嘗試抓取檔案中所有完整的 {"Timestamp":..., "GameRecordName":...} 區塊
        print(f"{os.path.basename(file_path)}損毀")
        valid_events = []
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            # 匹配 GameRecord 的特徵
            pattern = r'\{"Timestamp"\s*:\s*"[^"]+",\s*"GameRecordName"\s*:\s*"[^"]+"\}'
            matches = re.findall(pattern, content)
            for m in matches:
                try:
                    valid_events.append(json.loads(m))
                except: continue
        return valid_events

def main_process():
    root = input("請貼上資料夾路徑: ").strip().strip('"')
    id_dirs = [d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d))]
    
    # 使用第一個 ID 作為選單模板
    sample_gf = glob.glob(os.path.join(root, id_dirs[0], "*_GameRecordData.json"))[0]
    game_list = safe_load_game_record(sample_gf)
    
    if not game_list:
        print("錯誤：無法從第一個 ID 取得事件清單，請檢查檔案。")
        return

    kw = input("輸入關鍵字過濾事件: ")
    filtered = [r["GameRecordName"] for r in game_list if kw in r["GameRecordName"]]
    for i, n in enumerate(filtered): print(f"[{i}] {n}")
    
    s_idx = int(input("選擇開始事件編號: "))
    e_idx = int(input("選擇結束事件編號: "))
    s_name, e_name = filtered[s_idx], filtered[e_idx]
    
    custom_name = input("輸入存檔名字: ")
    
    mapping = {
        "HM": ("_JointTrackingData", "JointTrackingData"),
        "EEG": ("_EEGDataClass", "EEGDataClass"),
        "EM": ("_PicoLeftRightEyeData", "PicoLeftRightEyeData"),
        "Breath": ("_BreathData", "BreathData")
    }

    for id_dir in id_dirs:
        path = os.path.join(root, id_dir)
        gf_list = glob.glob(os.path.join(path, "*_GameRecordData.json"))
        if not gf_list: continue
        
        # 使用安全讀取函式
        cur_game = safe_load_game_record(gf_list[0])
        if not cur_game: continue
            
        t_s_raw = next((r["Timestamp"] for r in cur_game if r["GameRecordName"] == s_name), None)
        t_e_raw = next((r["Timestamp"] for r in cur_game if r["GameRecordName"] == e_name), None)
        
        if not t_s_raw or not t_e_raw:
            print(f">> [跳過] ID {id_dir}: 找不到指定事件名稱")
            continue
        
        # 變數名稱修正：統一使用 t_s, t_e
        t_s = parse_timestamp(t_s_raw) - timedelta(seconds=2)
        t_e = parse_timestamp(t_e_raw) + timedelta(seconds=3)

        for mode_suffix, (f_k, original_key) in mapping.items():
            t_files = glob.glob(os.path.join(path, f"*{f_k}.json"))
            if not t_files: continue
            
            try:
                with open(t_files[0], 'r', encoding='utf-8') as f:
                    all_d = json.load(f)[original_key]
                
                # 修正：這裡使用 t_e 而非 t_end
                cropped = [i for i in all_d if i.get("Timestamp") and t_s <= parse_timestamp(i["Timestamp"]) <= t_e]
                
                if mode_suffix == "HM": 
                    cropped = [c for c in cropped if "qua" in c]

                final_filename = f"{id_dir}_{mode_suffix}_{custom_name}.json"
                save_path = os.path.join(path, final_filename)
                
                with open(save_path, 'w', encoding='utf-8') as f:
                    json.dump({original_key: cropped}, f, ensure_ascii=False, indent=4)
            except Exception as e: 
                print(f"  [錯誤] {id_dir} {mode_suffix}: {e}")

        print(f"{id_dir}")

if __name__ == "__main__":
    main_process()