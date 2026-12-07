function json = api_run_simulation(paramsJson)
% API_RUN_SIMULATION - Point d'entree API : une simulation de handover.
%
%   json = api_run_simulation(paramsJson)
%
%   paramsJson : chaine JSON des surcharges (peut etre '{}').
%   json       : chaine JSON { "ok": true, "result": {...} }
%                ou          { "ok": false, "error": {"identifier", "message"} }
%
%   N'appelle jamais main.m : aucune figure, aucun fichier ecrit.

if nargin < 1
    paramsJson = '';
end

try
    overrides = api_decode_params(paramsJson);
    result    = api_simulate(overrides);
    out = struct('ok', true, 'result', result);
catch ME
    out = struct('ok', false, ...
        'error', struct('identifier', ME.identifier, 'message', ME.message));
end

json = jsonencode(out);

end
