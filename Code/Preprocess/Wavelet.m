function [psd, f_evt, t] = Wavelet(data, fs, fMin, fMax, savePath, ID, eventStr, chLabel, myBands, doPlot)
    fstep = 0.5; 
    f_evt = fMin:fstep:fMax; 
    psd = TF_Morlet(data, fs, fMin, fMax, fstep); 
    t = (0:length(data)-1) / fs; 

    if doPlot
        bandNames = fieldnames(myBands);
        numBands = length(bandNames);
        
        hFig = figure('Visible', 'off', 'Units', 'normalized', 'Position', [0.1 0.05 0.6 0.9]);
        sgtitle(sprintf('%s - %s %s', ID, eventStr, chLabel), 'Interpreter', 'none');

        for b = 1:numBands
            bName = bandNames{b};
            f_range = myBands.(bName);
            f_idx = find(f_evt >= f_range(1) & f_evt <= f_range(2));
            band_psd = psd(f_idx, :);
            subplot(numBands, 1, numBands - b + 1); 
            
            imagesc(t, f_evt(f_idx), band_psd); 
            set(gca, 'YDir', 'normal'); colormap('parula');

            vLimit = prctile(band_psd(:), 98); 
            if vLimit <= 0 || isnan(vLimit), vLimit = 1e-4; end
            clim([0 vLimit]);
            
            ylabel(bName, 'FontWeight', 'bold');
            ylim(f_range);
            

            if b > 1
                set(gca, 'XTickLabel', []); 
            end
            
            hcb = colorbar;
            title(hcb, '$\mu V^2/Hz$', 'Interpreter', 'latex', 'FontSize', 8);
        end
        xlabel('Time (s)');
        
        drawnow;
        if isvalid(hFig)
            if ~exist(savePath, 'dir'), mkdir(savePath); end
            exportgraphics(hFig, fullfile(savePath, [chLabel '_Wavelet.png']), 'Resolution', 300);
            close(hFig);
        end
    end
end