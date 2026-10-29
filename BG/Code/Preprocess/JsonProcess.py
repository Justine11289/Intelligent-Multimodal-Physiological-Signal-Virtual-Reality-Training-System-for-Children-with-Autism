import json
from pathlib import Path
import pandas as pd

class JsonProcess:
    """
    A class to process JSON data files, specifically designed to handle 
    Pico VR and EEG data formats and convert them into clean Pandas DataFrames.
    """
    def __init__(self, vector2Regex = r"X:|Y:|,Z:.*", vector3Regex = r"X:|Y:|Z:", vector4Regex = r"X:|Y:|Z:|W:") -> None:
        # Regex to remove common JSON formatting characters and extra spaces
        self.jsonRegex = r"[\{\}\' ]"
        # Regex patterns to strip labels from Vector strings (X:1.0, Y:2.0 -> 1.0, 2.0)
        self.vector2Regex = vector2Regex
        self.vector3Regex = vector3Regex
        self.vector4Regex = vector4Regex
        return

    def findDataPath(self, folder, dataName):
        """
        Searches recursively for a .json file ending with the specified dataName.
        """
        fd = Path(folder)
        if fd.exists():
            # rglob searches subdirectories; [0] picks the first match found
            dataPath = list(fd.rglob(f'*{dataName}.json'))[0]
        else:
            print(f"ERROR: folder {folder} not exist")
            dataPath = ""
        return dataPath

    def readJson(self, dataPath):
        """Opens and loads a JSON file into a Python dictionary."""
        jsonFile = open(dataPath, encoding="utf-8")
        jsonData = json.load(jsonFile)    
        jsonFile.close()
        return jsonData

    def getDataFrame(self, jsonData, dataListName):
        """
        Normalizes the dataListName to match specific keys in the JSON 
        and converts that specific list into a Pandas DataFrame.
        """
        a = "PicoLeftRightEyeData"
        b = "JointTrackingData"
        c = "EEGDataClass"
        
        # Case-insensitive check to map input name to the correct JSON key
        if a.lower() in dataListName.lower():
            dataListName = "PicoLeftRightEyeData"
        elif b.lower() in dataListName.lower():
            dataListName = "JointTrackingData"
        elif c.lower() in dataListName.lower():
            dataListName = "EEGDataClass"

        # Create DataFrame from the list associated with the key
        data = pd.DataFrame.from_dict(jsonData[dataListName])
        return data

    def readJsonDataFrame(self, data_folder, dataName):
        """Workflow: Find file path -> Read JSON -> Convert to DataFrame."""
        dataPath = self.findDataPath(data_folder, dataName)
        jsonData = self.readJson(dataPath)
        data = self.getDataFrame(jsonData, dataName)
        return data    

    def removeChar(self, seriesData, regex):
        """Helper to clean strings within a Pandas Series using regex."""
        seriesData = seriesData.astype("string")    
        seriesData = seriesData.str.replace(regex, "", regex=True)   
        return seriesData    

    def splitToVector2(self, vector2Series):
        """Cleans and splits a string series into two float columns (X, Y)."""
        vector2Series = self.removeChar(vector2Series, self.jsonRegex)
        vector2Series = self.removeChar(vector2Series, self.vector2Regex)
        df = vector2Series.str.split(",", expand=True)
        df.columns = [f"{vector2Series.name}_X", f"{vector2Series.name}_Y"]
        df = df.astype("float")
        return df

    def splitToVector3(self, vector3Series):
        """Cleans and splits a string series into three float columns (X, Y, Z)."""
        vector3Series = self.removeChar(vector3Series, self.jsonRegex)
        vector3Series = self.removeChar(vector3Series, self.vector3Regex)
        df = vector3Series.str.split(",", expand=True)
        df.columns = [f"{vector3Series.name}_X", f"{vector3Series.name}_Y", f"{vector3Series.name}_Z"]
        df = df.astype("float")
        return df

    def splitToVector4(self, vector4Series):
        """Cleans and splits a string series into four float columns (X, Y, Z, W)."""
        vector4Series = self.removeChar(vector4Series, self.jsonRegex)
        vector4Series = self.removeChar(vector4Series, self.vector4Regex)
        df = vector4Series.str.split(",", expand=True)
        df.columns = [f"{vector4Series.name}_X", f"{vector4Series.name}_Y", f"{vector4Series.name}_Z", f"{vector4Series.name}_W"]
        df = df.astype("float")
        return df

    def getStage(self, globalDataSeries):
        """
        Extracts the 'stage' name from a complex global data string.
        Example: Extracts 'Calibration' from '{_stage: Calibration, ...}'
        """
        # Clean basic JSON chars first
        globalDataSeries = self.removeChar(globalDataSeries, self.jsonRegex)
        # Use regex groups to isolate the stage value (alphabetic characters)
        cleanStageData = globalDataSeries.str.extract(r"(?P<drop>_stage:)(?P<stage>[A-Za-z]+)")
        # Remove the temporary 'drop' column used for matching
        cleanStageData.drop(["drop"], axis=1, inplace=True)
        return cleanStageData