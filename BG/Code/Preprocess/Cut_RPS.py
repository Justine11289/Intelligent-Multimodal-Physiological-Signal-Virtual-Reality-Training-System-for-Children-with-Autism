import os
import re
import json
import glob
from datetime import datetime, timedelta

BASE_DIR = r"C:\Users\User\Project\ASD\BG"
DATA_ROOT = os.path.join(BASE_DIR, "Data")
PREPROCESS_ROOT = os.path.join(BASE_DIR, "Preprocess")
EVENTS_ROOT = os.path.join(BASE_DIR, "RPS_Event", "WinLose") # 修改根目錄結構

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

def extract_win_lose_segments(game_list):
    """
    萃取 Lv2 中的輸贏事件，並將標籤對應簡化為 Win 或 Lose
    """
    segments = []
    
    for e in game_list:
        re_name = e.get("GameRecordName", "")
        name = re.sub(r'^[Ll][Vv]?\d+_?', '', re_name)
        ts = parse_to_seconds(e.get("Timestamp"))
        
        if name and ts and "lv2" in re_name.lower():
            lower_name = name.lower()
            if "userwin" in lower_name or "userlose" in lower_name:
                # 將資料夾與命名統一簡化為 Win 或 Lose
                label = "Win" if "userwin" in lower_name else "Lose"
                
                segments.append({
                    "label": label, 
                    "t_s": ts, 
                    "t_e": ts
                })

    return segments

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
            continue
            
        print(f"Processing ID for Win/Lose Events: {clean_id}")
        
        try:
            with open(gf_list[0], 'r', encoding='utf-8') as f:
                rec_content = json.load(f)
                game_list = next((rec_content[k] for k in rec_content if "gamerecord" in k.lower()), None)
            if not game_list: 
                continue
                
            segments = extract_win_lose_segments(game_list)
            if not segments:
                continue
            
            for mode, (src_type, pattern, key) in mapping.items():
                if src_type == "Pre":
                    input_file = os.path.join(PREPROCESS_ROOT, clean_id, f"{clean_id}{pattern}")
                else:
                    ff_list = glob.glob(os.path.join(DATA_ROOT, dir_name, f"*{pattern}"))
                    input_file = ff_list[0] if ff_list else ""

                if not input_file or not os.path.exists(input_file): 
                    continue
                
                try:
                    with open(input_file, 'r', encoding='utf-8') as f:
                        content = json.load(f)
                        sensor_raw = next((content[k] for k in content if key.lower() in k.lower().replace(" ", "")), None)
                    if not sensor_raw: 
                        continue
                        
                    proc_sensor = [(parse_to_seconds(d.get("Timestamp")), d) for d in sensor_raw]
                    
                    for seg in segments:
                        # 建立簡化的資料夾結構，例如：Win 或 Lose
                        event_folder = os.path.join(EVENTS_ROOT, clean_id, seg['label'])
                        os.makedirs(event_folder, exist_ok=True)
                        
                        t_s_buf = seg["t_s"] - timedelta(seconds=2)
                        t_e_buf = seg["t_e"] + timedelta(seconds=3)
                        
                        cropped = [item for ts, item in proc_sensor if ts and t_s_buf <= ts <= t_e_buf]

                        if cropped:
                            # 產出如 9589_EEG_Lose.json 的乾淨檔名格式
                            file_name = f"{clean_id}_{mode}_{seg['label']}.json"
                            save_path = os.path.join(event_folder, file_name)
                            with open(save_path, 'w', encoding='utf-8') as f:
                                json.dump({key: cropped}, f, indent=4)
                    
                    print(f"[Success] Completed cropping for: {mode}")

                except Exception as sensor_err:
                    print(f"[Error] Parsing {mode} file error: {sensor_err}")
                        
        except Exception as e:
            print(f"[Fatal Error] ID {clean_id}: {e}")
    
if __name__ == "__main__":
    main_process()