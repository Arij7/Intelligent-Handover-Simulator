function plot_signal(position, rss1, rss2)
% PLOT_SIGNAL - Visualisation des puissances RSS des deux stations

figure;

plot(position, rss1, 'b', 'LineWidth', 2);
hold on;

plot(position, rss2, 'r', 'LineWidth', 2);

% Ajouter les etiquettes
xlabel('Position du UE (m)');
ylabel('Puissance recue (dBm)');

title('Evolution des puissances RSS pendant le deplacement');

legend('BS1', 'BS2', 'Location', 'best');

grid on;
hold off;

end