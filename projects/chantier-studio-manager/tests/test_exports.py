#!/usr/bin/env python3
"""
Script de test pour les fonctionnalités d'export (Excel, PDF)
"""
import requests
import os

BASE_URL = "http://localhost:5001"
EXPORT_DIR = "exports"

def test_exports():
    """Test complet des exports"""

    print("=" * 70)
    print("🧪 TEST DES EXPORTS - Chantier Studio Manager")
    print("=" * 70)

    # Créer le dossier d'export si nécessaire
    if not os.path.exists(EXPORT_DIR):
        os.makedirs(EXPORT_DIR)

    session = requests.Session()

    # Login avec admin
    print("\n1️⃣ Connexion en tant qu'admin...")
    response = session.post(f"{BASE_URL}/login", data={
        'email': 'admin@chantier.fr',
        'password': 'admin'
    }, allow_redirects=False)

    if response.status_code == 302:
        print("   ✅ Login réussi")
    else:
        print(f"   ❌ Erreur login: {response.status_code}")
        return

    # Test 1: Export Excel des tâches
    print("\n2️⃣ Test: Export Excel des tâches")
    try:
        response = session.get(f"{BASE_URL}/export/tasks/excel")
        if response.status_code == 200:
            filename = f"{EXPORT_DIR}/planning_taches_test.xlsx"
            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f"   ✅ Export réussi: {filename}")
            print(f"   📊 Taille: {len(response.content)} bytes")
        else:
            print(f"   ❌ Erreur: Status {response.status_code}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")

    # Test 2: Export Excel du budget
    print("\n3️⃣ Test: Export Excel du budget")
    try:
        response = session.get(f"{BASE_URL}/export/budget/excel")
        if response.status_code == 200:
            filename = f"{EXPORT_DIR}/budget_test.xlsx"
            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f"   ✅ Export réussi: {filename}")
            print(f"   📊 Taille: {len(response.content)} bytes")
        else:
            print(f"   ❌ Erreur: Status {response.status_code}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")

    # Test 3: Export Excel des matériaux
    print("\n4️⃣ Test: Export Excel des matériaux")
    try:
        response = session.get(f"{BASE_URL}/export/materials/excel")
        if response.status_code == 200:
            filename = f"{EXPORT_DIR}/materiaux_test.xlsx"
            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f"   ✅ Export réussi: {filename}")
            print(f"   📊 Taille: {len(response.content)} bytes")
        else:
            print(f"   ❌ Erreur: Status {response.status_code}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")

    # Test 4: Export PDF du rapport projet
    print("\n5️⃣ Test: Export PDF du rapport projet")
    try:
        response = session.get(f"{BASE_URL}/export/project/pdf")
        if response.status_code == 200:
            filename = f"{EXPORT_DIR}/rapport_projet_test.pdf"
            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f"   ✅ Export réussi: {filename}")
            print(f"   📊 Taille: {len(response.content)} bytes")
        else:
            print(f"   ❌ Erreur: Status {response.status_code}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")

    # Vérification des fichiers
    print("\n6️⃣ Vérification des fichiers générés")
    expected_files = [
        "planning_taches_test.xlsx",
        "budget_test.xlsx",
        "materiaux_test.xlsx",
        "rapport_projet_test.pdf"
    ]

    all_ok = True
    for filename in expected_files:
        filepath = f"{EXPORT_DIR}/{filename}"
        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            print(f"   ✅ {filename} ({size} bytes)")
        else:
            print(f"   ❌ {filename} manquant")
            all_ok = False

    print("\n" + "=" * 70)
    if all_ok:
        print("✅ Tous les tests d'export sont passés avec succès!")
        print(f"\nFichiers exportés dans le dossier: {EXPORT_DIR}/")
    else:
        print("⚠️  Certains tests ont échoué")
    print("=" * 70)


if __name__ == '__main__':
    test_exports()
