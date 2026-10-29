function FreqBLC(raw_chData, ref_chData, fs, x, y, savePath, ID, eventStr, chNames, cfg)
    if ~exist(savePath, 'dir'), mkdir(savePath); end
    fMin = 0.5; fMax = 45;
    myBands = struct('Delta', [0.5 4], 'Theta', [4 8], 'Alpha', [8 13], ...
                     'Beta', [13 30], 'Gamma', [30 45]);
    bandNames = fieldnames(myBands);
    numBands = length(bandNames);
    numChannels = size(raw_chData, 1);

    rawStartStr = cfg.EEGDataClass(1).Timestamp;
    startTime = datetime(rawStartStr, 'InputFormat', 'yyyy-MM-dd''T''HH:mm:ss.SSSSSSSXXX', 'TimeZone', '+08:00');

    [~, f_evt, t] = Wavelet(detrend(raw_chData(1, :)), fs, fMin, fMax, '', '', '', '', myBands, false);
    numTimeSteps = length(t);
    all_blc = zeros(length(f_evt), numTimeSteps, numChannels);
    newEEGData = struct();
    
    for n = 1:numTimeSteps
        currentTime = startTime + seconds(t(n));
        newEEGData(n).Timestamp = char(datetime(currentTime, 'Format', 'yyyy-MM-dd''T''HH:mm:ss.SSSSSSSXXX'));
        newEEGData(n).DataID = ID;
    end

    for c = 1:numChannels
        chLabel = chNames{c};
        [mag_evt_full, ~, ~] = Wavelet(detrend(raw_chData(c, :)), fs, fMin, fMax, '', ID, eventStr, chLabel, myBands, false);
        [mag_ref_full, ~, ~] = Wavelet(detrend(ref_chData(c, :)), fs, fMin, fMax, '', ID, 'Ref', chLabel, myBands, false);
        bl_mask = ( (0:size(ref_chData, 2)-1)/fs >= x & (0:size(ref_chData, 2)-1)/fs <= y );

        for b = 1:numBands
            bName = bandNames{b};
            f_range = myBands.(bName);
            f_idx = find(f_evt >= f_range(1) & f_evt <= f_range(2));
            
            corrected_matrix = mag_evt_full(f_idx, :) - mean(mag_ref_full(f_idx, bl_mask), 'all');
            all_blc(f_idx, :, c) = corrected_matrix;
            

            band_series = mean(corrected_matrix, 1);
            fieldName = sprintf('%s_%s', chLabel, bName);
            for n = 1:numTimeSteps
                newEEGData(n).(fieldName) = num2str(band_series(n), '%.10f');
            end
        end
        

        maxUnified = 0;
        for b = 1:numBands
            bName = bandNames{b};
            if strcmpi(bName, 'Delta'), continue; end
            
            f_range = myBands.(bName);
            f_idx = find(f_evt >= f_range(1) & f_evt <= f_range(2));
            currentBandMax = max(abs(all_blc(f_idx, :, c)), [], 'all');
            if currentBandMax > maxUnified, maxUnified = currentBandMax; end
        end
        if maxUnified == 0, maxUnified = 1; end

        hFigBands = figure('Visible', 'off', 'Units', 'normalized', 'Position', [0.1 0.05 0.6 0.9]);
        sgtitle(sprintf('%s - %s %s', ID, eventStr, chLabel), 'Interpreter', 'none');
        
        for b = 1: numBands
            bName = bandNames{b};
            f_range = myBands.(bName);
            f_idx = find(f_evt >= f_range(1) & f_evt <= f_range(2));
            
            subplot(numBands, 1, numBands - b + 1); 
            imagesc(t, f_evt(f_idx), all_blc(f_idx, :, c)); 
            set(gca, 'YDir', 'normal');
            
            if strcmpi(bName, 'Delta')
                absMaxDelta = max(abs(all_blc(f_idx, :, c)), [], 'all');
                clim([-absMaxDelta, absMaxDelta]);
            else
                clim([-maxUnified, maxUnified]); 
            end
            
            colormap('jet');
            ylabel(bName, 'FontWeight', 'bold');
            xlabel('Time (s)');
            colorbar;
        end
        
        
        exportgraphics(hFigBands, fullfile(savePath, [chLabel '_Bands.png']), 'Resolution', 300);
        close(hFigBands);


        % hFigFull = figure('Visible', 'off', 'Units', 'normalized', 'Position', [0.1 0.3 0.6 0.4]);
        % imagesc(t, f_evt, all_blc(:, :, c));
        % set(gca, 'YDir', 'normal');
        % clim([-maxUnified, maxUnified]); 
        % colormap('jet');
        % title(sprintf('%s - %s %s', ID, eventStr, chLabel), 'Interpreter', 'none');
        % xlabel('Time (s)'); ylabel('Frequency (Hz)');
        % hcb = colorbar; title(hcb, '$\mu V^2/Hz$', 'Interpreter', 'latex');
        % 
        % exportgraphics(hFigFull, fullfile(savePath, [chLabel '_Full.png']), 'Resolution', 300);
        % close(hFigFull);
    end


    finalStruct = struct('EEGDataClass', newEEGData);
    jsonFileName = fullfile(savePath, [ID '_' eventStr '.json']);
    fid = fopen(jsonFileName, 'w');
    if fid ~= -1
        fprintf(fid, '%s', jsonencode(finalStruct, 'PrettyPrint', true));
        fclose(fid);
    end
end