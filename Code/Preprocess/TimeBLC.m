function TimeBLC(raw_chData, ref_chData, fs, x, y, savePath, ID, eventStr, chNames, cfg)
    numSamples = size(raw_chData, 2);
    t = (0:numSamples-1)*(1/fs);
    ref_t = (0:size(ref_chData, 2)-1)*(1/fs);
    % Baseline Correction
    bl_mask = (ref_t >= x & ref_t <= y);
    bl_mean = mean(ref_chData(:, bl_mask), 2);
    chData_blc = raw_chData - bl_mean; 
    % Lowpass Filter
    fOrder = 5; 
    minLen = 3 * fOrder;
    
    if numSamples > minLen
        [b, a] = butter(fOrder, 48 / (fs/2), 'low');
        chData_filt = filtfilt(b, a, chData_blc')';
    else
        chData_filt = chData_blc; 
        warning('%s (%d samples)', eventStr, numSamples);
    end
    % Save JSON
    if ~exist(savePath, 'dir'), mkdir(savePath); end
    rawStartStr = cfg.EEGDataClass(1).Timestamp;
    startTime = datetime(rawStartStr, 'InputFormat', 'yyyy-MM-dd''T''HH:mm:ss.SSSSSSSXXX', 'TimeZone', '+08:00');

    newEEGData = struct(); 

    for s = 1:numSamples
        currentTime = startTime + seconds((s-1)/fs);
        newEEGData(s).Timestamp = char(datetime(currentTime, 'Format', 'yyyy-MM-dd''T''HH:mm:ss.SSSSSSSXXX'));
        newEEGData(s).DataID = ID;
        for c = 1:size(raw_chData, 1)
            chLabel = chNames{c};
            newEEGData(s).(chLabel) = sprintf('%.13f', chData_filt(c, s));
        end
    end
    outputCfg = cfg; 
    outputCfg.EEGDataClass = newEEGData;
    jsonOut = fullfile(savePath, sprintf('%s_%s.json', ID, eventStr));
    fid = fopen(jsonOut, 'w', 'n', 'UTF-8');
    fprintf(fid, '%s', jsonencode(outputCfg, 'PrettyPrint', true));
    fclose(fid);
    
    % Save Figure
    for c = 1:size(raw_chData, 1)
        chLabel = chNames{c};
        hFig = figure('Visible', 'off', 'Units', 'normalized', 'Position', [0.1 0.1 0.8 0.4]);
        plot(t, chData_filt(c, :), 'Color', [0.1 0.4 0.7]);
        title(sprintf('%s - %s %s', ID, eventStr, chLabel), 'Interpreter', 'none');
        grid on; ylabel('Amplitude (µV)'); xlabel('Time (s)');
        drawnow;
        fileBase = fullfile(savePath, chLabel);
        exportgraphics(hFig, [fileBase '.png'], 'Resolution', 200);
        % savefig(hFig, [fileBase '.fig']); 
        close(hFig);
    end
end