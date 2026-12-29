# Android

Copiez les modules Kotlin dans le package et les sourcesets appropriés, adaptez leur directive `package`, puis référencez le registre depuis votre `Application`.

Activez R8 en release avec `proguard-rules.pro`. Conservez les règles nécessaires à la réflexion, à JNI et à la sérialisation. Testez l'APK/AAB signé sur appareils réels. Les signaux d'émulateur et de débogueur sont des heuristiques et ne doivent pas à eux seuls bloquer un utilisateur.
