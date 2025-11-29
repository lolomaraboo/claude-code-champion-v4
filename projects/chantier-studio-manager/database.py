"""
Gestion de la base de données pour le Chantier Studio Manager
"""
import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
import yaml

from models import Base, ProjectConfig


class Database:
    """Gestionnaire de base de données"""

    def __init__(self, db_path: str = None):
        """
        Initialise la connexion à la base de données

        Args:
            db_path: Chemin vers le fichier de base de données
        """
        if db_path is None:
            # Charger depuis config.yaml
            config_path = Path(__file__).parent / "config.yaml"
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    db_path = config.get('database', {}).get('path', '.studio_chantier.db')
            else:
                db_path = '.studio_chantier.db'

        # Chemin absolu
        if not os.path.isabs(db_path):
            db_path = os.path.join(os.getcwd(), db_path)

        self.db_path = db_path
        self.engine = create_engine(f'sqlite:///{db_path}', echo=False)
        self.SessionLocal = sessionmaker(bind=self.engine)

    def init_db(self) -> None:
        """Initialise les tables de la base de données"""
        Base.metadata.create_all(bind=self.engine)
        print(f"✅ Base de données initialisée : {self.db_path}")

    def get_session(self) -> Generator[Session, None, None]:
        """Retourne une session de base de données"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_or_create_project_config(self, session: Session) -> ProjectConfig:
        """Récupère ou crée la configuration du projet"""
        config = session.query(ProjectConfig).first()
        if not config:
            config = ProjectConfig(
                project_name="Mon Studio d'Enregistrement",
                project_description="Construction d'un studio d'enregistrement professionnel",
                status="PLANNING"
            )
            session.add(config)
            session.commit()
        return config

    def backup(self, backup_path: str = None) -> str:
        """Crée une sauvegarde de la base de données"""
        import shutil
        from datetime import datetime

        if backup_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_dir = Path(__file__).parent / "backups"
            backup_dir.mkdir(exist_ok=True)
            backup_path = backup_dir / f"studio_chantier_{timestamp}.db"

        shutil.copy2(self.db_path, backup_path)
        return str(backup_path)

    def restore(self, backup_path: str) -> None:
        """Restaure une sauvegarde de la base de données"""
        import shutil

        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Fichier de sauvegarde introuvable : {backup_path}")

        shutil.copy2(backup_path, self.db_path)
        print(f"✅ Base de données restaurée depuis : {backup_path}")


# Instance globale
_db_instance = None


def get_db() -> Database:
    """Retourne l'instance globale de la base de données"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance


def init_database(db_path: str = None) -> Database:
    """Initialise et retourne la base de données"""
    global _db_instance
    _db_instance = Database(db_path)
    _db_instance.init_db()
    return _db_instance
