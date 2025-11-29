#!/usr/bin/env python3
"""
Script de test pour l'authentification et les permissions
"""
import requests
from requests.exceptions import RequestException

BASE_URL = "http://localhost:5001"

def test_authentication():
    """Test complet du système d'authentification"""

    print("=" * 60)
    print("🧪 TEST D'AUTHENTIFICATION - Chantier Studio Manager")
    print("=" * 60)

    session = requests.Session()

    # Test 1: Accès sans authentification
    print("\n1️⃣ Test: Accès à / sans authentification")
    try:
        response = session.get(f"{BASE_URL}/", allow_redirects=False)
        if response.status_code == 302 and 'login' in response.headers.get('Location', ''):
            print("   ✅ Redirection vers /login correcte")
        else:
            print(f"   ❌ Erreur: Status {response.status_code}")
    except RequestException as e:
        print(f"   ❌ Erreur: {e}")

    # Test 2: Accès à /tasks sans authentification
    print("\n2️⃣ Test: Accès à /tasks sans authentification")
    try:
        response = session.get(f"{BASE_URL}/tasks", allow_redirects=False)
        if response.status_code == 302 and 'login' in response.headers.get('Location', ''):
            print("   ✅ Redirection vers /login correcte")
        else:
            print(f"   ❌ Erreur: Status {response.status_code}")
    except RequestException as e:
        print(f"   ❌ Erreur: {e}")

    # Test 3: Login avec admin
    print("\n3️⃣ Test: Login avec compte admin")
    try:
        response = session.post(f"{BASE_URL}/login", data={
            'email': 'admin@chantier.fr',
            'password': 'admin',
            'remember': 'on'
        }, allow_redirects=False)

        if response.status_code == 302 and response.headers.get('Location', '').endswith('/'):
            print("   ✅ Login admin réussi")

            # Test 4: Accès au dashboard après login
            print("\n4️⃣ Test: Accès au dashboard après login")
            response = session.get(f"{BASE_URL}/")
            if response.status_code == 200 and 'Dashboard' in response.text:
                print("   ✅ Accès au dashboard OK")
            else:
                print(f"   ❌ Erreur: Status {response.status_code}")

            # Test 5: Accès à /users (admin uniquement)
            print("\n5️⃣ Test: Accès à /users (admin)")
            response = session.get(f"{BASE_URL}/users")
            if response.status_code == 200 and 'Gestion des utilisateurs' in response.text:
                print("   ✅ Accès à la gestion des utilisateurs OK")
            else:
                print(f"   ❌ Erreur: Status {response.status_code}")

            # Test 6: Vérifier la liste des utilisateurs dans /tasks
            print("\n6️⃣ Test: Dropdown utilisateurs dans /tasks")
            response = session.get(f"{BASE_URL}/tasks")
            if response.status_code == 200:
                if 'Jean Dupont' in response.text or 'Marc Martin' in response.text:
                    print("   ✅ Dropdown utilisateurs présent dans /tasks")
                else:
                    print("   ⚠️  Dropdown utilisateurs non trouvé")
            else:
                print(f"   ❌ Erreur: Status {response.status_code}")

            # Logout
            print("\n7️⃣ Test: Logout")
            response = session.get(f"{BASE_URL}/logout", allow_redirects=False)
            if response.status_code == 302 and 'login' in response.headers.get('Location', ''):
                print("   ✅ Logout réussi")
            else:
                print(f"   ❌ Erreur: Status {response.status_code}")

        else:
            print(f"   ❌ Erreur: Status {response.status_code}")
            print(f"   Location: {response.headers.get('Location', 'N/A')}")
    except RequestException as e:
        print(f"   ❌ Erreur: {e}")

    # Test 8: Login avec ouvrier
    print("\n8️⃣ Test: Login avec compte ouvrier")
    session2 = requests.Session()
    try:
        response = session2.post(f"{BASE_URL}/login", data={
            'email': 'ouvrier@chantier.fr',
            'password': 'ouvrier123'
        }, allow_redirects=False)

        if response.status_code == 302:
            print("   ✅ Login ouvrier réussi")

            # Test 9: Accès à /users avec compte ouvrier (devrait être refusé)
            print("\n9️⃣ Test: Accès à /users avec compte ouvrier (devrait échouer)")
            response = session2.get(f"{BASE_URL}/users", allow_redirects=False)
            if response.status_code == 302:
                print("   ✅ Accès refusé correctement (redirection)")
            else:
                print(f"   ❌ Erreur: L'ouvrier peut accéder à /users ! Status {response.status_code}")
        else:
            print(f"   ❌ Erreur: Status {response.status_code}")
    except RequestException as e:
        print(f"   ❌ Erreur: {e}")

    print("\n" + "=" * 60)
    print("✅ Tests terminés")
    print("=" * 60)

if __name__ == '__main__':
    test_authentication()
