# Modèle de menace

## Ce que Shield cherche à augmenter

Le temps et le coût nécessaires pour comprendre une application distribuée : lecture de code, tri des modules, extraction de littéraux et observation de comportements d'analyse évidents.

## Ce que Shield ne protège pas

Un analyste qui exécute l'application peut observer ses entrées, sorties, appels réseau et résultats. Une clé livrée au client reste extractible, y compris lorsqu'elle est encodée ou chiffrée avec une clé elle-même livrée. Les leurres peuvent être reconnus et éliminés. Le watermark ne prouve pas l'identité d'une personne.

## Défense principale

Conserver les secrets, décisions de licence et algorithmes de valeur sur un serveur authentifié. Minimiser les données et privilèges disponibles côté client.

## Contre-mesures et limites

L'obfuscation est réalisée par des outils externes après la préparation Shield (lancés par vous, ou par `protect --execute` pour `javascript-obfuscator` lorsqu'il est installé). Les détections d'environnement sont facultatives et sujettes aux faux positifs. Les honeytokens sont invalides et ne doivent jamais ouvrir un accès réel. Leur signalement réseau n'est possible que si votre propre code détecte leur usage et contacte explicitement votre listener. La transformation automatique de chaînes est limitée et désactivée par défaut dans la configuration d'exemple ; toute sortie doit être compilée et testée.

## Objectif de validation

Comparer une application de démonstration avant et après préparation : nombre de littéraux sensibles restants, modules à examiner, taille, temps de compilation, performance et résultats des tests. Aucune compatibilité ou efficacité contre un analyseur particulier n'est garantie sans mesure publiée.
