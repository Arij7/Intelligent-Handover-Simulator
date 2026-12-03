function params = parameters()
% PARAMETERS - Parametres generaux du simulateur Handover 4G/5G

%% 1. Parametres des stations de base (BS)
params.BS1_position = 0;       % Position BS1 en metres
params.BS2_position = 1000;    % Position BS2 en metres

%% 2. Parametres de mobilite du UE
params.UE_start = 0;           % Position initiale en metres
params.UE_end = 1000;          % Position finale en metres
params.UE_speed = 20;          % Vitesse du UE en m/s
params.time_step = 0.1;        % Pas de simulation en secondes

%% 3. Parametres radio
params.frequency = 2e9;        % Frequence : 2 GHz
params.transmit_power = 43;     % Puissance d'emission en dBm
params.path_loss_exponent = 3.5;
params.reference_distance = 1;  % Distance de reference en metres

% Perte en espace libre a la distance de reference
c = 3e8;
params.reference_path_loss = 20 * log10( ...
    4 * pi * params.reference_distance * params.frequency / c);

%% 4. Parametres Handover
params.hysteresis = 3;          % Marge d'hysteresis en dB
params.TTT = 1;                 % Time To Trigger en secondes

%% 5. Parametres de simulation
distance = params.UE_end - params.UE_start;
params.duration = distance / params.UE_speed;
params.time = 0:params.time_step:params.duration;

end