clear; clc; close all;
% Data Path
projectRoot = 'C:\Users\User\Project\ASD\BG';
eventBasePath = fullfile(projectRoot, 'RPS_Event//WinLose'); % After Segmentation
processBasePath = fullfile(projectRoot, 'Preprocess'); % After Butterworth Filter
timeDomainPath = fullfile(projectRoot, 'RPS_Event//TimeDomain');
freqDomainPath = fullfile(projectRoot, 'RPS_Event//FreqDomain');
if ~exist(timeDomainPath, 'dir'), mkdir(timeDomainPath); end
if ~exist(freqDomainPath, 'dir'), mkdir(freqDomainPath); end

chNames = {'FC3', 'FCz', 'Pz', 'Oz'};
fs = 200; 
x = 0.0; % Baseline Start (0s)
y = 10.0; % Baseline End (10s)
myBands = struct('Delta', [0.5 4], 'Theta', [4 8], 'Alpha', [8 13], 'Beta', [13 30], 'Gamma', [30 45]);

idList = dir(eventBasePath);
idList = idList([idList.isdir] & ~ismember({idList.name}, {'.', '..'}));
for i = 1:length(idList)
    ID = idList(i).name;
    % Fetch All Game Data
    processIDPath = fullfile(processBasePath, ID);
    refFiles = dir(fullfile(processIDPath, '**', sprintf('%s_EEG.json', ID)));
    if isempty(refFiles), continue; end
    refCfg = jsondecode(fileread(fullfile(refFiles(1).folder, refFiles(1).name)));
    if iscell(refCfg.EEGDataClass)
        refDataStruct = [refCfg.EEGDataClass{:}]; 
    else
        refDataStruct = refCfg.EEGDataClass;
    end
    ref_chData = [str2double({refDataStruct.ch1}); str2double({refDataStruct.ch2}); ...
                  str2double({refDataStruct.ch3}); str2double({refDataStruct.ch4})];
    % Fetch Event Data
    eventIDPath = fullfile(eventBasePath, ID);
    subList = dir(eventIDPath);
    subList = subList([subList.isdir] & ~ismember({subList.name}, {'.', '..'}));
    
    for k = 1:length(subList)
        jsonFiles = dir(fullfile(eventIDPath, subList(k).name, sprintf('%s_EEG_*.json', ID)));
        for j = 1:length(jsonFiles)
            filePath = fullfile(jsonFiles(j).folder, jsonFiles(j).name);
            [~, namePart, ~] = fileparts(jsonFiles(j).name);
            eventStr = erase(namePart, [ID '_EEG_']);
            
            try
                cfg = jsondecode(fileread(filePath));
                if iscell(cfg.EEGDataClass)
                    tempData = [cfg.EEGDataClass{:}]; 
                else
                    tempData = cfg.EEGDataClass;
                end
                
                raw_chData = [str2double({tempData.ch1}); ...
                              str2double({tempData.ch2}); ...
                              str2double({tempData.ch3}); ...
                              str2double({tempData.ch4})];

                % 1. Time Domain
                savePathTime = fullfile(timeDomainPath, ID, eventStr);
                TimeBLC(raw_chData, ref_chData, fs, x, y, savePathTime, ID, eventStr, chNames, cfg);

                % 2. Frequency Domain
                savePathFreq = fullfile(freqDomainPath, ID, eventStr);
                FreqBLC(raw_chData, ref_chData, fs, x, y, savePathFreq, ID, eventStr, chNames,cfg);
                
                fprintf('  [SUCCESS] %s - %s\n', ID, eventStr);
            catch ME
                fprintf('  [ERROR] %s - %s: %s\n', ID, jsonFiles(j).name, ME.message);
            end
        end
    end
end