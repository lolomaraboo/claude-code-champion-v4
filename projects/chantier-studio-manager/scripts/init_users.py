"""
Script pour initialiser la table des utilisateurs et créer un admin par défaut
"""
from database import get_db
from models import Base, User

def init_users():
    """Initialiser la table users et créer un admin"""
    db = get_db()

    # Créer les tables si elles n'existent pas
    print("📦 Création de la table users...")
    Base.metadata.create_all(db.engine)

    with next(db.get_session()) as session:
        # Vérifier si un admin existe déjà
        admin = session.query(User).filter_by(role='ADMIN').first()

        if admin:
            print(f"✅ Admin existant trouvé: {admin.email}")
        else:
            # Créer l'admin par défaut
            admin = User(
                email='admin@chantier.fr',
                name='Administrateur',
                phone='',
                role='ADMIN'
            )
            admin.set_password('admin')
            session.add(admin)
            session.commit()

            print(f"✅ Administrateur créé:")
            print(f"   Email: {admin.email}")
            print(f"   Mot de passe: admin")
            print(f"   Rôle: {admin.role}")

        # Créer des utilisateurs de test
        test_users = [
            {
                'email': 'chef@chantier.fr',
                'name': 'Jean Dupont',
                'phone': '06 12 34 56 78',
                'role': 'CHEF',
                'password': 'chef123'
            },
            {
                'email': 'ouvrier@chantier.fr',
                'name': 'Marc Martin',
                'phone': '06 98 76 54 32',
                'role': 'OUVRIER',
                'password': 'ouvrier123'
            },
            {
                'email': 'fournisseur@chantier.fr',
                'name': 'Société Matériaux Pro',
                'phone': '01 23 45 67 89',
                'role': 'FOURNISSEUR',
                'password': 'fournisseur123'
            }
        ]

        for user_data in test_users:
            existing = session.query(User).filter_by(email=user_data['email']).first()
            if not existing:
                user = User(
                    email=user_data['email'],
                    name=user_data['name'],
                    phone=user_data['phone'],
                    role=user_data['role']
                )
                user.set_password(user_data['password'])
                session.add(user)
                print(f"✅ Utilisateur créé: {user_data['email']} ({user_data['role']})")
            else:
                print(f"   Utilisateur existant: {user_data['email']}")

        session.commit()

    print("\n🎉 Initialisation terminée !")
    print("\n📝 Comptes disponibles:")
    print("   • Admin:        admin@chantier.fr / admin")
    print("   • Chef:         chef@chantier.fr / chef123")
    print("   • Ouvrier:      ouvrier@chantier.fr / ouvrier123")
    print("   • Fournisseur:  fournisseur@chantier.fr / fournisseur123")

if __name__ == '__main__':
    init_users()
