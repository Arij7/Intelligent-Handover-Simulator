% TEST_PINGPONG - Etude experimentale du phenomene ping-pong

clc;
close all;

%% 1. Initialisation

projectRoot = fileparts(fileparts(mfilename('fullpath')));
addpath(genpath(projectRoot));

outputDir = fullfile(projectRoot, 'results', 'figures');

if ~exist(outputDir, 'dir')
    mkdir(outputDir);
end

%% 2. Parametres et mobilite

params = parameters();

[position, time] = user_mobility(params);

%% 3. Calcul des puissances RSS

[rss1, rss2] = calculate_both_rss(position, params);

%% 4. Ajout de fluctuations aleatoires

rng(42);

noise_std = 1.5;

rss1_noisy = rss1 + noise_std * randn(size(rss1));
rss2_noisy = rss2 + noise_std * randn(size(rss2));

%% 5. Simulation des handovers

[serving0, pos0, count0] = handover_rss(rss1_noisy, rss2_noisy, position);

[serving3, pos3, count3] = handover_hysteresis(rss1_noisy, rss2_noisy, position, 3);

[serving5, pos5, count5] = handover_hysteresis(rss1_noisy, rss2_noisy, position, 5);

%% 6. Affichage des resultats

fprintf('\n===== EXPERIMENTATION PING-PONG =====\n');

fprintf('Duree : %.1f secondes\n', time(end));

fprintf('Fluctuation RSS : %.1f dB\n', noise_std);

fprintf('Sans hysteresis : %d handovers\n', count0);

fprintf('H = 3 dB : %d handovers\n', count3);

fprintf('H = 5 dB : %d handovers\n', count5);

%% 7. Comparaison graphique

fig = figure;

subplot(3,1,1);
stairs(position, serving0, 'LineWidth', 1.5);
title('Sans hysteresis H = 0 dB');
ylabel('Cellule');
ylim([0.5 2.5]);
yticks([1 2]);
grid on;

subplot(3,1,2);
stairs(position, serving3, 'LineWidth', 1.5);
title('Avec hysteresis H = 3 dB');
ylabel('Cellule');
ylim([0.5 2.5]);
yticks([1 2]);
grid on;

subplot(3,1,3);
stairs(position, serving5, 'LineWidth', 1.5);
title('Avec hysteresis H = 5 dB');
xlabel('Position du UE (m)');
ylabel('Cellule');
ylim([0.5 2.5]);
yticks([1 2]);
grid on;

sgtitle('Influence de l hysteresis sur le ping-pong');

%% 8. Sauvegarde de la figure

outputFile = fullfile(outputDir, 'pingpong_experiment.png');

exportgraphics(fig, outputFile);

fprintf('\nFigure sauvegardee avec succes.\n');

%% 9. Tableau comparatif

Scenario = ["Sans hysteresis"; "H = 3 dB"; "H = 5 dB"];

Nombre_Handovers = [count0; count3; count5];

Resultats = table(Scenario, Nombre_Handovers);

disp('===== TABLEAU COMPARATIF =====');

disp(Resultats);

csvFile = fullfile(projectRoot, 'results', 'pingpong_comparison.csv');

writetable(Resultats, csvFile);

fprintf('\nTableau CSV sauvegarde avec succes.\n');

fprintf('\nExperimentation terminee.\n');