function [serving_cell, handover_positions, handover_count] = ...
    handover_rss(rss1, rss2, position)

% HANDOVER_RSS - Handover sans hysteresis

% Nombre de positions simulees
N = length(position);

% Initialisation
serving_cell = zeros(1, N);
serving_cell(1) = 1;

handover_positions = [];

% Parcours des positions
for k = 2:N

    % Puissance recue depuis chaque station
    if serving_cell(k-1) == 1

        if rss2(k) > rss1(k)
            serving_cell(k) = 2;
            handover_positions = [handover_positions position(k)];
        else
            serving_cell(k) = 1;
        end

    else

        if rss1(k) > rss2(k)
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