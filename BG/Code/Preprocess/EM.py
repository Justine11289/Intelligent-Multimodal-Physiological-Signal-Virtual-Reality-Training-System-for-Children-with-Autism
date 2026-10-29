import json
import pandas as pd
import numpy as np
from JsonProcess import JsonProcess

class EMProcessor:
    def __init__(self):
        """
        Initialize the EMProcessor.
        """
        self.jp = JsonProcess()

    def is_valid_position(self, pos):
        """
        Check if the eye position coordinates are valid (not 0,0,0).
        """
        if isinstance(pos, dict):
            is_origin = (pos.get('x') == 0 and pos.get('y') == 0 and pos.get('z') == 0)
            return not is_origin
        return False

    def process(self, file_path):
        """
        Main processing workflow: 
        Read -> Filter -> STD Check -> (Average or Select Best) -> Keep ONLY Eye_X/Y -> Return.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            em_list = data.get("PicoLeftRightEyeData", [])
            if not em_list:
                return []

            df = pd.DataFrame(em_list)
            
            # 1. Filtering signal loss (0,0,0)
            df = df[df['LeftEyePositionGuide'].apply(self.is_valid_position)]
            df = df[df['RightEyePositionGuide'].apply(self.is_valid_position)]
            
            # 2. Extract raw coordinates
            for eye in ['Left', 'Right']:
                col_name = f'{eye}EyePositionGuide'
                df[f'{eye}_X'] = df[col_name].apply(lambda d: d.get('x'))
                df[f'{eye}_Y'] = df[col_name].apply(lambda d: d.get('y'))
                df[f'{eye}EyeOpenness'] = df[f'{eye}EyeOpenness'].astype(float)

            # 3. Calculate STD for consistency check
            l_std_x, r_std_x = df["Left_X"].std(), df["Right_X"].std()
            l_std_y, r_std_y = df["Left_Y"].std(), df["Right_Y"].std()

            def get_ratio(s1, s2):
                if s1 == 0 or s2 == 0 or np.isnan(s1) or np.isnan(s2):
                    return 1.0
                return max(s1, s2) / min(s1, s2)

            ratio_x = get_ratio(l_std_x, r_std_x)
            ratio_y = get_ratio(l_std_y, r_std_y)

            # 4. Selection Logic
            # Base columns to always keep
            keep_base = ['Timestamp', 'LeftEyeOpenness', 'RightEyeOpenness']
            
            # Case 1: Both eyes are consistent (Ratio < 3x) -> Use Average
            if ratio_x < 3.0 and ratio_y < 3.0:
                df['Eye_X'] = (df['Left_X'] + df['Right_X']) / 2
                df['Eye_Y'] = (df['Left_Y'] + df['Right_Y']) / 2
            
            # Case 2: High discrepancy -> Keep the eye with smaller STD
            else:
                # Compare combined STD of X and Y to pick the 'more stable' eye
                l_total_std = l_std_x + l_std_y
                r_total_std = r_std_x + r_std_y
                
                if l_total_std <= r_total_std:
                    print(f"  [Warning] High discrepancy in {file_path}. Keeping LEFT eye (smaller STD).")
                    df['Eye_X'] = df['Left_X']
                    df['Eye_Y'] = df['Left_Y']
                else:
                    print(f"  [Warning] High discrepancy in {file_path}. Keeping RIGHT eye (smaller STD).")
                    df['Eye_X'] = df['Right_X']
                    df['Eye_Y'] = df['Right_Y']

            # Final step: Only keep averaged/selected coordinates
            final_df = df[keep_base + ['Eye_X', 'Eye_Y']]

            # Return list of dicts for Event.py
            return final_df.to_dict(orient='records')

        except Exception as e:
            print(f"Error in EM processing: {e}")
            return []

# Instance for direct invocation
_processor = EMProcessor()

def process(file_path):
    """
    External interface called by parallel scripts.
    """
    return _processor.process(file_path)