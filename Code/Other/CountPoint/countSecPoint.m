function [newMeans, newCounts] = countSecPoint(dt_objects, breathData)
     % 每秒分組
    secKey = dateshift(dt_objects, 'start', 'second');
    [G, secVals] = findgroups(secKey);
    meanPerSec = splitapply(@mean, breathData, G);   % 每秒平均
    countPerSec = splitapply(@numel, breathData, G); % 每秒點數

    % 偵測缺口與補 NaN
    intervals = seconds(secVals - secVals(1));
    diffs = diff(intervals);
    gapIdx = find(diffs > 1);

    newMeans = [];
    newCounts = [];

    for j = 1:length(meanPerSec)
        % 寫入原本的秒資料
        newMeans(end+1)  = meanPerSec(j);
        newCounts(end+1) = countPerSec(j);

        % 若有缺口 → 補 NaN
        if ismember(j, gapIdx)
            nMissing = diffs(j) - 1;  % 缺幾秒
            newMeans  = [newMeans,  NaN(1, nMissing)];
            newCounts = [newCounts, NaN(1, nMissing)];
        end
    end
end