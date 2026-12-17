"""Synchronisation des comptes utilisateurs vers Camtel-Pulse.

La base SQLite est partagee : les ecritures POSTrack sur `users` sont
repercutees dans `utilisateur` (Camtel) en best-effort. Le hash bcrypt
est compatible dans les deux sens, le role est mappe sur les libelles
Camtel et partner_id/dsm_id pointent directement sur les tables
partagees `partners`/`dsm`.
"""
import uuid
from datetime import datetime

from sqlalchemy import text

ROLE_TO_LIBELLE = {
    "ADMIN": "Admin",
    "MANAGER": "Manager",
    "CHEF_OPERATIONNEL": "Chef Operationnel",
    "OPERATIONNEL": "Operationnel",
}


def _now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _role_value(user) -> str:
    role = getattr(user, "role", None)
    return getattr(role, "value", role) or "OPERATIONNEL"


def _find_role_id(db, libelle: str):
    row = db.execute(
        text("SELECT id FROM role WHERE lower(libelle)=lower(:l) LIMIT 1"),
        {"l": libelle},
    ).fetchone()
    if row:
        return row[0]
    return db.execute(text("SELECT id FROM role LIMIT 1")).fetchone()[0]


def _statut(user) -> str:
    return "actif" if getattr(user, "is_active", True) else "inactif"


def sync_user_to_camtel(db, user) -> None:
    """Cree ou met a jour la ligne `utilisateur` correspondant a `user`."""
    try:
        email = (user.email or "").strip()
        if not email:
            return
        now = _now()
        exists = db.execute(
            text("SELECT 1 FROM utilisateur WHERE lower(email)=lower(:e) LIMIT 1"),
            {"e": email},
        ).fetchone()
        if exists:
            db.execute(
                text(
                    """UPDATE utilisateur
                       SET statut=:s, nom_complet=:n, da_id=:da, dsm_id=:dsm,
                           mot_de_passe=:pwd, updated_at=:now
                       WHERE lower(email)=lower(:e)"""
                ),
                {
                    "s": _statut(user),
                    "n": user.full_name or user.username,
                    "da": user.partner_id,
                    "dsm": user.dsm_id,
                    "pwd": user.hashed_password,
                    "now": now,
                    "e": email,
                },
            )
        else:
            role_id = _find_role_id(db, ROLE_TO_LIBELLE.get(_role_value(user), "Operationnel"))
            db.execute(
                text(
                    """INSERT INTO utilisateur
                       (id, role_id, centre_id, da_id, dsm_id, matricule,
                        nom_complet, email, mot_de_passe, statut,
                        must_change_password, created_at, updated_at)
                       VALUES (:id,:rid,NULL,:da,:dsm,:mat,:nom,:email,:pwd,:stat,0,:now,:now)"""
                ),
                {
                    "id": str(uuid.uuid4()),
                    "rid": role_id,
                    "da": user.partner_id,
                    "dsm": user.dsm_id,
                    "mat": (user.username or email)[:50],
                    "nom": (user.full_name or user.username or email)[:150],
                    "email": email[:150],
                    "pwd": user.hashed_password,
                    "stat": _statut(user),
                    "now": now,
                },
            )
        db.commit()
    except Exception:
        # La synchro ne doit jamais faire echouer l'operation principale.
        db.rollback()
