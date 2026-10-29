import json
import pandas as pd
import numpy as np
from JsonProcess import JsonProcess

class HMProcessor:
    def __init__(self):
        """
        Initialize the HMProcessor with regex patterns consistent with head_cal.py.
        """
        self.jp = JsonProcess(
            vector2Regex = r"x:|y:|,z:.*", 
            vector3Regex = r"x:|y:|z:", 
            vector4Regex = r"x:|y:|z:|w:"
        )

    def quaternion_to_euler(self, w, x, y, z):
        """
        Convert Quaternions to Euler Angles (Roll, Pitch, Yaw) to observe rotation trends.
        """
        ysqr = y * y

        # Roll (X-axis rotation)
        t0 = +2.0 * (w * x + y * z)
        t1 = +1.0 - 2.0 * (x * x + ysqr)
        roll = np.degrees(np.arctan2(t0, t1))

        # Pitch (Y-axis rotation)
        t2 = +2.0 * (w * y - z * x)
        t2 = np.clip(t2, -1.0, 1.0)
        pitch = np.degrees(np.arcsin(t2))

        # Yaw (Z-axis rotation)
        t3 = +2.0 * (w * z + x * y)
        t4 = +1.0 - 2.0 * (ysqr + z * z)
        yaw = np.degrees(np.arctan2(t3, t4))
        
        return roll, pitch, yaw

    def clean_joint_data(self, df):
        """
        Perform data cleaning: Extract position (pos) and quaternion (qua) vectors.
        """
        # Ensure Timestamp is preserved
        clean_df = df[["Timestamp"]].copy()

        # Split Quaternions (Vector4) and Positions (Vector3)
        clean_qua = self.jp.splitToVector4(df['qua'])
        clean_pos = self.jp.splitToVector3(df['pos'])

        # Concatenate basic data
        clean_df = pd.concat([clean_df, clean_qua, clean_pos], axis=1)

        # Add Euler Angle columns (Roll, Pitch, Yaw)
        euler_angles = clean_df.apply(
            lambda r: self.quaternion_to_euler(r['qua_W'], r['qua_X'], r['qua_Y'], r['qua_Z']), 
            axis=1, result_type='expand'
        )
        euler_angles.columns = ['Roll', 'Pitch', 'Yaw']
        
        return pd.concat([clean_df, euler_angles], axis=1)

    def process(self, file_path):
        """
        Main processing function: Read -> Clean & Parse Vectors -> Return data list.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                jsonData = json.load(f)
            
            # Retrieve the original list and convert to DataFrame
            raw_list = jsonData.get("JointTrackingData", [])
            if not raw_list:
                return []
                
            df = pd.DataFrame(raw_list)
            
            # Perform preprocessing (Cleaning and coordinate/angle parsing)
            processed_df = self.clean_joint_data(df)
            
            # Return data in dictionary format for Event.py to perform time cropping
            return processed_df.to_dict(orient='records')

        except Exception as e:
            print(f"Error in HM.py preprocessing: {e}")
            return []

# Create an instance for Event.py to call
_processor = HMProcessor()

def process(file_path):
    """
    External interface for processing Joint Tracking Data.
    """
    return _processor.process(file_path)