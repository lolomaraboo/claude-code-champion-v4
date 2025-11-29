"""
Script pour initialiser la base de données complète
"""
import sys
from pathlib import Path

# Ajouter le répertoire parent au path
sys.path.insert(0, str(Path(__file__).parent))

from database import init_database

def main():
    """Initialiser toutes les tables de la base de données"""
    print("🚀 Initialisation de la base de données...")

    # Initialiser la base de données (crée toutes les tables)
    db = init_database()

    print("\n✅ Base de données initialisée avec succès !")
    print(f"📍 Fichier: {db.db_path}")
    print("\n💡 Utilisez 'python3 init_users.py' pour créer les utilisateurs par défaut")

if __name__ == '__main__':
    main()
