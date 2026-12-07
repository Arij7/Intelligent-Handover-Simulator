function result = api_simulate(overrides)
% API_SIMULATE - Execute UNE simulation de handover avec les fonctions du projet.
%
%   result = api_simulate(overrides)
%
%   overrides : struct optionnelle (noms camelCase envoyes par le frontend).
%   Les valeurs absentes viennent de config/parameters.m.
%
%   Fonctions du projet utilisees, sans aucune modification :
%       parameters()                              (sans argument)
%       user_mobility(params)
%       calculate_both_rss(position, params)
%       handover_rss(rss1, rss2, position)               si H = 0
%       handover_hysteresis(rss1, rss2, position, H)     si H > 0
%
%   Ce fichier ne reimplemente aucun algorithme : il adapte les parametres,
%   appelle les fonctions existantes et met leurs sorties en forme.

if nargin < 1 || isempty(overrides)
    overrides = struct();
end

MAX_SAMPLES        = 200000;
DEFAULT_NOISE_SEED = 42;    % meme graine que tests/test_pingpong.m (rng(42))

%% 1. Parametres par defaut du projet (appel sans argument)
params = parameters();

%% 2. Surcharges envoyees par l'interface
params.BS1_position       = api_get_number(overrides, 'bs1Position',       params.BS1_position);
params.BS2_position       = api_get_number(overrides, 'bs2Position',       params.BS2_position);
params.UE_start           = api_get_number(overrides, 'startPosition',     params.UE_start);
params.UE_end             = api_get_number(overrides, 'endPosition',       params.UE_end);
params.UE_speed           = api_get_number(overrides, 'ueSpeed',           params.UE_speed);
params.time_step          = api_get_number(overrides, 'timeStep',          params.time_step);
params.transmit_power     = api_get_number(overrides, 'txPower',           params.transmit_power);
params.path_loss_exponent = api_get_number(overrides, 'pathLossExponent',  params.path_loss_exponent);
params.reference_distance = api_get_number(overrides, 'referenceDistance', params.reference_distance);

frequencyGHz = api_get_number(overrides, 'frequencyGHz', []);
if ~isempty(frequencyGHz)
    params.frequency = frequencyGHz * 1e9;      % parameters.m stocke la frequence en Hz
end

H     = api_get_number(overrides, 'hysteresis',     params.hysteresis);
sigma = api_get_number(overrides, 'rssFluctuation', 0);
seed  = api_get_number(overrides, 'noiseSeed',      DEFAULT_NOISE_SEED);
params.hysteresis = H;

%% 3. Validation
require(params.BS1_position ~= params.BS2_position, ...
    'bs1Position et bs2Position doivent etre differentes.');
require(params.UE_end > params.UE_start, ...
    'endPosition doit etre strictement superieure a startPosition.');
require(params.UE_speed > 0, 'ueSpeed doit etre strictement positif.');
require(params.time_step > 0, 'timeStep doit etre strictement positif.');
require(params.frequency > 0, 'frequencyGHz doit etre strictement positif.');
require(params.path_loss_exponent > 0, 'pathLossExponent doit etre strictement positif.');
require(params.reference_distance > 0, 'referenceDistance doit etre strictement positif.');
require(H >= 0, 'hysteresis doit etre superieure ou egale a 0.');
require(sigma >= 0, 'rssFluctuation doit etre superieure ou egale a 0.');
require(seed >= 0 && seed == floor(seed) && seed < 2^32, ...
    'noiseSeed doit etre un entier compris entre 0 et 4294967295.');

%% 4. Grandeurs derivees (memes formules que config/parameters.m)
c = 3e8;
params.reference_path_loss = 20 * log10( ...
    4 * pi * params.reference_distance * params.frequency / c);

travel = params.UE_end - params.UE_start;
params.duration = api_get_number(overrides, 'duration', travel / params.UE_speed);
require(params.duration > 0, 'duration doit etre strictement positive.');

nSamples = floor(params.duration / params.time_step + 1e-9) + 1;
require(nSamples >= 2 && nSamples <= MAX_SAMPLES, ...
    sprintf('Le nombre d''echantillons (%d) doit etre compris entre 2 et %d.', ...
    nSamples, MAX_SAMPLES));

params.time = 0:params.time_step:params.duration;

%% 5. Mobilite et RSS (fonctions du projet)
[position, time] = user_mobility(params);
[rss1, rss2, distance1, distance2] = calculate_both_rss(position, params);

%% 6. Fluctuation optionnelle du RSS
% Meme procedure que tests/test_pingpong.m : rng(seed), puis randn pour rss1,
% puis randn pour rss2 (cet ordre est important).
if sigma > 0
    previousRng = rng;
    rng(seed);
    rss1 = rss1 + sigma * randn(size(rss1));
    rss2 = rss2 + sigma * randn(size(rss2));
    rng(previousRng);
end

%% 7. Algorithme de handover (fonctions du projet)
if H == 0
    algorithm = 'handover_rss';
    [servingCell, handoverPositions, handoverCount] = ...
        handover_rss(rss1, rss2, position);
else
    algorithm = 'handover_hysteresis';
    [servingCell, handoverPositions, handoverCount] = ...
        handover_hysteresis(rss1, rss2, position, H);
end

%% 8. Resultat (vecteurs en lignes, parametres reellement utilises)
result = struct();
result.algorithm         = algorithm;
result.time              = time(:).';
result.position          = position(:).';
result.rss1              = rss1(:).';
result.rss2              = rss2(:).';
result.distance1         = distance1(:).';
result.distance2         = distance2(:).';
result.servingCell       = servingCell(:).';
result.handoverPositions = handoverPositions(:).';
result.handoverCount     = handoverCount;
result.noise = struct('sigma', sigma, 'seed', seed, 'applied', logical(sigma > 0));

used = struct();
used.bs1Position       = params.BS1_position;
used.bs2Position       = params.BS2_position;
used.startPosition     = params.UE_start;
used.endPosition       = params.UE_end;
used.ueSpeed           = params.UE_speed;
used.timeStep          = params.time_step;
used.duration          = params.duration;
used.frequencyGHz      = params.frequency / 1e9;
used.txPower           = params.transmit_power;
used.pathLossExponent  = params.path_loss_exponent;
used.referenceDistance = params.reference_distance;
used.referencePathLoss = params.reference_path_loss;
used.hysteresis        = H;
used.rssFluctuation    = sigma;
used.noiseSeed         = seed;
result.paramsUsed = used;

end

function require(condition, message)
if ~condition
    error('IHS:invalidParams', '%s', message);
end
end
