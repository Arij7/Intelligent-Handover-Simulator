function plot_topology(params)
% PLOT_TOPOLOGY - Representation des deux cellules et du terminal mobile

figure;
hold on;

% Positions des stations de base
BS1 = params.BS1_position;
BS2 = params.BS2_position;

% Tracer les deux stations
plot(BS1, 0, 'b^', 'MarkerSize', 12, 'MarkerFaceColor', 'b');
plot(BS2, 0, 'r^', 'MarkerSize', 12, 'MarkerFaceColor', 'r');

% Representer les zones de couverture simplifiees
xline((BS1 + BS2)/2, '--k', 'Frontiere indicative');

% Tracer la trajectoire du terminal
plot([params.UE_start params.UE_end], [1 1], 'k-', 'LineWidth', 2);

% Ajouter les etiquettes
text(BS1, -0.3, 'BS1');
text(BS2, -0.3, 'BS2');
text(params.UE_start, 1.2, 'Depart UE');
text(params.UE_end, 1.2, 'Arrivee UE');

xlabel('Position (m)');
ylabel('Representation');
title('Topologie du reseau et trajectoire du terminal');

xlim([params.BS1_position-100 params.BS2_position+100]);
ylim([-1 2]);

grid on;
hold off;

end