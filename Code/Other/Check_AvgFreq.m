%% 1. 路徑設定
mappingFile = 'C:\Users\User\Project\ASD\BG\ID_Mapping.csv'; 
baseDir = 'C:\Users\User\Project\ASD\BG\FreqDomain (Diff Scale)'; 
outputBase = 'C:\Users\User\Project\ASD\BG\Level_Average'; 
chNames = {'FC3', 'FCz', 'Pz', 'Oz'}; 
myBands = {'Delta', 'Theta', 'Alpha', 'Beta', 'Gamma'};
levels = {'Lv1', 'Lv2'}; 

timeStart = -2; timeEnd = 3;

idTable = readtable(mappingFile, 'VariableNamingRule', 'preserve'); 

%% 2. 【核心修改】動態掃描所有受試者資料夾，自動找出所有事件名稱
fprintf('正在自動掃描資料夾以獲取所有事件類型...\n');
allSubDirs = dir(baseDir);
allSubDirs = allSubDirs([allSubDirs.isdir] & ~startsWith({allSubDirs.name}, '.'));

eventSet = {}; % 用來儲存所有發現的事件名稱
for i = 1:length(allSubDirs)
    subId = allSubDirs(i).name;
    eventDirs = dir(fullfile(baseDir, subId));
    % 只留資料夾，且排除 '.' 與 '..'
    eventDirs = eventDirs([eventDirs.isdir] & ~startsWith({eventDirs.name}, '.'));
    if ~isempty(eventDirs)
        eventSet = [eventSet; {eventDirs.name}'];
    end
end
uniqueEvents = unique(eventSet); % 去除重複，得到所有不重複的事件清單
fprintf('共偵測到 %d 個事件類型：\n', length(uniqueEvents));
disp(uniqueEvents);

%% 3. 處理流程
for e = 1:length(uniqueEvents)
    eventStr = uniqueEvents{e};
    fprintf('\n======= 正在分析事件: %s =======\n', eventStr);

    for L = 1:length(levels)
        currentLevelField = levels{L};
        savePath = fullfile(outputBase, currentLevelField, eventStr); 
        
        rawIDs = idTable.(currentLevelField);
        targetIDs = string(rawIDs(~isnan(rawIDs))); 
        
        % 用於存儲該 Level 平均後的 JSON 結構 (每次事件/Level 重新初始化)
        levelAvgStruct = struct();
        hasValidDataForLevel = false; % 標記該 Level 是否真的有成功讀到資料

        for c = 1:length(chNames)
            chLabel = chNames{c};
            groupMatrix = []; validCount = 0;

            for i = 1:length(targetIDs)
                id = targetIDs{i};
                fileName = fullfile(baseDir, id, eventStr, [id '_' eventStr '.json']);
                
                if exist(fileName, 'file')
                    fid = fopen(fileName, 'r');
                    jsonData = jsondecode(char(fread(fid, inf)'));
                    fclose(fid);
                    validCount = validCount + 1;
                    
                    for b = 1:length(myBands)
                        bName = myBands{b};
                        fieldName = sprintf('%s_%s', chLabel, bName);
                        
                        % 檢查欄位是否存在，避免有些事件缺少特定欄位噴錯
                        if ~isfield(jsonData.EEGDataClass, fieldName)
                            continue; 
                        end
                        
                        rawSeries = arrayfun(@(x) str2double(x.(fieldName)), jsonData.EEGDataClass);
                        rawSeries = rawSeries(:)'; 
                        
                        if validCount == 1 && b == 1
                            numTargetSteps = length(rawSeries);
                            groupMatrix = zeros(length(myBands), numTargetSteps, length(targetIDs));
                            t_target = linspace(timeStart, timeEnd, numTargetSteps);
                        end
                        
                        % 長度不一則插值對齊
                        if length(rawSeries) ~= numTargetSteps
                            t_old = linspace(timeStart, timeEnd, length(rawSeries));
                            alignedSeries = interp1(t_old, rawSeries, t_target, 'linear', 'extrap');
                        else
                            alignedSeries = rawSeries;
                        end
                        groupMatrix(b, :, validCount) = alignedSeries;
                    end
                end
            end
            
            if validCount == 0, continue; end
            hasValidDataForLevel = true; % 代表這個 Level 至少有一個 Channel 有資料
            
            % --- 計算群體平均 (Grand Average) ---
            avgData = mean(groupMatrix(:, :, 1:validCount), 3);
            
            % --- 將平均後的數據填入 JSON 結構 ---
            for n = 1:numTargetSteps
                levelAvgStruct(n).Time_s = t_target(n);
                for b = 1:length(myBands)
                    bName = myBands{b};
                    fieldName = sprintf('%s_%s', chLabel, bName);
                    levelAvgStruct(n).(fieldName) = num2str(avgData(b, n), '%.10f');
                end
            end

            % --- 繪圖 (保持獨立規尺) ---
            if ~exist(savePath, 'dir'), mkdir(savePath); end % 有資料才建立資料夾
            hFig = figure('Visible', 'off', 'Units', 'normalized', 'Position', [0.1 0.02 0.6 0.95]);
            sgtitle(sprintf('%s Average: %s - %s', currentLevelField, eventStr, chLabel), 'Interpreter', 'none');
            for b = 1:length(myBands)
                bName = myBands{b};
                subplot(length(myBands), 1, length(myBands) - b + 1);
                imagesc(t_target, 1, avgData(b, :));
                set(gca, 'YTick', []); 
                absMax = max(abs(avgData(b, :)));
                if absMax == 0, absMax = 1; end % 避免全為 0 時 clim 報錯
                clim([-absMax, absMax]); 
                colormap('jet');
                ylabel(bName, 'FontWeight', 'bold');
                xlabel('Time (s)'); 
                xline(0, '--k', 'LineWidth', 1.5);
                colorbar;
            end
            exportgraphics(hFig, fullfile(savePath, [chLabel '_GroupAvg.png']), 'Resolution', 300);
            close(hFig);
        end
        
        % --- 儲存該 Level 的平均 JSON 檔案 ---
        if hasValidDataForLevel && ~isempty(fieldnames(levelAvgStruct))
            if ~exist(savePath, 'dir'), mkdir(savePath); end
            jsonOutput = struct('LevelAverageData', levelAvgStruct);
            % 安全的檔名處理（更換掉不能當作檔名的特殊符號，如果有子的話）
            safeEventStr = regexprep(eventStr, '[^\w\-_]', '_');
            fid = fopen(fullfile(savePath, [currentLevelField '_' safeEventStr '_Average.json']), 'w');
            fprintf(fid, '%s', jsonencode(jsonOutput, 'PrettyPrint', true));
            fclose(fid);
        end
    end
end
fprintf('所有事件的群體分析與 JSON 產出完成！\n');