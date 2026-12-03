% MAIN - Simulateur de handover
% Mini-projet 04

clc;
clear;
close all;

% Ajouter les dossiers du projet
addpath(genpath(pwd));

%% 1. Initialisation des parametres
params = parameters();

%% 2. Mobilite du terminal
[position, time] = user_mobility(params);

%% 3. Calcul des puissances RSS
[rss1, rss2, distance1, distance2] = ...
    calculate_both_rss(position, params);

%% 4. Handover sans hysteresis
[serving0, pos0, count0] = ...
    handover_rss(rss1, rss2, position);

%% 5. Handover avec hysteresis H = 3 dB
[serving3, pos3, count3] = ...
    handover_hysteresis(rss1, rss2, position, 3);

%% 6. Handover avec hysteresis H = 5 dB
[serving5, pos5, count5] = ...
    handover_hysteresis(rss1, rss2, position, 5);

%% 7. Affichage des figures
plot_topology(params);

plot_signal(position, rss1, rss2);

plot_handover(position, serving0, serving3, serving5, ...
    pos0, pos3, pos5);

%% 8. Affichage des resultats
fprintf('\n===== SIMULATION HANDOVER =====\n');

fprintf('Duree : %.1f secondes\n', time(end));

fprintf('\nSans hysteresis : %d handover(s), position %.2f m\n', ...
    count0, pos0(1));

fprintf('H = 3 dB : %d handover(s), position %.2f m\n', ...
    count3, pos3(1));

fprintf('H = 5 dB : %d handover(s), position %.2f m\n', ...
    count5, pos5(1));

fprintf('\nSimulation terminee avec succes !\n');

%% 9. Sauvegarde des figures
if ~exist('results/figures', 'dir')
    mkdir('results/figures');
end

figures = findall(0, 'Type', 'figure');

for k = 1:length(figures)
    figure(figures(k));

    if k == 1
        exportgraphics(gcf, 'results/figures/topology.png');
    elseif k == 2
        exportgraphics(gcf, 'results/figures/rss_curves.png');
    elseif k == 3
        exportgraphics(gcf, 'results/figures/handover_comparison.png');
    end
end

%% 10. Creation du tableau comparatif

Scenario = ["Sans hysteresis"; "H = 3 dB"; "H = 5 dB"];

Nombre_Handovers = [count0; count3; count5];

Position_Handover_m = [pos0(1); pos3(1); pos5(1)];

Resultats = table(Scenario, Nombre_Handovers, Position_Handover_m);

disp('===== TABLEAU COMPARATIF =====');
disp(Resultats);

writetable(Resultats, 'results/handover_comparison.csv');

fprintf('Tableau comparatif sauvegarde avec succes.\n');