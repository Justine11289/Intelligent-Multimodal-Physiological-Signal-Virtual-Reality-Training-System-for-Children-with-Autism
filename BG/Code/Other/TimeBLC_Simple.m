function [chData_final, t] = TimeBLC_Simple(raw_chData, ref_chData, fs, x, y)
    % TimeBLC_Simple: Baseline Subtraction Only (Signal - Baseline_Mean)
    % Normalization (division by STD) has been removed.
    
    numSamples = size(raw_chData, 2);
    % Calculate time axis starting from 0
    t = (0:numSamples-1)*(1/fs);
    
    % Reference time axis for finding baseline indices
    numRefSamples = size(ref_chData, 2);
    ref_t = (0:numRefSamples-1)*(1/fs);
    bl_mask = (ref_t >= x & ref_t <= y);
    
    if ~any(bl_mask)
        error('Baseline window [%.1f, %.1f] is invalid for the reference data.', x, y);
    end
    
    % 1. Baseline Correction: Calculate Mean from reference window
    bl_mean = mean(ref_chData(:, bl_mask), 2);
    
    % 2. Apply Subtraction ONLY
    % Removed: bl_std calculation and division step.
    chData_final = raw_chData - bl_mean; 
end