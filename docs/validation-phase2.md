# Phase 2 : validation d'ARTEX (03/12/2026)

Code testé : commit `835a999` (code applicatif identique à `61a0f88`).

## Preuves
- `e2e` : https://github.com/fastliffe-glitch/artex/actions/runs/47203607782
  46/46 contrôles API et Docker ; 11 pages sur iPhone 13 émulé (WebKit), 0 problème détecté.
  Contrôles : connexion, pas de défilement horizontal de page, pas d'erreur JavaScript.
- Détail des contrôles : `scripts/e2e/smoke.py` et `scripts/e2e/iphone.py`.

## Non validé
- iPhone et Safari réels ; qualité visuelle (captures dans l'artefact `iphone-screenshots`, 14 jours).
- Agents IA avec un vrai modèle (aucune clé LLM), tâches, scans, notifications, MCP.
- Actions d'écriture des pages ; tenue dans la durée ; sauvegarde et restauration.
- Rôles : un seul compte administrateur (`ARTEX`), aucun système de rôles.

## Audit statique
- Imports internes du frontend (`@/` et relatifs) : aucun cassé sur 1080.
- Appels d'API : 12 des 271 chemins extraits non appariés automatiquement ; tous portent un
  suffixe de requête construit par interpolation (vérifié à la lecture de leur forme, pas un par un en exécution).
- Liens relatifs de README, OPS et ARCHITECTURE : aucun cassé.
- Seul fichier suivi vide : `screenshots/.gitkeep` (voulu).
- Variables lues mais non documentées : ARTEX_BTW_MAX_OUTPUT_TOKENS, ARTEX_CAPABILITY_STRICT,
  ARTEX_FINGERPRINT_PROBES, ARTEX_GATE_CONSTANT_N, ARTEX_LLM_STREAM, ARTEX_SWEEP_LOOP_N
  (ARTEX_SEAL_TEST_HELPER sert aux tests).

## Secrets nécessaires
- `POSTGRES_PASSWORD` : obligatoire.
- `ARTEX_SECRET_KEY` : si `keys/` n'est pas persistant.
- Clé LLM (`ANTHROPIC_API_KEY` ou `OPENAI_API_KEY`) : pour les agents ; peut se saisir dans l'interface.
Le mot de passe d'exemple `change-me-please` doit être remplacé avant tout démarrage.

## Render : pas de déploiement préparé
- Un service web Render serait public ; la console pilote des outils offensifs avec un seul compte.
- Les disques persistants exigent un service payant et une seule instance
  (https://render.com/docs/disks) ; ARTEX utilise `data/` et `keys/`, plus PostgreSQL.
- Le serveur refuse de démarrer en root si l'isolation des agents échoue ; non testé sur Render.
- La politique de test d'intrusion de Render ne dit rien des cibles tierces
  (https://render.com/docs/penetration-testing) : à confirmer auprès d'eux.

Recommandation : serveur Linux avec Docker Compose et accès privé par Tailscale.
