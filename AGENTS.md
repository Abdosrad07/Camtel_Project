# Camtel-New — notes projet

## Architecture

Monorepo unifiant deux modules backend + un frontend React/Vite :

- `Camtel-Pulse/` — backend finance (Node.js/Express/Sequelize), port 5000
- `POSTrack/` — backend technique (FastAPI/SQLAlchemy), port 8000
- `frontend/` — application unifiee : `/finance` et `/tech` (Vite proxy
  `/api/finance` -> :5000, `/api/tech` -> :8000)
- `shared/` — base SQLite commune `camtel_shared.db`

## Base de donnees commune

Les deux backends partagent `shared/camtel_shared.db` :

- `partners` = ex-table `da` Camtel (source de verite pour l'identite
  partenaire ; Finance est prioritaire en cas de conflit)
- `dsm`, `pos` = tables partagees (schema POSTrack enrichi des colonnes
  Camtel : `code_dsm`, `code_zone`, `raison_sociale`, `statut`, etc.)
- `utilisateur` (Camtel, UUID) et `users` (POSTrack, int) sont
  synchronises dans les deux sens par :
  - `Camtel-Pulse/backend/src/services/postrackSyncService.js`
  - `POSTrack/backend/app/services/user_sync_service.py`
- Les ids `da`/`dsm`/`pos` Camtel (UUID) sont remappes en INTEGER dans
  toutes les tables dependantes ; les tables `da_map`/`dsm_map`/`pos_map`
  de la base commune conservent la correspondance.

### Recreation de la base

```
python tools/migrate_to_shared_db.py
```

Lit `Camtel-Pulse/backend/camtel_pulse.db` + `POSTrack/backend/postrack.db`,
reconstruit `shared/camtel_shared.db` (backup `.bak` automatique).
Les fichiers `.db` sont ignores par git : la base doit etre regeneree
apres un clone frais.

### Particularites

- Sequelize ecrit les DATETIME avec le suffixe ` +00:00` ; le dialecte
  sqlite de SQLAlchemy est patche dans `POSTrack/backend/app/core/database.py`
  pour tolerer les deux formats.
- Les FK `REFERENCES da` des tables Camtel copiees sont reecrites vers
  `partners` par le script de migration.

## Commandes

- Backend finance : `cd Camtel-Pulse/backend && npm run dev` (:5000)
- Backend tech : `cd POSTrack/backend && python -m uvicorn app.main:app --port 8000`
- Frontend : `cd frontend && npm run dev` (:5173)
- Tests finance : `cd Camtel-Pulse/backend && npm test`
  (necessite `scripts/prepareTestDatabase.js`, copie la base commune)
