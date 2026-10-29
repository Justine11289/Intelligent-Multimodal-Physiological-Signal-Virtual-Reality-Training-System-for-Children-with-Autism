function data = inputData(database, folder, filename)
    file_path = fullfile(database, folder, sprintf(filename, folder));
    file = fopen(file_path, 'r');
    raw = textscan(file, '%s', 'Delimiter', '\n');
    fclose(file);

    % Text
    lines = raw{1}(2:end-1);
    json_text = ['[', strjoin(lines, ''), ']'];
    json_text = regexprep(json_text, '},\s*]', '}]');
    data = jsondecode(json_text);
end