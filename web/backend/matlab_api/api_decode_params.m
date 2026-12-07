function overrides = api_decode_params(paramsJson)
% API_DECODE_PARAMS - Decode la chaine JSON recue de FastAPI en struct MATLAB.
%
%   overrides = api_decode_params(paramsJson)
%
%   paramsJson peut etre vide ou '{}' : aucune surcharge n'est alors appliquee
%   et les valeurs par defaut de config/parameters.m sont utilisees.

if nargin < 1 || isempty(paramsJson)
    overrides = struct();
    return;
end

if isstring(paramsJson)
    paramsJson = char(paramsJson);
end

if ~ischar(paramsJson)
    error('IHS:invalidParams', ...
        'Les parametres doivent etre fournis sous forme de chaine JSON.');
end

if isempty(strtrim(paramsJson))
    overrides = struct();
    return;
end

try
    overrides = jsondecode(paramsJson);
catch decodeError
    error('IHS:invalidParams', 'JSON de parametres invalide : %s', ...
        decodeError.message);
end

if ~isstruct(overrides) || ~isscalar(overrides)
    error('IHS:invalidParams', ...
        'Les parametres doivent former un objet JSON (cle/valeur).');
end

end
