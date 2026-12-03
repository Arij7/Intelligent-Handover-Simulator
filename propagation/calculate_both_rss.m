function [rss1, rss2, distance1, distance2] = calculate_both_rss(position, params)
% CALCULATE_BOTH_RSS - Calcul des signaux recus depuis les deux stations

% Calcul des distances entre UE et les stations
distance1 = abs(position - params.BS1_position);
distance2 = abs(position - params.BS2_position);

% Calcul des puissances recues
rss1 = calculate_rss(distance1, params);
rss2 = calculate_rss(distance2, params);

end