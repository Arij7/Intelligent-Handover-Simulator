function plot_signal(position, rss1, rss2)
% PLOT_SIGNAL - Visualisation des puissances RSS des deux stations

figure;
hold on;

% Courbes RSS
h1 = plot(position, rss1, 'b', 'LineWidth', 2);
h2 = plot(position, rss2, 'r', 'LineWidth', 2);

% Recherche du point de croisement
[~, idx] = min(abs(rss1 - rss2));

cross_position = position(idx);
cross_rss = (rss1(idx) + rss2(idx)) / 2;

% Ligne verticale au point de croisement
h3 = xline(cross_position, '--k', 'LineWidth', 1.5);

% Marqueur du point de croisement
h4 = plot(cross_position, cross_rss, 'ko', ...
    'MarkerFaceColor', 'y', 'MarkerSize', 8);

% Annotation
text(cross_position + 15, cross_rss + 5, ...
    sprintf('Croisement : %.0f m', cross_position), ...
    'FontSize', 10);

% Axes et titre
xlabel('Position du UE (m)');
ylabel('Puissance recue (dBm)');

title('Evolution des puissances RSS pendant le deplacement');

legend([h1 h2 h3 h4], ...
    {'BS1', 'BS2', 'Point de croisement', 'Intersection RSS'}, ...
    'Location', 'best');

grid on;
hold off;

end