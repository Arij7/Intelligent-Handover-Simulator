function plot_handover(position, serving_cell_noH, ...
    serving_cell_H3, serving_cell_H5, ...
    positions_noH, positions_H3, positions_H5)

% PLOT_HANDOVER - Comparaison des decisions de handover

figure;

%% 1. Sans hysteresis
subplot(3,1,1);

stairs(position, serving_cell_noH, 'b', 'LineWidth', 2);
hold on;

xline(positions_noH(1), '--r', ...
    sprintf('Handover : %.0f m', positions_noH(1)), ...
    'LineWidth', 1.5);

title('Sans hysteresis (H = 0 dB)');
ylabel('Cellule servante');
yticks([1 2]);
yticklabels({'BS1','BS2'});
ylim([0.8 2.2]);
grid on;
hold off;

%% 2. Hysteresis H = 3 dB
subplot(3,1,2);

stairs(position, serving_cell_H3, 'g', 'LineWidth', 2);
hold on;

xline(positions_H3(1), '--r', ...
    sprintf('Handover : %.0f m', positions_H3(1)), ...
    'LineWidth', 1.5);

title('Avec hysteresis (H = 3 dB)');
ylabel('Cellule servante');
yticks([1 2]);
yticklabels({'BS1','BS2'});
ylim([0.8 2.2]);
grid on;
hold off;

%% 3. Hysteresis H = 5 dB
subplot(3,1,3);

stairs(position, serving_cell_H5, 'm', 'LineWidth', 2);
hold on;

xline(positions_H5(1), '--r', ...
    sprintf('Handover : %.0f m', positions_H5(1)), ...
    'LineWidth', 1.5);

title('Avec hysteresis (H = 5 dB)');
xlabel('Position du UE (m)');
ylabel('Cellule servante');
yticks([1 2]);
yticklabels({'BS1','BS2'});
ylim([0.8 2.2]);
grid on;
hold off;

sgtitle('Comparaison des decisions de handover');

end