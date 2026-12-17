"""
Initialisation du moteur SQLAlchemy et de la session.

Le projet cible MySQL en production (voir README) mais fonctionne aussi
directement avec SQLite pour le developpement et la demonstration, sans
installation supplementaire : il suffit de ne pas modifier DATABASE_URL
dans le fichier .env.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

# --- Base commune Camtel-Pulse -------------------------------------------
# La base SQLite partagee est aussi ecrite par Sequelize (Camtel), qui
# stocke les DATETIME avec le suffixe ' +00:00'. Le processeur sqlite de
# SQLAlchemy ne parse pas ce format : on le patch pour tolerer les deux
# representations ('YYYY-MM-DD HH:MM:SS[.ffffff]' et suffixe ' +00:00'/'Z').
if settings.DATABASE_URL.startswith("sqlite"):
    import sqlalchemy.dialects.sqlite.base as _sqlite_base

    _orig_dt_processor = _sqlite_base.DATETIME.result_processor

    def _tolerant_dt_processor(self, dialect, coltype):
        proc = _orig_dt_processor(self, dialect, coltype)

        def _wrap(value):
            if isinstance(value, str):
                v = value.strip()
                if v.endswith('+00:00'):
                    v = v[:-6].strip()
                elif v.endswith('Z'):
                    v = v[:-1]
                if v != value:
                    value = v
            return proc(value) if proc is not None else value

        return _wrap

    _sqlite_base.DATETIME.result_processor = _tolerant_dt_processor

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependance FastAPI fournissant une session DB par requete."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
