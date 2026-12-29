# Listener honeytokens

Serveur HTTP sans dépendance qui enregistre uniquement les signalements que votre code lui envoie explicitement. Il n'expose aucune architecture publique de l'application.

```bash
export LISTENER_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
HITS_FILE=./hits.json LISTENER_HOST=127.0.0.1 python3 server.py
```

- `POST /api/hit` : signalement JSON, limité à 16 KiB et une requête par seconde et par IP.
- `GET /api/hits` et `GET /api/stats` : en-tête `X-Admin-Token`.
- `GET /dashboard` : saisie du token administrateur dans la page, jamais injecté dans le HTML.
- `GET /health` : disponibilité.

Ne publiez jamais `hits.json`, ni les journaux d'IP. Les signalements non authentifiés sont falsifiables ; ne les utilisez pas pour bannir automatiquement une adresse.
