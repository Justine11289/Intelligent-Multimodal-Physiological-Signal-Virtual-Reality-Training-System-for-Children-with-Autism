function [TF] = TF_Morlet(td, fs, fmin, fmax, fstep)
% Optimized Time-Frequency Analysis using Morlet Wavelets.
%   fs is the sampling rate, [fmin:fstep:fmax] constitute the resulted frequency resolution.
%   Inputs:
%   - td:    1D input signal.
%   - fs:    Sampling frequency in Hz.
%   - fmin:  Lower bound of the frequency range.
%   - fmax:  Upper bound of the frequency range.
%   - fstep: Linear frequency increment.
%   Output:
%   - TF:    Magnitude-based Time-Frequency matrix [numFreqs x numSamples].
    
    % Define the linear frequency vector
    freqs = fmin:fstep:fmax;
    numFreqs = length(freqs);
    numSamples = length(td);
    
    TF = zeros(numFreqs, numSamples);
    
    for i = 1:numFreqs
        fc = freqs(i);
        
        % Normalized frequency (fc/fs) is used to adapt to the digital sampling rate.
        MW = MorletWavelet(fc/fs); 
        
        % Optimized Convolution with Automatic Trimming
        cr = conv(td, MW, 'same'); % 'same' parameter returns the central part of the convolution 
        
        TF(i, :) = abs(cr).^2;
    end

end