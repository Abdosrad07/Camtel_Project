# Camtel Pulse – Application unifiée

Application React frontend unifiant **Camtel-Pulse** (volet financier) et **POSTrack** (volet technique),
chaque module communiquant avec son propre backend et sa propre base de données.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│  Frontend (React 18 + Vite 6 + TS + Tailwind 4 + React 7)   │
│  Port: 5174  (Vite dev) / proxy vers les backends            │
└──────────────────────────────────────────────────────────────┘
           │ proxy /api/finance  │ proxy /api/tech
           ▼                     ▼
┌──────────────────────┐  ┌──────────────────────┐
│  Camtel-Pulse                       │
│  Express + Sequelize (SQLite)       │
│  Port: 5000                         │
│  Base: camtel_pulse.db              │
└──────────────────────┘  ┌──────────────────────┐
                         │  POSTrack            │
                         │  FastAPI + SQLAlchemy  │
                         │  Port: 8000          │
                         │  Base: postrack.db   │
                         └──────────────────────┘
```

## Structure du projet

```
frontend/
├── src/
│   ├── api/
│   │   ├── finance.ts  → client Camtel-Pulse (/api/finance)
│   │   └── tech.ts     → client POSTrack (/api/tech)
│   ├── auth/
│   │   └── authState.tsx  → AuthProvider centralisé
│   ├── components/
│   │   ├── NavLink/NavLink.tsx  → NavLink avec contrôles de module
│   │   └── Layout/              → Header, Sidebar, Layout
│   ├── pages/
│   │   ├── LoginPage.tsx        → page de connexion
│   │   ├── DashboardPage.tsx    → tableau de bord
│   │   ├── FinanceDetailPage.tsx → volet financier détaillé
│   │   ├── TechDetailPage.tsx   → volet technique détaillé
│   │   ├── FinanceModule.tsx    → module financier
│   │   └── TechModule.tsx       → module technique
│   ├── App.tsx                  → routeur principal
│   └── main.tsx                 → point d'entrée
├── vite.config.ts               → proxy vers les backends
├── tsconfig.json
└── package.json
```

## Configuration des backends

### Camtel-Pulse (volet financier)

- **Port** : `5000`
- **Base de données** : `camtel_pulse.db` (SQLite)
- **Points d'entrée** : `Camtel-Pulse/backend/src/app.js`
- **Check health** : `GET http://localhost:5000/health` → `{"ok":true,...}`

### POSTrack (volet technique)

- **Port** : `8000`
- **Base de données** : `postrack.db` (SQLite)
- **Points d'entrée** : `POSTrack/backend/app/main.py`
- **Check health** : `GET http://localhost:8000/health` → `{"status":"healthy"}`

## Démarrage

### 1. Installer les dépendances

```bash
# Frontend
cd frontend
npm install

# Camtel-Pulse (backend Node)
cd ../Camtel-Pulse/backend
npm install

# POSTrack (backend Python)
cd ../POSTrack/backend
# Vérifier les versions de pydantic
pip install -q --force-reinstall "pydantic>=2.9.2,<3.0.0" "pydantic-core>=2.46.4"
```

### 2. Lancer les backends

```bash
# Camtel-Pulse
cd ../Camtel-Pulse/backend
npm run dev

# POSTrack
cd ../POSTrack/backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 3. Lancer le frontend

```bash
cd frontend
npm run dev
```

L'application est accessible sur `http://localhost:5174` (ou le port indiqué par Vite).

> **Note** : Le proxy Vite gère automatiquement `/api/finance` → `http://localhost:5000`
> et `/api/tech` → `http://localhost:8000`. Aucune configuration CORS côté frontend n'est nécessaire.

## Authentification

- **Centralisée** sur Camtel-Pulse : le login gère les deux modules via le paramètre `module`.
- **POSTrack** garde sa propre base d'utilisateurs (`postrack.db`) avec `username`/`password` et JWT HS256.
- **Table de correspondance** : `user_link` pour relier un compte Camtel à un compte POSTrack.
- **Rôles** :
  - Camtel : `ADMIN`, `AGENT`, `CHEF_OPE`, `MANAGER`, `OPERATIONNEL`, `SUPER_ADMIN`
  - POSTrack : `ADMIN`, `MANAGER`, `CHEF_OPERATIONNEL`, `OPERATIONNEL`

### Comptes par défaut

- **Camtel-Pulse** : `ADM-001` / mot de passe défini côté backend
- **POSTrack** : `admin@postrack.local` / `admin123` (créé manuellement car la base partait vide)

## Navigation et contrôles d'accès

### Rôles qui peuvent accéder au volet financier
`SUPER_ADMIN`, `ADMIN`, `MANAGER`, `CHEF_OPE`, `OPERATIONNEL`

### Rôles qui peuvent accéder au volet technique
`SUPER_ADMIN`, `ADMIN`, `MANAGER`, `CHEF_OPE`

Les contrôles sont effectués côté frontend par `useAuth().canAccessModule(module)` et vérifiés à nouveau côté backend.

## Tests

```bash
# Vérifier la compilation TypeScript
cd frontend
npx tsc --noEmit

# Vérifier que les deux backends répondent
curl http://localhost:5000/health
curl http://localhost:8000/health
```

## Licence

Propriétaire.
