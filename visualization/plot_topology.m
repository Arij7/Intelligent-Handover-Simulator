function plot_topology(params)

figure;
hold on;

BS1 = params.BS1_position;
BS2 = params.BS2_position;

% Stations de base
plot(BS1, 0, 'b^', 'MarkerSize', 12, 'MarkerFaceColor', 'b');
plot(BS2, 0, 'r^', 'MarkerSize', 12, 'MarkerFaceColor', 'r');

% Frontiere indicative
xline((BS1 + BS2)/2, '--k', 'Frontiere indicative');

% Trajectoire du terminal
plot([params.UE_start params.UE_end], [1 1], ...
    'k-', 'LineWidth', 2);

% Direction du deplacement
plot([200 700], [1.5 1.5], 'g-', 'LineWidth', 2);

plot(700, 1.5, 'g>', 'MarkerSize', 12, ...
    'MarkerFaceColor', 'g', 'MarkerEdgeColor', 'g');

% Annotations
text(BS1, -0.3, 'BS1');
text(BS2, -0.3, 'BS2');
text(params.UE_start, 1.2, 'Depart UE');
text(params.UE_end, 1.2, 'Arrivee UE');

xlabel('Position (m)');
ylabel('Representation');
title('Topologie du reseau et trajectoire du terminal');

xlim([BS1-100 BS2+100]);
ylim([-1 2]);

grid on;
hold off;

end