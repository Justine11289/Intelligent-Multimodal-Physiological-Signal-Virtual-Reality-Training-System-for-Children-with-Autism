function bandResults = FreqCWT_Simple(chData_all, t, fs, x, y, chNames)
    myBands = struct('Delta',[0.5 4], 'Theta',[4 8], 'Alpha',[8 13], 'Beta',[13 30], 'Gamma',[30 45]);
    bandNames = fieldnames(myBands);
    bl_mask = (t >= x & t <= y);
    bandResults = struct();
    
    for c = 1:4
        signal = chData_all(c, :);
        chLabel = chNames{c};
        [wt, f_cwt] = cwt(signal, fs, 'VoicesPerOctave', 32); 
        
        for b = 1:length(bandNames)
            bName = bandNames{b};
            f_idx = (f_cwt >= myBands.(bName)(1) & f_cwt <= myBands.(bName)(2));
            
            % Amplitude Envelope
            env = mean(abs(wt(f_idx, :)), 1);
            
            % Frequency Domain: Base then Norm
            if any(bl_mask)
                env_bl_mean = mean(env(bl_mask));
                env_bl_std = std(env(bl_mask));
                % Result is the Z-score of the envelope change
                env_final = (env - env_bl_mean) ./ env_bl_std;
            else
                env_final = env;
            end
            bandResults.(chLabel).(bName).Envelope = env_final;
        end
    end
end