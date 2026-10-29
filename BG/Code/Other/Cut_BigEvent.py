import os
import re
import json
import glob
from datetime import datetime, timedelta

BASE_DIR = os.getcwd() 
DATA_ROOT = os.path.join(BASE_DIR, "Data")
PREPROCESS_ROOT = os.path.join(BASE_DIR, "Preprocess")
EVENTS_ROOT = os.path.join(BASE_DIR, "Events")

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
    events = []
    for e in game_list:
        re_name = e.get("GameRecordName", "")
        name = re.sub(r'^[Ll][Vv]?\d+_?', '', re_name)
        ts = parse_to_seconds(e.get("Timestamp"))
        if name and ts:
            events.append({"name": name, "ts": ts})

    def find_event_info(keywords):
        for i, ev in enumerate(events):
            if any(k.lower() in ev["name"].lower() for k in keywords):
                return i, ev["ts"]
        return None, None
    
    segments = []

    # 1. UserAnswerColor1
    # s1_idx, s1_ts = find_event_info(["AnswerFistColor_Start", "AnswerFirstColor_Start"])
    # e1_idx, e1_ts = find_event_info(["AnswerFistColor_Finish", "AnswerFirstColor_Finish"])
    # if s1_ts and e1_ts:
    #     final_e1 = events[e1_idx + 1]["ts"] if e1_idx + 1 < len(events) else e1_ts
    #     segments.append({"label": "UserAnswerColor1", "t_s": s1_ts, "t_e": final_e1})

    # # 2. UserAnswerColor2
    # s2_idx, s2_ts = find_event_info(["AnswerColor2", "AnswerColor_2"])
    # e2_idx, e2_ts = find_event_info(["SameColor2_Finish", "SameRound2_Finish", "SameRond2_Finish"])
    # if s2_ts and e2_ts:
    #     final_e2 = events[e2_idx + 1]["ts"] if e2_idx + 1 < len(events) else e2_ts
    #     segments.append({"label": "UserAnswerColor2", "t_s": s2_ts, "t_e": final_e2})

    # 3. Build
    s3_idx, s3_ts = find_event_info(["StartToBuild"])
    e3_idx, e3_ts = find_event_info(["BuildFinish", "EndTask"])

    if s3_idx is not None and e3_idx is not None:
        final_e3 = events[e3_idx + 1]["ts"] if e3_idx + 1 < len(events) else e3_ts
        segments.append({"label": "Build_Total", "t_s": s3_ts, "t_e": final_e3})
        for i in range(s3_idx, e3_idx + 1):
            sub_ev = events[i]
            segments.append({
                "label": f"{sub_ev['name']}", 
                "t_s": sub_ev["ts"], 
                "t_e": sub_ev["ts"]
            })

    return segments

def main_process():
    raw_dirs = [d for d in os.listdir(DATA_ROOT) if os.path.isdir(os.path.join(DATA_ROOT, d))]
    id_dirs = [d for d in raw_dirs if "(EEG)" not in d.upper() and "(EEG ERROR)" not in d.upper()]

    mapping = {
        "HM": ("Pre", "_HM.json", "JointTrackingData"),
        "EEG": ("Pre", "_EEG.json", "EEGDataClass"),
        "EM": ("Pre", "_EM.json", "PicoLeftRightEyeData"),
        "Focus": ("Data", "_EyeFocusData.json", "EyeFocusData"),
    }

    for id_dir in id_dirs:
        gf_list = glob.glob(os.path.join(DATA_ROOT, id_dir, "*_GameRecordData.json"))
        if not gf_list: continue
        print(f"ID: {id_dir}")
        
        try:
            with open(gf_list[0], 'r', encoding='utf-8') as f:
                rec_content = json.load(f)
                game_list = next((rec_content[k] for k in rec_content if "gamerecord" in k.lower()), None)
            
            if not game_list: continue
            segments = extract_segments(game_list)
            
            for mode, (src_type, pattern, key) in mapping.items():
                if src_type == "Pre":
                    input_file = os.path.join(PREPROCESS_ROOT, id_dir, f"{id_dir}{pattern}")
                else:
                    ff_list = glob.glob(os.path.join(DATA_ROOT, id_dir, f"*{pattern}"))
                    input_file = ff_list[0] if ff_list else ""
                
                if not input_file or not os.path.exists(input_file): continue
                
                with open(input_file, 'r', encoding='utf-8') as f:
                    content = json.load(f)
                    sensor_raw = next((content[k] for k in content if key.lower() in k.lower().replace(" ", "")), None)
                
                if not sensor_raw: continue
                proc_sensor = [(parse_to_seconds(d.get("Timestamp")), d) for d in sensor_raw]

                for seg in segments:

                    event_folder = os.path.join(EVENTS_ROOT, id_dir, seg['label'])
                    os.makedirs(event_folder, exist_ok=True)

                    t_s_buf = seg["t_s"] - timedelta(seconds=2)
                    t_e_buf = seg["t_e"] + timedelta(seconds=3)
                    
                    cropped = [item for ts, item in proc_sensor if ts and t_s_buf <= ts <= t_e_buf]

                    if cropped:
                        file_name = f"{id_dir}_{mode}_{seg['label']}.json"
                        save_path = os.path.join(event_folder, file_name)
                        with open(save_path, 'w', encoding='utf-8') as f:
                            json.dump({key: cropped}, f, indent=4)
                        
        except Exception as e:
            print(f"    [Error] Processing {id_dir}: {e}")
    
if __name__ == "__main__":
    main_process()