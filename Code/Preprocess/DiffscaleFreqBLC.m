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
        % Wavelet
        [mag_evt, ~, ~] = Wavelet(detrend(raw_chData(c, :)), fs, fMin, fMax, '', ID, eventStr, chLabel, myBands, false);
        [mag_ref, ~, ~] = Wavelet(detrend(ref_chData(c, :)), fs, fMin, fMax, '', ID, 'Ref', chLabel, myBands, false);
        
        bl_mask = ( (0:size(ref_chData, 2)-1)/fs >= x & (0:size(ref_chData, 2)-1)/fs <= y );

        hFig = figure('Visible', 'off', 'Units', 'normalized', 'Position', [0.1 0.05 0.6 0.9]);
        sgtitle(sprintf('%s - %s %s', ID, eventStr, chLabel), 'Interpreter', 'none');
        
        for b = 1: numBands
            bName = bandNames{b};
            f_range = myBands.(bName);
            f_idx = find(f_evt >= f_range(1) & f_evt <= f_range(2));
            % BLC
            corrected_matrix = mag_evt(f_idx, :) - mean(mag_ref(f_idx, bl_mask), 'all');
            all_blc(f_idx, :, c) = corrected_matrix;
            band_series = mean(corrected_matrix, 1);
            fieldName = sprintf('%s_%s', chLabel, bName);
            for n = 1:numTimeSteps
                newEEGData(n).(fieldName) = num2str(band_series(n), '%.10f');
            end

            % Save Figure
            subplot(numBands, 1, numBands - b + 1); 
            imagesc(t, f_evt(f_idx), corrected_matrix); 
            set(gca, 'YDir', 'normal');
            absMax = max(abs(corrected_matrix(:)));
            clim([-absMax, absMax]); 
            colormap('jet');
            ylabel(bName, 'FontWeight', 'bold'); ylim(f_range);
            if b > 1, set(gca, 'XTickLabel', []); end
            hcb = colorbar; title(hcb, '$\mu V^2/Hz$', 'Interpreter', 'latex', 'FontSize', 8);
        end
        xlabel('Time (s)');
        exportgraphics(hFig, fullfile(savePath, [chLabel '.png']), 'Resolution', 300);
        close(hFig);
    end
    % Save JSON
    finalStruct = struct('EEGDataClass', newEEGData);
    jsonFileName = fullfile(savePath, [ID '_' eventStr '.json']);
    
    jsonData = jsonencode(finalStruct, 'PrettyPrint', true);
    fid = fopen(jsonFileName, 'w');
    if fid ~= -1
        fprintf(fid, '%s', jsonData);
        fclose(fid);
    end
end