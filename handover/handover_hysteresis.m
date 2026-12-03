function [serving_cell, handover_positions, handover_count] = ...
    handover_hysteresis(rss1, rss2, position, H)

% HANDOVER_HYSTERESIS - Handover avec marge d'hysteresis

N = length(position);

% Initialisation
serving_cell = zeros(1, N);
serving_cell(1) = 1;

handover_positions = [];

% Parcours des positions
for k = 2:N

    if serving_cell(k-1) == 1

        % Passage de BS1 vers BS2
        if rss2(k) > rss1(k) + H
            serving_cell(k) = 2;
            handover_positions = [handover_positions position(k)];
        else
            serving_cell(k) = 1;
        end

    else

        % Passage de BS2 vers BS1
        if rss1(k) > rss2(k) + H
            serving_cell(k) = 1;
            handover_positions = [handover_positions position(k)];
        else
            serving_cell(k) = 2;
        end

    end

end

% Nombre total de handovers
handover_count = length(handover_positions);

end