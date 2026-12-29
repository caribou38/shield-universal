# C, C++, Rust et Go

Le pipeline C++ génère des en-têtes et un extrait de déchiffrement. Rust et Go disposent de générateurs de leurres et de snippets séparés via la CLI, mais ne sont pas encore couverts par `protect --platform native` de bout en bout.

Après compilation, utilisez les options de stripping propres à votre chaîne, conservez les symboles en privé et testez sur chaque OS/architecture. O-LLVM ou Tigress nécessitent une intégration spécifique au compilateur ; Shield ne prétend pas les exécuter.
