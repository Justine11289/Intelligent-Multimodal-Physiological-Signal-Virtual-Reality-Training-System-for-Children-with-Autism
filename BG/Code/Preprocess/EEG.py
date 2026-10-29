import json
import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt

class EEGProcessor:
    def __init__(self, fs=200.0):
        """
        Initialize the EEG processor.
        :param fs: Sampling frequency, set to 200.0 Hz based on project requirements.
        """
        self.fs = fs

    def butterworth_filter(self, data):
        """
        Apply a 5th-order Butterworth bandpass filter.
        Preserves frequencies between 0.1Hz and 58Hz.
        """
        nyq = 0.5 * self.fs  # Nyquist Frequency

        low = 0.1 / nyq
        high = 58 / nyq
        
        # Create a 5th-order Butterworth bandpass filter
        # Using N=5 (5th order), btype='bandpass' handles both low-cut and high-cut
        b, a = butter(N=5, Wn=[low, high], btype='bandpass', analog=False)
        
        # Ensure coefficients are float64 to maintain calculation precision
        b, a = np.float64(b), np.float64(a)
        
        # Use filtfilt for forward-backward filtering to achieve zero-phase distortion
        filtered_data = filtfilt(b, a, data)
        
        return filtered_data

    def process(self, file_path):
        """
        Main processing workflow: Load JSON -> Apply Filter -> Return List of Dicts for Event.py
        :param file_path: Path to the input JSON file.
        :return: List of dictionaries containing filtered EEG data.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            eeg_list = data.get("EEGDataClass", [])
            if not eeg_list:
                return []

            # Convert to DataFrame for vectorized processing
            df = pd.DataFrame(eeg_list)
            
            # Process EEG channels 1 through 4
            channels = ['ch1', 'ch2', 'ch3', 'ch4']
            for ch in channels:
                if ch in df.columns:
                    # Convert string values to float for signal processing
                    raw_signal = df[ch].astype(float).values
                    
                    # Apply the 0.1Hz ~ 58Hz bandpass filter
                    filtered_signal = self.butterworth_filter(raw_signal)
                    
                    # Format float results back to strings with high precision 
                    # (13 decimal places) to match the original data format
                    df[ch] = [f"{v:.13f}" for v in filtered_signal]

            # Return as a list of dictionaries for compatibility with Event.py cropping logic
            return df.to_dict(orient='records')

        except Exception as e:
            print(f"Error occurred during EEG processing: {e}")
            return []

# Create a singleton instance for direct invocation by Event.py
_processor = EEGProcessor(fs=200.0)

def process(file_path):
    """
    External interface called by Event.py
    """
    return _processor.process(file_path)