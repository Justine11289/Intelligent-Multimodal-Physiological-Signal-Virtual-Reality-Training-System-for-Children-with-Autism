import json
import pandas as pd
import os

def sanitize_json_content(raw_bytes):
    """
    Cleans raw bytes by removing null characters and non-printable ASCII 
    to prevent 'Expecting value' errors during JSON parsing.
    """
    try:
        # Decode using utf-8-sig to handle potential BOM headers
        text = raw_bytes.decode('utf-8-sig', errors='ignore')
        # Remove Null bytes (\x00)
        text = text.replace('\x00', '')
        # Keep only printable ASCII characters (32-126) and standard whitespace
        clean_text = "".join(c for c in text if 31 < ord(c) < 127 or c in '\n\r\t')
        return clean_text.strip()
    except Exception as e:
        print(f"Sanitization Error: {e}")
        return ""

def validate_data_id(result_path, focus_path, game_prefix):
    """
    Processes a single ID pair and returns comparison data rows.
    """
    data_rows = []
    try:
        # 1. Read and Sanitize Result File
        with open(result_path, 'rb') as f:
            res_content = sanitize_json_content(f.read())
        if not res_content:
            return []
        result_json = json.loads(res_content)['EyeDataResult'][0]
        
        # 2. Read and Sanitize Focus File
        with open(focus_path, 'rb') as f:
            foc_content = sanitize_json_content(f.read())
        if not foc_content:
            return []
        focus_json = json.loads(foc_content)['EyeFocusData']
        
        data_id = result_json.get('DataID', 'Unknown')
        
        # 3. Calculate FocusTime from Focus Data
        df_focus = pd.DataFrame(focus_json)
        if df_focus.empty:
            return []

        df_focus['Timestamp'] = pd.to_datetime(df_focus['Timestamp'])
        df_focus = df_focus.sort_values('Timestamp')
        
        # Calculate duration as the difference between consecutive timestamps
        df_focus['Duration'] = df_focus['Timestamp'].diff().shift(-1).dt.total_seconds()
        df_focus['Duration'] = df_focus['Duration'].fillna(0)
        
        # Sum durations by object name
        calc_totals = df_focus.groupby('FocusName')['Duration'].sum()
        
        # 4. Mapping: FocusName (in FocusData) -> Key (in Result JSON)
        mapping = {
            'TeacherHead': 'FocusTime_TeacherHead',
            'XiaoXingHead': 'FocusTime_XiaoXingHead',
            'HostHead': 'FocusTime_HostHead',
            'YoyoHead': 'FocusTime_YoyoHead',
            'RedHead': 'FocusTime_RedHead',
            'GreenHead': 'FocusTime_GreenHead',
            'HatHead': 'FocusTime_HatHead',
            'XiaoMeiHead': 'FocusTime_XiaomeiHead',
            'XiaoHuaHead': 'FocusTime_XiaoHuaHead',
            'clock': 'FocusTime_Clock',
            'BookCase': 'FocusTime_BookCase',
            'WorldTime': 'FocusTime_World',
            'PigTime': 'FocusTime_Pig',
            'TruckTime': 'FocusTime_Truck',
            'RightBluePaper': 'FocusTime_RightBluePaper',
            'RightRedPaper': 'FocusTime_RightRedPaper',
            'LetfBluePaper': 'FocusTime_LetfBluePaper',
            'LetfGreenPaper': 'FocusTime_LetfGreenPaper',
            'Fan': 'FocusTime_Fan',
            'Balloon': 'FocusTime_Balloon',
            'NumberPoster': 'FocusTime_NumberPoster',
            'AlphabetPoster': 'FocusTime_AlphabetPoster',
            'ShapePoster': 'FocusTime_ShapePoster',
            'ColorPoster': 'FocusTime_ColorPoster',
            'AnimalPoster': 'FocusTime_AnimalPoster',
            'FruitPoster': 'FocusTime_FruitPoster'
        }
        
        for focus_name, result_key in mapping.items():
            if result_key in result_json:
                calc_val = calc_totals.get(focus_name, 0)
                actual_val = result_json.get(result_key, 0)
                
                data_rows.append({
                    'Game': game_prefix,
                    'ID': data_id,
                    'Object': focus_name,
                    'FocusTime': round(calc_val, 4),
                    'ResultTime': round(actual_val, 4),
                    'Diff': round(abs(calc_val - actual_val), 4)
                })
        
        return data_rows

    except Exception as e:
        print(f"Skipping {os.path.basename(result_path)} due to error: {e}")
        return []

# --- Main Configuration ---

# Root directory containing BG and CG folders
root_directory = r'C:\Users\User\Project\ASD'
target_groups = ['BG', 'CG']
all_results = []

# Output directory (the same directory where this script is saved)
output_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in locals() else os.getcwd()

print("Verification started...")

for group in target_groups:
    group_path = os.path.join(root_directory, group, 'Data')
    
    if not os.path.exists(group_path):
        print(f"Path not found: {group_path}")
        continue

    # Walk through all subdirectories (ID folders)
    for root, dirs, files in os.walk(group_path):
        # Identify Result files for the current group
        result_files = [f for f in files if f.endswith('_EyeDataResult.json') and f'_{group}_' in f]
        
        for r_file in result_files:
            # Derive FocusData filename from Result filename
            f_file = r_file.replace('EyeDataResult.json', 'EyeFocusData.json')
            
            res_full_path = os.path.join(root, r_file)
            foc_full_path = os.path.join(root, f_file)
            
            if os.path.exists(foc_full_path):
                # Process and validate
                rows = validate_data_id(res_full_path, foc_full_path, group)
                all_results.extend(rows)

# --- Save to Excel ---

if all_results:
    final_df = pd.DataFrame(all_results)
    # Define required column order
    column_order = ['Game', 'ID', 'Object', 'FocusTime', 'ResultTime', 'Diff']
    
    output_path = os.path.join(output_dir, 'Validation_Report.xlsx')
    final_df[column_order].to_excel(output_path, index=False)
    
    print("\n" + "="*50)
    print("Success! Verification Complete.")
    print(f"Report saved to: {output_path}")
    print(f"Total entries: {len(final_df)}")
    print("="*50)
else:
    print("\nNo data found. Please check your root_directory and file names.")