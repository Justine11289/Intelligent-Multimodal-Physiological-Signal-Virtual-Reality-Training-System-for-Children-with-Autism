import os
import glob
import re
import json
from datetime import datetime, timedelta

class DataChecker:
    def parse_timestamp(self, text):
        """Parse ISO format timestamps, handling microseconds and timezones."""
        if not text: return None
        # Regex to find standard ISO timestamp patterns
        match = re.search(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?)', text)
        if not match: return None
        
        ts_str = match.group(1)
        if '.' in ts_str:
            base, frac = ts_str.split('.')
            ts_str = f"{base}.{frac[:6]}" # Truncate to 6 digits for microseconds
        else:
            ts_str = f"{ts_str}.000000"
            
        try:
            return datetime.strptime(ts_str, '%Y-%m-%dT%H:%M:%S.%f')
        except:
            return None

    def get_threshold(self, folder_path):
        """Define baseline: First event in GameRecord - 2 seconds."""
        record_files = glob.glob(os.path.join(folder_path, "*_GameRecordData.json"))
        if not record_files: return None
        try:
            with open(record_files[0], 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                first_ts = self.parse_timestamp(content)
                return first_ts - timedelta(seconds=2) if first_ts else None
        except:
            return None

    def extract_and_validate_record(self, chunk, data_key):
        """
        Core Mechanism: Bracket counting extraction + Content validity verification.
        Returns None (discards) if the object is corrupted or missing keys.
        """
        start_idx = chunk.find('{"Timestamp"')
        if start_idx == -1: return None
        
        # 1. Extract complete object using bracket counting
        count = 0
        obj_str = None
        for i in range(start_idx, len(chunk)):
            if chunk[i] == '{':
                count += 1
            elif chunk[i] == '}':
                count -= 1
                if count == 0:
                    obj_str = chunk[start_idx:i+1]
                    break
        
        if not obj_str: return None

        # 2. Validity Verification (JSON Format Check)
        try:
            temp_data = json.loads(obj_str)
            # Basic Check: Must contain a Timestamp
            if "Timestamp" not in temp_data:
                return None
            
            # Specific Check: If Joint data, must contain rotation data (qua)
            if data_key == "JointTrackingData" and "qua" not in temp_data:
                return None
                
            return obj_str.strip()
        except:
            # If json.loads fails (corrupted string), discard it
            return None

    def process_file(self, file_path, threshold_ts, data_key):
        """Checks format: skips if normal, reconstructs with validation if corrupted."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                json.load(f)
            print(f"  - [SKIP] Format OK: {os.path.basename(file_path)}")
            return
        except (json.JSONDecodeError, UnicodeDecodeError):
            print(f"  - [FIX] Corruption detected. Starting reconstruction & filtering: {os.path.basename(file_path)}")
            
            valid_points = []
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                # Split content into chunks based on Timestamp key
                chunks = re.split(r'(?=\{"Timestamp")', content)
                for chunk in chunks:
                    # Extract and validate; discard failed records
                    record = self.extract_and_validate_record(chunk, data_key)
                    if record:
                        ts = self.parse_timestamp(record)
                        if threshold_ts:
                            if ts and ts >= threshold_ts:
                                valid_points.append(record)
                        else:
                            valid_points.append(record)

            if not valid_points:
                print(f"    [!] Warning: No valid data remains after filtering. Aborting changes.")
                return

            # Rewrite file with valid points in standard JSON list format
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write('{"' + data_key + '" : [\n')
                for i, point in enumerate(valid_points):
                    f.write(point + (',\n' if i < len(valid_points)-1 else '\n'))
                f.write(']}')
            print(f"    [SUCCESS] Corrupted lines removed and standard format restored.")

    def run(self):
        print("--- Smart Physical Data Repair Tool (Validation & Discard Edition) ---")
        folder_path = input("Please paste the data directory path: ").strip().strip('"')
        
        # Mapping file suffixes to JSON root keys
        mapping = {
            "_JointTrackingData": "JointTrackingData",
            "_EEGDataClass": "EEGDataClass",
            "_BreathData": "BreathData",
            "_GameRecordData": "GameRecordData",
            "_PicoLeftRightEyeData": "PicoLeftRightEyeData",
            "_PicoCombinedEyeData": "PicoCombinedEyeData",
            "_Pico2DEyeData": "Pico2DEyeData",
            "_EyeFocusData": "EyeFocusData"
        }
        
        if not os.path.exists(folder_path):
            print("Path error. Please verify the directory.")
            return

        id_folders = [d for d in os.listdir(folder_path) if os.path.isdir(os.path.join(folder_path, d))]
        
        for id_dir in id_folders:
            current_path = os.path.join(folder_path, id_dir)
            print(f"\nScanning Subject ID: {id_dir}")
            threshold = self.get_threshold(current_path)
            
            for file_path in glob.glob(os.path.join(current_path, "*.json")):
                file_name = os.path.basename(file_path)
                data_key = next((v for k, v in mapping.items() if k in file_name), None)
                
                # Skip if file type is unknown or is the GameRecord file itself
                if not data_key or "_GameRecordData" in file_name: 
                    continue
                    
                self.process_file(file_path, threshold, data_key)

if __name__ == "__main__":
    DataChecker().run()