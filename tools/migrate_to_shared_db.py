#!/usr/bin/env python3
"""
Migration vers la base commune Camtel-Pulse + POSTrack.

Cree `shared/camtel_shared.db` a partir de :
  - POSTrack/backend/postrack.db  -> schema complet POSTrack (base)
  - Camtel-Pulse/backend/camtel_pulse.db -> donnees Camtel

Les tables `partners`, `dsm`, `pos` deviennent le referentiel unique
(partagees par les deux ORM). Les ids Camtel (UUID) sont remappes vers
des INTEGER auto-increment dans toutes les tables dependantes.

Usage : python tools/migrate_to_shared_db.py
Idempotent : reconstruit la base a chaque execution (backup du fichier
existant dans shared/camtel_shared.db.bak si present).
"""
import os
import shutil
import sqlite3
import sys
import uuid
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_CAMTEL = os.path.join(ROOT, 'Camtel-Pulse', 'backend', 'camtel_pulse.db')
SRC_POSTRACK = os.path.join(ROOT, 'POSTrack', 'backend', 'postrack.db')
DST_DIR = os.path.join(ROOT, 'shared')
DST = os.path.join(DST_DIR, 'camtel_shared.db')

# Tables Camtel copiees telles quelles (pas de da/dsm/pos : fusionnees).
CAMTEL_TABLES_COPY = [
    'centre', 'zone', 'role', 'poste', 'utilisateur',
    'vente_dsm_au_pos', 'stock', 'objectif_mensuel',
    'affectation_operationnel_partenaire', 'calendrier_achat',
    'prevision_journaliere', 'correction', 'demande_acces',
    'audit_log', 'table_snapshot', 'acht_journaliere',
]
# Colonnes Camtel contenant des FK vers da/dsm/pos (UUID -> int).
FK_MAP = {'da_id': 'da_map', 'dsm_id': 'dsm_map', 'pos_id': 'pos_map'}


def cols(con, table):
    return [r[1] for r in con.execute(f'PRAGMA table_info("{table}")')]


def table_exists(con, table):
    return con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone() is not None


