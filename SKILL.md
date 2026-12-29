---
name: shield-universal
description: Prépare le durcissement anti-reverse-engineering d'un projet que l'utilisateur possède ou est autorisé à modifier. Détecte Web, Android, iOS, .NET, Electron et natif ; supprime les artefacts de débogage, génère leurres, protections facultatives et honeytokens. Ne prétend jamais empêcher l'analyse et exige une confirmation de propriété avant toute exécution.
---

# Shield Universal

Utilise ce skill uniquement pour le code de l'utilisateur ou avec son autorisation explicite.

1. Obtenir la confirmation explicite de propriété ou d'autorisation.
2. Exécuter `python shield.py detect CHEMIN_DU_PROJET`.
3. Expliquer que les secrets et algorithmes de valeur doivent être déplacés côté serveur.
4. Générer la configuration avec `python shield.py init`.
5. Lancer `python shield.py protect --i-own-this-code --project CHEMIN_DU_PROJET`.
6. Compiler et tester la copie générée. Ne pas appeler le résultat « inviolable » ou « obfusqué » avant l'exécution des outils externes (`--execute` ne lance que `javascript-obfuscator` pour Web/Electron, et seulement s'il est installé).
7. Ne jamais publier `honeytokens.json`, `watermark-builds.json`, `hits.json` ou les symboles privés.

Les détections d'environnement sont des heuristiques, pas des preuves d'attaque. Ne pas dégrader le service d'utilisateurs légitimes sur leur seule base.
