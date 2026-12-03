function RSS = calculate_rss(distance, params)
% CALCULATE_RSS - Calcul de la puissance du signal recu

% Calcul de la perte de propagation
PL = propagation_model(distance, params);

% Calcul de la puissance recue
RSS = params.transmit_power - PL;

end