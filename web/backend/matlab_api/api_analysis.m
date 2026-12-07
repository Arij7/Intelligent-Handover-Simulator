function json = api_analysis(paramsJson)
% API_ANALYSIS - Point d'entree API : comparaison H = 0 / 3 / 5 dB.
%
%   json = api_analysis(paramsJson)
%
%   Pour chaque seuil H de [0 3 5], deux simulations sont executees avec
%   api_simulate (donc avec les fonctions du projet) :
%       clean : sans fluctuation        (equivalent de tests/test_handover.m)
%       noisy : avec fluctuation RSS    (equivalent de tests/test_pingpong.m)
%
%   Valeurs par defaut de l'experience de ping-pong, copiees de
%   tests/test_pingpong.m : rng(42) et noise_std = 1.5 dB.
%   Elles peuvent etre remplacees par pingPongSigma et noiseSeed.
%
%   N'appelle ni main.m ni les scripts de test (pas de figure, pas de CSV).

if nargin < 1
    paramsJson = '';
end

DEFAULT_NOISE_STD  = 1.5;
DEFAULT_NOISE_SEED = 42;
H_VALUES           = [0 3 5];

try
    overrides = api_decode_params(paramsJson);

    sigma = api_get_number(overrides, 'pingPongSigma', DEFAULT_NOISE_STD);
    seed  = api_get_number(overrides, 'noiseSeed',     DEFAULT_NOISE_SEED);
    if ~(sigma > 0)
        error('IHS:invalidParams', ...
            'pingPongSigma doit etre strictement positif pour l''experience de ping-pong.');
    end

    configs = cell(1, numel(H_VALUES));
    for i = 1:numel(H_VALUES)
        H = H_VALUES(i);

        cleanOverrides = overrides;
        cleanOverrides.hysteresis     = H;
        cleanOverrides.rssFluctuation = 0;

        noisyOverrides = overrides;
        noisyOverrides.hysteresis     = H;
        noisyOverrides.rssFluctuation = sigma;
        noisyOverrides.noiseSeed      = seed;

        config = struct();
        config.hysteresis = H;
        config.clean      = api_simulate(cleanOverrides);
        config.noisy      = api_simulate(noisyOverrides);
        configs{i} = config;
    end

    result = struct();
    result.hysteresisValues = H_VALUES;
    result.pingPongSigma    = sigma;
    result.noiseSeed        = seed;
    result.configs          = configs;

    out = struct('ok', true, 'result', result);
catch ME
    out = struct('ok', false, ...
        'error', struct('identifier', ME.identifier, 'message', ME.message));
end

json = jsonencode(out);

end
