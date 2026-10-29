function [MW] = MorletWavelet(fc)
% Generates the magnitude envelope of a Morlet wavelet.
%   Mathematical Definition:
%   The complex Morlet wavelet is defined as:
%   $$MW(f_c, t) = A \cdot \exp\left(-\frac{t^2}{2\sigma_t^2}\right) \cdot \exp(i2\pi f_c t)$$
%
%   Where:
%   - A: Normalization factor to ensure unit energy.
%   - sigma_t: Standard deviation in the time domain (determines window width).
%   - f_c: Central frequency of the wavelet.
%
%   Note: This specific implementation returns the ABSOLUTE value (magnitude) 
%   of the wavelet, which represents the Gaussian-tapered amplitude envelope.
%
%   Parameters:
%   - F_RATIO: Frequency ratio (cycles), defining the trade-off between 
%              time and frequency resolution (typical value > 5).
%   - Zalpha2: Support constant (Z-score) determining the effective 
%              temporal width to avoid edge truncation.
%
%   Input:
%   - fc: Central frequency (normalized or in Hz depending on context).
%
%   Output:
%   - MW: Vector containing the wavelet envelope coefficients.

    F_RATIO = 12;     % Ratio of fc to sigma_f (defines the wavelet's "compactness")
    Zalpha2 = 3.3;   % Z-score for 99.9% energy containment (alpha = 0.001)
    
    sigma_f = fc / F_RATIO;          % Bandwidth in the frequency domain
    sigma_t = 1 / (2 * pi * sigma_f); % Standard deviation in the time domain
    A = 1 / sqrt(sigma_t * sqrt(pi)); % Normalization constant for unit energy
    
    max_t = ceil(Zalpha2 * sigma_t);
    t = -max_t:max_t;
    
    % v1: Gaussian envelope term, v2: Complex sinusoidal term
    v1 = 1 / (-2 * sigma_t^2);
    v2 = 2i * pi * fc;
    
    % Magnitude of the complex Morlet wavelet
    MW = A * exp(t.* (t .* v1 + v2));

end