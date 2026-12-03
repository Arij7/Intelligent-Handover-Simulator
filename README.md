# Intelligent Handover Simulator – 4G/5G

## 1. Présentation du projet

**Intelligent Handover Simulator** est un simulateur développé sous MATLAB dans le cadre du mini-projet 04 : *Comprendre et illustrer le mécanisme de handover dans les réseaux mobiles 4G/5G*.

Ce projet permet de comprendre comment un utilisateur mobile passe d'une station de base à une autre tout en maintenant sa connexion réseau.

Le simulateur étudie l'évolution de la puissance du signal reçu (RSS) pendant le déplacement du terminal et compare différentes stratégies de décision de handover.

Deux expériences sont réalisées :
- Une simulation classique pour étudier l'influence de l'hystérésis sur la position du handover.
- Une expérience avec fluctuations artificielles du RSS pour illustrer le phénomène de ping-pong.

## 2. Problématique

Comment un utilisateur mobile peut-il passer d'une cellule à une autre sans interruption durable de sa communication ?

Une mauvaise décision de handover peut provoquer :
- Un handover trop précoce.
- Un handover trop tardif.
- Des changements répétés entre deux cellules (effet ping-pong).

## 3. Objectifs

- Modéliser deux stations de base et un terminal mobile.
- Calculer la puissance du signal reçu en fonction de la position.
- Implémenter un handover sans hystérésis.
- Implémenter un handover avec hystérésis.
- Comparer plusieurs valeurs de marge d'hystérésis.
- Étudier l'influence des fluctuations du RSS.
- Illustrer le phénomène de ping-pong.
- Analyser la stabilité des décisions de handover.

## 4. Architecture du réseau simulé

Le scénario comporte :
- Deux stations de base : BS1 et BS2.
- Un terminal mobile (UE).
- Une trajectoire rectiligne de 1000 mètres.
- Un déplacement du terminal de BS1 vers BS2.

Positions :
- BS1 : 0 m.
- BS2 : 1000 m.
- UE : déplacement de 0 à 1000 m.

## 5. Modèle de propagation

Le simulateur utilise le modèle simplifié Log-Distance Path Loss.

La perte de propagation est calculée par :

PL(d) = PL(d0) + 10 × n × log10(d/d0)

La puissance reçue est calculée par :

RSS = Pt - PL(d)

Avec :
- Pt : puissance d'émission.
- PL(d) : perte de propagation.
- n : exposant de perte de propagation.
- d : distance entre le terminal et la station de base.
- d0 : distance de référence.

Une distance minimale égale à la distance de référence est utilisée pour éviter une distance nulle dans le calcul logarithmique.

## 6. Algorithmes de handover

### 6.1 Handover sans hystérésis

Le terminal change de cellule lorsque la puissance reçue de la cellule voisine devient supérieure à celle de la cellule servante.

Condition :

RSS_voisine > RSS_servante

### 6.2 Handover avec hystérésis

Une marge d'hystérésis H est ajoutée afin d'éviter les changements de cellule trop fréquents.

Condition :

RSS_voisine > RSS_servante + H

Trois scénarios sont étudiés :
- H = 0 dB : sans hystérésis.
- H = 3 dB : hystérésis modérée.
- H = 5 dB : hystérésis plus importante.

## 7. Paramètres de simulation

| Paramètre | Valeur |
|---|---:|
| Position BS1 | 0 m |
| Position BS2 | 1000 m |
| Position initiale UE | 0 m |
| Position finale UE | 1000 m |
| Vitesse UE | 20 m/s |
| Pas temporel | 0,1 s |
| Fréquence | 2 GHz |
| Puissance d'émission | 43 dBm |
| Exposant de propagation | 3,5 |
| Distance de référence | 1 m |
| Durée de simulation | 50 s |
| Marges d'hystérésis | 0, 3 et 5 dB |

## 8. Expérience ping-pong

Une deuxième expérience est réalisée en ajoutant des fluctuations artificielles aux puissances RSS.

L'objectif est d'observer les changements répétés entre les cellules et d'étudier l'effet de l'hystérésis sur la stabilité des décisions.

Paramètres de l'expérience :
- Écart-type des fluctuations : 1,5 dB.
- Générateur aléatoire initialisé avec rng(42).
- Comparaison des trois scénarios : H = 0, 3 et 5 dB.

Les fluctuations sont artificielles et servent à illustrer le phénomène. Elles ne constituent pas un modèle complet du fading radio.

## 9. Résultats obtenus

### 9.1 Comparaison des positions de handover

| Scénario | Nombre de handovers | Position |
|---|---:|---:|
| Sans hystérésis | 1 | 502 m |
| H = 3 dB | 1 | 550 m |
| H = 5 dB | 1 | 582 m |

L'augmentation de la marge d'hystérésis retarde le déclenchement du handover.

### 9.2 Expérience ping-pong

| Scénario | Nombre de handovers |
|---|---:|
| Sans hystérésis | 25 |
| H = 3 dB | 1 |
| H = 5 dB | 1 |

Dans cette expérience, l'hystérésis réduit les changements répétés entre les cellules.

### 9.3 Figures générées

Les résultats graphiques sont disponibles dans `results/figures/` :

- `topology.png` : topologie du réseau et trajectoire du terminal.
- `rss_curves.png` : évolution des puissances RSS.
- `handover_comparison.png` : comparaison des décisions de handover.
- `pingpong_experiment.png` : expérience ping-pong.

## 10. Installation et exécution

### Prérequis

- MATLAB.
- Git (pour cloner le dépôt).

### Cloner le projet

```bash
git clone https://github.com/Arij7/Intelligent-Handover-Simulator.git
cd Intelligent-Handover-Simulator
```

### Lancer la simulation principale

Ouvrir le dossier du projet dans MATLAB, puis exécuter :

```matlab
main
```

### Exécuter les tests

Test des algorithmes de handover :

```matlab
run('tests/test_handover.m')
```

Test de l'expérience ping-pong :

```matlab
run('tests/test_pingpong.m')
```

Les résultats et les figures sont générés dans le dossier `results/`.

## 11. Structure du projet

```text
Intelligent-Handover-Simulator/
│
├── config/
│   └── parameters.m
│
├── propagation/
│   ├── propagation_model.m
│   ├── calculate_rss.m
│   └── calculate_both_rss.m
│
├── mobility/
│   └── user_mobility.m
│
├── handover/
│   ├── handover_rss.m
│   └── handover_hysteresis.m
│
├── visualization/
│   ├── plot_topology.m
│   ├── plot_signal.m
│   └── plot_handover.m
│
├── tests/
│   ├── test_handover.m
│   └── test_pingpong.m
│
├── results/
│   ├── figures/
│   ├── simulation_parameters.csv
│   ├── handover_comparison.csv
│   └── pingpong_comparison.csv
│
├── main.m
└── README.md
```

## 12. Limites du simulateur

Ce projet constitue une simulation pédagogique simplifiée du mécanisme de handover.

Il ne représente pas une implémentation complète des protocoles LTE ou 5G NR.

Le modèle ne prend notamment pas en compte :
- La gestion réelle des ressources radio.
- Les procédures de signalisation LTE/5G.
- Les modèles complets de fading et d'interférences.
- Les mécanismes avancés de décision et de déclenchement du handover.

## 13. Conclusion

Ce simulateur permet d'illustrer le mécanisme de handover entre deux cellules et de comprendre l'influence de l'hystérésis sur la stabilité des décisions.

Les résultats montrent qu'une marge d'hystérésis adaptée peut réduire les changements répétés de cellule et limiter le phénomène de ping-pong.