function PL = propagation_model(distance, params)
% PROPAGATION_MODEL - Modele de perte de propagation Log-Distance

% Eviter une distance nulle
distance = max(distance, params.reference_distance);

% Calcul de la perte de propagation
PL = params.reference_path_loss + ...
    10 * params.path_loss_exponent * ...
    log10(distance / params.reference_distance);

end