def main():
    for p in (SRC_CAMTEL, SRC_POSTRACK):
        if not os.path.exists(p):
            sys.exit(f'Source introuvable : {p}')
    os.makedirs(DST_DIR, exist_ok=True)
    if os.path.exists(DST):
        shutil.copy2(DST, DST + '.bak')

    # 1. La base POSTrack fait foi pour le schema (tables vides de donnees
    #    metier, a l'exception de `users`).
    shutil.copy2(SRC_POSTRACK, DST)

    camtel = sqlite3.connect(SRC_CAMTEL)
    con = sqlite3.connect(DST)
    con.execute('PRAGMA foreign_keys = OFF')

    # 2. Colonnes supplementaires Camtel sur les tables partagees.
    alters = {
        'partners': [
            ('centre_id', 'VARCHAR(36)'), ('region', 'VARCHAR(100)'),
            ('code_zone', 'VARCHAR(50)'), ('objectif_mensuel', 'NUMERIC'),
            ('updated_at', 'DATETIME'),
        ],
        'dsm': [
            ('zone_id', 'VARCHAR(36)'), ('numero_telephone', 'VARCHAR(20)'),
            ('code_dsm', 'VARCHAR(50)'), ('code_zone', 'VARCHAR(50)'),
            ('raison_sociale', 'VARCHAR(150)'), ('adresse', 'VARCHAR(255)'),
            ('contact', 'VARCHAR(50)'), ('statut', 'VARCHAR(50)'),
            ('date_adhesion', 'DATE'), ('updated_at', 'DATETIME'),
        ],
        'pos': [
            ('zone_id', 'VARCHAR(36)'), ('numero_telephone', 'VARCHAR(20)'),
            ('code_dsm', 'VARCHAR(50)'), ('code_zone', 'VARCHAR(50)'),
            ('raison_sociale', 'VARCHAR(150)'), ('contact', 'VARCHAR(50)'),
            ('date_adhesion', 'DATE'),
        ],
    }
    for table, additions in alters.items():
        existing = set(cols(con, table))
        for name, decl in additions:
            if name not in existing:
                con.execute(f'ALTER TABLE "{table}" ADD COLUMN "{name}" {decl}')

    # 3. Tables de correspondance UUID Camtel -> id INTEGER partage.
    for m in ('da_map', 'dsm_map', 'pos_map'):
        con.execute(f'DROP TABLE IF EXISTS {m}')
        con.execute(f'CREATE TABLE {m} (old_id TEXT PRIMARY KEY, new_id INTEGER NOT NULL)')

    con.execute("ATTACH DATABASE ? AS camtel", (SRC_CAMTEL,))

    # 4. DA -> partners
    da_rows = con.execute('SELECT * FROM camtel.da ORDER BY created_at').fetchall()
    # colonnes source lues depuis la base camtel attachee
    da_cols = [r[1] for r in con.execute('PRAGMA camtel.table_info("da")')]
    idx = {c: i for i, c in enumerate(da_cols)}
    next_id = con.execute('SELECT COALESCE(MAX(id),0)+1 FROM partners').fetchone()[0]
    for r in da_rows:
        new_id = next_id
        next_id += 1
        con.execute(
            '''INSERT INTO partners
               (id, code, name, is_active, centre_id, region, code_zone,
                objectif_mensuel, master_sim_number, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
            (new_id, r[idx['code']], r[idx['nom']],
             1 if r[idx['active']] else 0, r[idx['centre_id']],
             r[idx['region']], r[idx['code_zone']],
             r[idx['objectif_mensuel']], r[idx['numero_sim']],
             r[idx['created_at']], r[idx['updated_at']]),
        )
        con.execute('INSERT INTO da_map VALUES (?,?)', (r[idx['id']], new_id))

    # 5. DSM -> dsm
    dsm_rows = con.execute('SELECT * FROM camtel.dsm ORDER BY created_at').fetchall()
    dsm_cols = [c[1] for c in con.execute('PRAGMA camtel.table_info("dsm")')]
    idx = {c: i for i, c in enumerate(dsm_cols)}
    next_id = con.execute('SELECT COALESCE(MAX(id),0)+1 FROM dsm').fetchone()[0]
    for r in dsm_rows:
        new_id = next_id
        next_id += 1
        partner_id = con.execute(
            'SELECT new_id FROM da_map WHERE old_id=?', (r[idx['da_id']],)
        ).fetchone()
        if not partner_id:
            continue
        matricule = f"CMS-{uuid.uuid4().hex[:10].upper()}"
        con.execute(
            '''INSERT INTO dsm
               (id, partner_id, matricule, full_name, zone, numero_telephone,
                code_dsm, code_zone, raison_sociale, adresse, contact, statut,
                date_adhesion, created_at, updated_at, zone_id)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (new_id, partner_id[0], matricule, r[idx['nom']], None,
             r[idx['numero_telephone']], r[idx['code_dsm']], r[idx['code_zone']],
             r[idx['raison_sociale']], r[idx['adresse']], r[idx['contact']],
             (r[idx['statut']] or 'actif').lower(), r[idx['date_adhesion']],
             r[idx['created_at']], r[idx['updated_at']], r[idx['zone_id']]),
        )
        con.execute('INSERT INTO dsm_map VALUES (?,?)', (r[idx['id']], new_id))

    # 6. POS -> pos
    pos_rows = con.execute('SELECT * FROM camtel.pos ORDER BY created_at').fetchall()
    pos_cols = [c[1] for c in con.execute('PRAGMA camtel.table_info("pos")')]
    idx = {c: i for i, c in enumerate(pos_cols)}
    next_id = con.execute('SELECT COALESCE(MAX(id),0)+1 FROM pos').fetchone()[0]
    statut_map = {'actif': 'ACTIF', 'suspendu': 'SUSPENDU',
                  'inactif': 'FERME', 'ferme': 'FERME'}
    for r in pos_rows:
        new_id = next_id
        next_id += 1
        dsm_ref = con.execute(
            'SELECT new_id FROM dsm_map WHERE old_id=?', (r[idx['dsm_id']],)
        ).fetchone()
        if not dsm_ref:
            continue
        dsm_new = dsm_ref[0]
        partner_id = con.execute(
            'SELECT partner_id FROM dsm WHERE id=?', (dsm_new,)
        ).fetchone()[0]
        statut = statut_map.get((r[idx['statut']] or 'actif').lower(), 'ACTIF')
        date_creation = r[idx['date_adhesion']] or (r[idx['created_at']] or '')[:10]
        date_expiration = f"{int(date_creation[:4]) + 1}{date_creation[4:]}" if date_creation else None
        code_pos = r[idx['code_pos']] or f'POS-{new_id}'
        con.execute(
            '''INSERT INTO pos
               (id, code_pos, name, address, zone, partner_id, dsm_id,
                type_pos, status, stock_initial, stock_actuel,
                date_creation, date_expiration, created_at, updated_at,
                zone_id, numero_telephone, code_dsm, code_zone,
                raison_sociale, contact, date_adhesion)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (new_id, code_pos, r[idx['nom']], r[idx['adresse']], None,
             partner_id, dsm_new, 'NOUVEAU', statut, 0, 0,
             date_creation, date_expiration,
             r[idx['created_at']], r[idx['updated_at']],
             r[idx['zone_id']], r[idx['numero_telephone']],
             r[idx['code_dsm']], r[idx['code_zone']],
             r[idx['raison_sociale']], r[idx['contact']],
             r[idx['date_adhesion']]),
        )
        con.execute('INSERT INTO pos_map VALUES (?,?)', (r[idx['id']], new_id))

    # 7. Copie des autres tables Camtel (schema + donnees), puis
    #    remappage des colonnes FK da_id/dsm_id/pos_id.
    for table in CAMTEL_TABLES_COPY:
        row = con.execute(
            "SELECT sql FROM camtel.sqlite_master WHERE type='table' AND name=?",
            (table,)
        ).fetchone()
        if not row:
            continue
        if not table_exists(con, table):
            # La table `da` Camtel est renommee `partners` dans la base
            # commune : on reecrit les REFERENCES `da`/"da"/da du DDL importe.
            import re
            ddl = re.sub(r'REFERENCES\s+[`"\[]?da(?![\w])[`"\]]?', 'REFERENCES "partners"', row[0])
            con.execute(ddl)
        src_cols = [c[1] for c in con.execute(f'PRAGMA camtel.table_info("{table}")')]
        dst_cols = set(cols(con, table))
        common = [c for c in src_cols if c in dst_cols]
        collist = ','.join(f'"{c}"' for c in common)
        con.execute(f'INSERT INTO "{table}" ({collist}) SELECT {collist} FROM camtel."{table}"')

    # Remappage generique des FK + references polymorphes (entite_id).
    remap_cols = {
        'utilisateur': ['da_id', 'dsm_id', 'pos_id'],
        'vente_dsm_au_pos': ['dsm_id', 'pos_id'],
        'stock': ['da_id', 'dsm_id', 'pos_id'],
        'objectif_mensuel': ['da_id', 'dsm_id', 'pos_id'],
        'affectation_operationnel_partenaire': ['da_id'],
        'calendrier_achat': ['da_id', 'dsm_id', 'pos_id'],
        'prevision_journaliere': ['da_id', 'dsm_id', 'pos_id'],
        'correction': ['pos_id'],
        'acht_journaliere': ['da_id', 'dsm_id'],
        'audit_log': ['entite_id'],
        'table_snapshot': ['entite_id'],
    }
    for table, fk_cols in remap_cols.items():
        if not table_exists(con, table):
            continue
        table_cols = set(cols(con, table))
        for fk in fk_cols:
            if fk not in table_cols:
                continue
            for map_name in ('da_map', 'dsm_map', 'pos_map'):
                con.execute(
                    f'''UPDATE "{table}" SET "{fk}" = (
                            SELECT m.new_id FROM {map_name} m
                            WHERE CAST(m.old_id AS TEXT) = CAST("{table}"."{fk}" AS TEXT))
                        WHERE "{fk}" IN (SELECT old_id FROM {map_name})'''
                )

    # 8. Synchronisation des utilisateurs dans les deux sens.
    role_map = {
        'admin': 'ADMIN', 'administrateur': 'ADMIN', 'super admin': 'ADMIN',
        'super administrateur': 'ADMIN', 'support informatique': 'ADMIN',
        'manager': 'MANAGER',
        'chef operationnel': 'CHEF_OPERATIONNEL', 'chef': 'CHEF_OPERATIONNEL',
        'operationnel': 'OPERATIONNEL', 'agent': 'OPERATIONNEL',
    }
    # Camtel -> POSTrack (users)
    users_existing = {r[0].lower() for r in con.execute('SELECT email FROM users')}
    u_rows = con.execute('''
        SELECT u.id, u.matricule, u.nom_complet, u.email, u.mot_de_passe,
               u.statut, u.da_id, u.dsm_id, u.created_at, r.libelle
        FROM camtel.utilisateur u LEFT JOIN camtel.role r ON r.id = u.role_id
    ''').fetchall()
    for u in u_rows:
        (_, matricule, nom, email, pwd, statut, da_id, dsm_id, created_at, libelle) = u
        if (email or '').lower() in users_existing:
            continue
        role = role_map.get((libelle or '').strip().lower(), 'OPERATIONNEL')
        partner_id = con.execute(
            'SELECT new_id FROM da_map WHERE old_id=?', (da_id,)).fetchone()
        dsm_new = con.execute(
            'SELECT new_id FROM dsm_map WHERE old_id=?', (dsm_id,)).fetchone()
        con.execute(
            '''INSERT INTO users (username, email, hashed_password, full_name,
                   role, is_active, partner_id, dsm_id, created_at)
               VALUES (?,?,?,?,?,?,?,?,?)''',
            (matricule, email, pwd, nom, role,
             1 if statut == 'actif' else 0,
             partner_id[0] if partner_id else None,
             dsm_new[0] if dsm_new else None, created_at),
        )
        users_existing.add((email or '').lower())

    # POSTrack -> Camtel (utilisateur)
    util_existing = {r[0].lower() for r in con.execute('SELECT email FROM utilisateur')}
    role_ids = {r[1].strip().lower(): r[0] for r in con.execute('SELECT id, libelle FROM role')}
    role_fallback = next(iter(role_ids.values()))
    post_users = con.execute(
        'SELECT id, username, email, hashed_password, full_name, role, is_active, partner_id, dsm_id FROM users'
    ).fetchall()
    now = datetime.utcnow().isoformat(' ')
    for pu in post_users:
        (uid, username, email, pwd, full_name, role, is_active,
         partner_id, dsm_id) = pu
        if (email or '').lower() in util_existing:
            continue
        role_lib = {
            'ADMIN': 'admin', 'MANAGER': 'manager',
            'CHEF_OPERATIONNEL': 'chef operationnel',
            'OPERATIONNEL': 'operationnel',
        }.get(role, 'operationnel')
        role_id = role_ids.get(role_lib, role_fallback)
        con.execute(
            '''INSERT INTO utilisateur
               (id, role_id, centre_id, da_id, dsm_id, matricule, nom_complet,
                email, mot_de_passe, statut, must_change_password,
                created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (str(uuid.uuid4()), role_id, None, partner_id, dsm_id,
             f'POST-{uid}', full_name or username, email, pwd,
             'actif' if is_active else 'inactif', 0, now, now),
        )
        util_existing.add((email or '').lower())

    # Normalisation des dates au format YYYY-MM-DD attendu par POSTrack.
    con.execute("UPDATE pos SET date_creation=substr(date_creation,1,10), date_expiration=substr(date_expiration,1,10)")
    con.execute("UPDATE pos SET date_adhesion=substr(date_adhesion,1,10) WHERE date_adhesion IS NOT NULL")
    con.execute("UPDATE dsm SET date_adhesion=substr(date_adhesion,1,10) WHERE date_adhesion IS NOT NULL")
    con.execute("UPDATE partners SET contract_start_date=substr(contract_start_date,1,10) WHERE contract_start_date IS NOT NULL")

    # 9. Marqueur de migration.
    con.execute('CREATE TABLE IF NOT EXISTS _shared_migration (id INTEGER PRIMARY KEY, applied_at TEXT)')
    con.execute('INSERT OR REPLACE INTO _shared_migration (id, applied_at) VALUES (1, ?)',
                (datetime.utcnow().isoformat(' '),))

    con.commit()
    stats = {
        'partners': con.execute('SELECT COUNT(*) FROM partners').fetchone()[0],
        'dsm': con.execute('SELECT COUNT(*) FROM dsm').fetchone()[0],
        'pos': con.execute('SELECT COUNT(*) FROM pos').fetchone()[0],
        'utilisateur': con.execute('SELECT COUNT(*) FROM utilisateur').fetchone()[0],
        'users': con.execute('SELECT COUNT(*) FROM users').fetchone()[0],
    }
    con.close()
    camtel.close()
    print('Base commune creee :', DST)
    print('Stats :', stats)
    print('Backup eventuel :', DST + '.bak')


if __name__ == '__main__':
    main()
