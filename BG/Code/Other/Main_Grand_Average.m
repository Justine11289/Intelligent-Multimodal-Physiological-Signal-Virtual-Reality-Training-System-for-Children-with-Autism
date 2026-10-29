clear; clc; close all;

% === Path Configuration ===
projectRoot = 'C:\Users\User\Project\ASD\TB';
eventBasePath = fullfile(projectRoot, 'Events');
processBasePath = fullfile(projectRoot, 'Preprocess'); 
grandAvgPath = fullfile(projectRoot, 'Average_Time');

% === Parameters ===
chNames = {'FC3', 'FCz', 'Pz', 'Oz'};
fs = 200; 

% Define two baseline standards (x, y in seconds from file start)
BL_A = [6.0, 10.0]; 
BL_B = [1.0, 10.0]; 

idList = dir(eventBasePath);
idList = idList([idList.isdir] & ~ismember({idList.name}, {'.', '..'}));

% Data Aggregator
aggregator = struct();

fprintf('Aggregating data across %d subjects (Start from 0s)...\n', length(idList));

for i = 1:length(idList)
    ID = idList(i).name;
    processIDPath = fullfile(processBasePath, ID);
    refFiles = dir(fullfile(processIDPath, '**', sprintf('%s_EEG.json', ID)));
    if isempty(refFiles), continue; end
    
    % Load Reference (Preprocess folder)
    refCfg = jsondecode(fileread(fullfile(refFiles(1).folder, refFiles(1).name)));
    ref_chData = [str2double({refCfg.EEGDataClass.ch1}); str2double({refCfg.EEGDataClass.ch2}); ...
                  str2double({refCfg.EEGDataClass.ch3}); str2double({refCfg.EEGDataClass.ch4})];
              
    eventIDPath = fullfile(eventBasePath, ID);
    subFolders = dir(eventIDPath);
    subFolders = subFolders([subFolders.isdir] & ~ismember({subFolders.name}, {'.', '..'}));
    
    for k = 1:length(subFolders)
        jsonFiles = dir(fullfile(eventIDPath, subFolders(k).name, sprintf('%s_EEG_*.json', ID)));
        for j = 1:length(jsonFiles)
            [~, namePart] = fileparts(jsonFiles(j).name);
            eventStr = erase(namePart, [ID '_EEG_']);
            
            if ~isfield(aggregator, eventStr), aggregator.(eventStr) = struct(); end
            
            try
                cfg = jsondecode(fileread(fullfile(jsonFiles(j).folder, jsonFiles(j).name)));
                raw_chData = [str2double({cfg.EEGDataClass.ch1}); str2double({cfg.EEGDataClass.ch2}); ...
                              str2double({cfg.EEGDataClass.ch3}); str2double({cfg.EEGDataClass.ch4})];

                % --- Process using Baseline A and B (Base then Norm) ---
                % No t_start passed here
                [dataA, t_evt] = TimeBLC_Simple(raw_chData, ref_chData, fs, BL_A(1), BL_A(2));
                [dataB, ~] = TimeBLC_Simple(raw_chData, ref_chData, fs, BL_B(1), BL_B(2));
                
                % Store the 0-based time axis for this event type
                if ~isfield(aggregator.(eventStr), 't')
                    aggregator.(eventStr).t = t_evt; 
                end
            
                for c = 1:4
                    ch = chNames{c};
                    if ~isfield(aggregator.(eventStr), ch)
                        aggregator.(eventStr).(ch).BL_A = [];
                        aggregator.(eventStr).(ch).BL_B = [];
                    end
                    % Stack subject data
                    aggregator.(eventStr).(ch).BL_A(end+1, :) = dataA(c, :);
                    aggregator.(eventStr).(ch).BL_B(end+1, :) = dataB(c, :);
                end
            catch
                % Skip processing errors
            end
        end
    end
    fprintf('  Processed ID: %s\n', ID);
end

% === Grand Average Plotting ===
if ~exist(grandAvgPath, 'dir'), mkdir(grandAvgPath); end
events = fieldnames(aggregator);

for e = 1:length(events)
    evt = events{e};
    current_t = aggregator.(evt).t; % Time axis starts at 0
    
    for c = 1:4
        ch = chNames{c};
        
        % Average across subjects (Dimension 1)
        meanA = mean(aggregator.(evt).(ch).BL_A, 1);
        meanB = mean(aggregator.(evt).(ch).BL_B, 1);
        
        hFig = figure('Visible', 'off', 'Units', 'normalized', 'Position', [0.1 0.1 0.7 0.4]);
        
        plot(current_t, meanA, 'Color', [0 0.45 0.74], 'LineWidth', 1.5, ...
            'DisplayName', sprintf('BL A [%.1fs to %.1fs]', BL_A(1), BL_A(2)));
        hold on;
        plot(current_t, meanB, 'Color', [0.85 0.33 0.1], 'LineWidth', 1.5, ...
            'DisplayName', sprintf('BL B [%.1fs to %.1fs]', BL_B(1), BL_B(2)));
        
        title(sprintf('%s - %s', evt, ch), 'Interpreter', 'none');
        xlabel('Time (s)'); ylabel('Amplitude (μV)');
        legend('Location', 'northeastoutside'); grid on;
        
        saveDir = fullfile(grandAvgPath, evt);
        if ~exist(saveDir, 'dir'), mkdir(saveDir); end
        exportgraphics(hFig, fullfile(saveDir, [ch '_TimeBLC.png']), 'Resolution', 200);
        close(hFig);
    end
end
fprintf('Success! Comparisons saved in: %s\n', grandAvgPath);