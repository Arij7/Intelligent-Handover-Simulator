% MAIN - Simulateur de handover
% Partie propagation et mobilite

clc;
clear;
close all;

%% 1. Ajouter les dossiers du projet
addpath(genpath(pwd));

%% 2. Charger les parametres
params = parameters();

%% 3. Simuler le deplacement du terminal
[position, time] = user_mobility(params);

%% 4. Calculer les puissances recues
[rss1, rss2, distance1, distance2] = ...
    calculate_both_rss(position, params);

%% 5. Afficher la topologie
plot_topology(params);

%% 6. Afficher les puissances RSS
plot_signal(position, rss1, rss2);

%% 7. Afficher quelques resultats
fprintf('Simulation terminee.\n');
fprintf('Position initiale : %.0f m\n', position(1));
fprintf('Position finale : %.0f m\n', position(end));
fprintf('Duree de simulation : %.1f s\n', time(end));
