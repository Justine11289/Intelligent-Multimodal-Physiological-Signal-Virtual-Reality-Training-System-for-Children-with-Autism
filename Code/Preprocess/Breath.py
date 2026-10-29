import json
import numpy as np
import pandas as pd
from scipy.signal import cheby2, filtfilt

class BreathProcessor:
    def __init__(self, fs=200.0):
        """
        Initialize the Respiration Processor.
        :param fs: Sampling frequency, assumed to be 200Hz to match EEG settings.
        """
        self.fs = fs

    def breath_filter(self, data):
        """
        Apply filtration to the respiration signal.
        Respiration signals are very low frequency; typically 0.05Hz ~ 1.0Hz is retained.
        """
        # Use a Low-pass filter to remove high-frequency noise (e.g., body movement, electronic interference).
        # Set cutoff frequency to 1.0Hz -> Wn = 1.0 / (200/2) = 0.01.
        b, a = cheby2(N=4, rs=20, Wn=0.01, btype='low', analog=False)
        b, a = np.float64(b), np.float64(a)
        
        # Apply forward-backward filtering to ensure zero phase distortion.
        filtered_data = filtfilt(b, a, data)
        return filtered_data

    def process(self, file_path):
        """
        Main processing workflow: Read -> Filter -> Return List of Dicts for Event.py.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Retrieve original respiration data list (Assuming Key is "BreathData").
            breath_list = data.get("BreathData", [])
            if not breath_list:
                return []

            df = pd.DataFrame(breath_list)
            
            # Identify the respiration value column (e.g., 'value' or 'respiration').
            # Modify 'target_col' based on your specific JSON key, such as 'raw_value'.
            target_col = 'value' 
            if target_col in df.columns:
                # Convert signal to float for processing.
                raw_signal = df[target_col].astype(float).values
                # Execute filtering.
                filtered_signal = self.breath_filter(raw_signal)
                # Update values and retain high-precision string format.
                df[target_col] = [f"{v:.13f}" for v in filtered_signal]

            # Return as a list of dictionaries for compatibility with Event.py cropping.
            return df.to_dict(orient='records')

        except Exception as e:
            print(f"Error occurred during Breath processing: {e}")
            return []

# Create an instance for invocation by Event.py
_processor = BreathProcessor(fs=200.0)

def process(file_path):
    """
    External interface called by Event.py.
    """
    return _processor.process(file_path)