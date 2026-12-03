function [position, time] = user_mobility(params)
% USER_MOBILITY - Simulation du deplacement du terminal mobile

% Recuperer le temps de simulation
time = params.time;

% Calculer la position du UE
position = params.UE_start + params.UE_speed .* time;

% Limiter la position a la position finale
position = min(position, params.UE_end);

end