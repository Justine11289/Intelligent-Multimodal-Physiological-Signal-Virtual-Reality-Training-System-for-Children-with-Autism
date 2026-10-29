import os
import re
import json
import glob
from datetime import datetime, timedelta

BASE_DIR = r"C:\Users\User\Project\ASD\BG"
DATA_ROOT = os.path.join(BASE_DIR, "Data")
PREPROCESS_ROOT = os.path.join(BASE_DIR, "Preprocess")
EVENTS_ROOT = os.path.join(BASE_DIR, BASE_DIR, "Reward_Event", "Rewards")

for path in [DATA_ROOT, PREPROCESS_ROOT, EVENTS_ROOT]:
    if not os.path.exists(path):
        os.makedirs(path)
        print(f"Created missing directory: {path}")

def parse_to_seconds(ts):
    if not ts or not isinstance(ts, str): return None
    try:
        clean_ts = ts.replace('T', ' ').split('+')[0].strip()
        if '.' in clean_ts:
            base, frac = clean_ts.split('.')
            clean_ts = f"{base}.{frac[:6]}"
            return datetime.strptime(clean_ts, '%Y-%m-%d %H:%M:%S.%f')
        return datetime.strptime(clean_ts, '%Y-%m-%d %H:%M:%S')
    except Exception:
        return None

def extract_segments(game_list):
    event_label_map = {
        "GetRuby": "Neutral",
        "GetHeart": "Social",
        "UserGetFiveCoins": "Monetary",
        "UserGetrFiveCoins": "Monetary",
        "HostSayUserGetFiveCoins": "Wanting"
    }
    
    # 用來存每個類別的最後一次事件
    last_events = {}
    
    for e in game_list:
        re_name = e.get("GameRecordName", "")
        # 去除前綴
        name = re.sub(r'^[Ll][Vv]?\d+_?', '', re_name)
        ts = parse_to_seconds(e.get("Timestamp"))
        
        # 篩選條件：有名稱、有時間、名稱包含 "get"
        if name and ts and "get" in name.lower():
            # 取得映射後的標籤
            label = event_label_map.get(name, name)
            
            # 直接存入字典，若該類別重複出現，新的 ts 會覆蓋舊的
            # 這樣就保證了每個標籤只會留下一份「最後一次」的紀錄
            last_events[label] = {
                "label": label, 
                "t_s": ts, 
                "t_e": ts
            }

    return list(last_events.values())

def main_process():
    raw_dirs = [d for d in os.listdir(DATA_ROOT) if os.path.isdir(os.path.join(DATA_ROOT, d))]

    mapping = {
        "HM": ("Pre", "_HM.json", "JointTrackingData"),
        "EEG": ("Pre", "_EEG.json", "EEGDataClass"),
        "EM": ("Pre", "_EM.json", "PicoLeftRightEyeData"),
        "Focus": ("Data", "_EyeFocusData.json", "EyeFocusData"),
    }

    for dir_name in raw_dirs:
        clean_id = re.sub(r'\s*\(.*?\)', '', dir_name).strip()

        gf_list = glob.glob(os.path.join(DATA_ROOT, dir_name, "*_GameRecordData.json"))
        if not gf_list: 
            print(f"[Skip] {clean_id} -> Missing *_GameRecordData.json (Physical folder: {dir_name})")
            continue
            
        print(f"Processing ID: {clean_id}")
        
        try:
            with open(gf_list[0], 'r', encoding='utf-8') as f:
                rec_content = json.load(f)
                game_list = next((rec_content[k] for k in rec_content if "gamerecord" in k.lower()), None)
            if not game_list: 
                print(f"[Skip] {clean_id} -> Key containing 'gamerecord' not found in JSON schema")
                continue
                
            segments = extract_segments(game_list)
            
            if not segments:
                print(f"[Skip] {clean_id} -> No valid event clips containing 'get' keyword found")
                continue
            
            for mode, (src_type, pattern, key) in mapping.items():
                if src_type == "Pre":
                    input_file = os.path.join(PREPROCESS_ROOT, clean_id, f"{clean_id}{pattern}")
                else:
                    ff_list = glob.glob(os.path.join(DATA_ROOT, dir_name, f"*{pattern}"))
                    input_file = ff_list[0] if ff_list else ""

                if not input_file or not os.path.exists(input_file): 
                    print(f"[Error] {mode} file not found. Skipped modality. Expected path: {input_file}")
                    continue
                
                try:
                    with open(input_file, 'r', encoding='utf-8') as f:
                        content = json.load(f)
                        sensor_raw = next((content[k] for k in content if key.lower() in k.lower().replace(" ", "")), None)
                    if not sensor_raw: 
                        print(f"[Error] Target key '{key}' not found in {mode} JSON data structure. Skipped.")
                        continue
                        
                    proc_sensor = [(parse_to_seconds(d.get("Timestamp")), d) for d in sensor_raw]
                    for seg in segments:
                        event_folder = os.path.join(EVENTS_ROOT, clean_id, seg['label'])
                        os.makedirs(event_folder, exist_ok=True)
                        t_s_buf = seg["t_s"] - timedelta(seconds=2)
                        t_e_buf = seg["t_e"] + timedelta(seconds=3)
                        
                        cropped = [item for ts, item in proc_sensor if ts and t_s_buf <= ts <= t_e_buf]

                        if cropped:
                            file_name = f"{clean_id}_{mode}_{seg['label']}.json"
                            save_path = os.path.join(event_folder, file_name)
                            with open(save_path, 'w', encoding='utf-8') as f:
                                json.dump({key: cropped}, f, indent=4)
                    
                    print(f"[Success] Completed cropping data for: {mode}")

                except Exception as sensor_err:
                    print(f"[Error] Exception occurred while parsing {mode} file: {sensor_err}")
                        
        except Exception as e:
            print(f"[Fatal Error] Unexpected execution breakdown on ID {clean_id}: {e}")
    
if __name__ == "__main__":
    main_process()