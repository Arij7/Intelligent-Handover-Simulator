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

Le mécanisme de handover doit permettre de maintenir la continuité de la connexion lorsque l'utilisateur s'éloigne de sa station de base initiale et se rapproche d'une station voisine.

Une mauvaise décision peut provoquer :
- Un handover trop précoce.
- Un handover trop tardif.
- Des changements répétés entre deux cellules (effet ping-pong).

## 3. Objectifs

- Comprendre les notions de cellule, station de base et cellule servante.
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

La station BS1 est positionnée à 0 m et BS2 à 1000 m.

## 5. Modèle de propagation

Le simulateur utilise le modèle simplifié Log-Distance Path Loss.

La perte de propagation est calculée par :

PL(d) = PL(d0) + 10 × n × log10(d/d0)

La puissance reçue est ensuite calculée par :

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
- H = 0