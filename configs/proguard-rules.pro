# shield - Règles ProGuard/R8 pour Android
# Ne jamais obfusquer les points d'entrée publics (Activity, Service, BroadcastReceiver, etc.)
-keep class * extends android.app.Activity
-keep class * extends android.app.Application
-keep class * extends android.app.Service
-keep class * extends android.content.BroadcastReceiver
-keep class * extends android.content.ContentProvider

# Conserver les classes de modèle (sérialisation JSON, etc.)
-keepclassmembers class * {
    android.content.Context mContext;
}

# Supprimer les logs et debug en release
-assumenosideeffects class android.util.Log {
    int ***;
}