% TEST_HANDOVER - Tests des algorithmes de handover

clc;

% 1. Initialisation
params = parameters();

% 2. Simulation de la mobilite
[position, time] = user_mobility(params);

% 3. Calcul des puissances RSS
[rss1, rss2] = calculate_both_rss(position, params);

% 4. Handover sans hysteresis
[serving0, pos0, count0] = ...
    handover_rss(rss1, rss2, position);

% 5. Handover avec hysteresis H = 3 dB
[serving3, pos3, count3] = ...
    handover_hysteresis(rss1, rss2, position, 3);

% 6. Handover avec hysteresis H = 5 dB
[serving5, pos5, count5] = ...
    handover_hysteresis(rss1, rss2, position, 5);

% 7. Verification des resultats
assert(count0 == 1, 'Erreur : handover sans hysteresis');
assert(count3 == 1, 'Erreur : handover avec H = 3 dB');
assert(count5 == 1, 'Erreur : handover avec H = 5 dB');

assert(pos0(1) < pos3(1), 'Erreur : H = 3 doit retarder le handover');
assert(pos3(1) < pos5(1), 'Erreur : H = 5 doit retarder le handover');

% 8. Affichage
fprintf('\n===== RESULTATS DES TESTS =====\n');

fprintf('Sans hysteresis : %d handover(s), position %.2f m\n', ...
    count0, pos0(1));

fprintf('H = 3 dB : %d handover(s), position %.2f m\n', ...
    count3, pos3(1));

fprintf('H = 5 dB : %d handover(s), position %.2f m\n', ...
    count5, pos5(1));

fprintf('\nTous les tests sont reussis !\n');