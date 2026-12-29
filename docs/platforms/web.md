# Web et Electron

Shield prépare les sources mais n'exécute pas `javascript-obfuscator`.

1. Référencez le registre des leurres et les détections facultatives dans un point d'entrée.
2. Vérifiez les remplacements de littéraux et importez `shield_strings`.
3. Exécutez votre bundler puis l'obfuscateur avec `javascript-obfuscator.json` sur les fichiers de sortie compatibles.
4. Ne publiez pas les cartes de sources. Conservez-les dans un stockage privé.
5. Testez le bundle obfusqué dans les navigateurs ciblés ; certaines options de contrôle de flux peuvent dégrader fortement les performances.
