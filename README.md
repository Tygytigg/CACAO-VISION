# CACAO-VISION — Plateforme de supervision (rôle M4)

Application web + base de données pour la **gestion des lots, la traçabilité et la supervision** de la station CACAO-VISION.
M2 (IA) et M3 (station) envoient leurs résultats par API ; l'opérateur supervise et valide dans l'interface.

> **Honnêteté des données (art. 9.4 du règlement)** : `scripts/seed_demo.py` et `scripts/simulate_station.py` créent des
> données **fictives** marquées `source='demo'` (badge rouge DÉMO dans l'interface). Ne jamais les présenter comme des résultats réels.

## Installation et lancement
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000
python scripts/seed_demo.py            # (option) lots fictifs pour tester l'interface
python scripts/simulate_station.py     # (option) simule la station M2/M3
python -m pytest -q                    # tests (13)
```
Variables d'environnement : `DATABASE_URL` (défaut SQLite local ; PostgreSQL : `postgresql+psycopg://user:mdp@hote/db`),
`STATION_API_KEY` (défaut `dev-station-key` — **à changer**), `BASE_URL` (contenu des QR codes), `MEDIA_DIR`, `SEUILS_PATH`.
`python scripts/export_schema.py` génère `schema_postgresql.sql`.

## Contrat d'API pour M2 / M3
En-tête obligatoire sur les routes station : `X-API-Key: <clé>`.

1. Créer un lot (interface web, ou `POST /api/lots`) → renvoie `code` (ex. `LOT-20270210-001`, c'est le contenu du QR).
2. `POST /api/lots/{code}/analyses` (JSON) :
```json
{"station_id":"station-1","n_feves":300,"n_normales":270,"n_moisies":6,"n_ardoisees":6,
 "n_cassees":12,"n_incertaines":6,"n_etrangeres":0,"modele_version":"cnn-0.1"}
```
   **Règle : normales + moisies + ardoisées + cassées + incertaines = n_feves**, sinon erreur 422.
   Les matières étrangères sont comptées à part (définition du pourcentage à confirmer avec un contrôleur).
3. `POST /api/analyses/{id}/image` (multipart, champ `fichier`, JPEG/PNG, 8 Mo max).

Autres routes : `GET /api/lots`, `GET /api/lots/{code}`, `POST /api/analyses/{id}/validation`,
`GET /api/lots/{code}/qr.png`, `GET /api/lots/{code}/report.pdf`, `GET /api/stats`, `GET /api/health`.
Documentation interactive automatique : `/docs`.

## Logique de grade (`app/grading.py` + `seuils.json`)
- Pourcentages calculés sur `n_feves`. Le grade n'est qu'une **proposition** ; la validation humaine fait foi.
- Statut `a_verifier` si : hors Grade I, ou incertaines > 5 %, ou humidité > 8 %.
- **Seuils à confirmer** : seuls Grade I (3 % moisies / 3 % ardoisées) et humidité 8 % viennent du rapport de Kassim, non vérifiés dans le guide ARS 1000. Grade II est laissé vide (`TODO`) et n'est jamais proposé tant qu'il n'est pas renseigné.

## Modèle de données
`lots` → `analyses` → `validations`, plus `evenements` (historique de traçabilité par lot).

## Ce qu'il reste à faire (checklist M4)
- [ ] Confirmer les seuils avec un contrôleur / le guide ARS 1000, renseigner Grade II.
- [ ] Brancher M2 (comptes par classe) et M3 (clé API station) ; fixer ensemble la définition des « incertaines ».
- [ ] Ajouter une authentification pour l'interface (aujourd'hui seules les routes station ont une clé).
- [ ] Déployer (Render/Railway/VPS) avec PostgreSQL et un `BASE_URL` public pour que les QR codes pointent au bon endroit.
- [ ] Remplacer les données de démo par des lots réels dès que la coopérative partenaire fournit des échantillons.
