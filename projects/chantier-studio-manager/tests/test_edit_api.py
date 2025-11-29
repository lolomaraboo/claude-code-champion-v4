#!/usr/bin/env python3
"""
Script de test pour les API d'édition
Teste toutes les opérations CRUD via l'API web
"""
import requests
import time

BASE_URL = "http://localhost:5001"

def test_checklist_toggle():
    """Test: Toggle checklist item"""
    print("\n1️⃣ Test: Toggle checklist item")
    print("-" * 50)

    # Trouver un item de checklist
    response = requests.get(f"{BASE_URL}/")
    if response.status_code == 200:
        # Toggle item #1
        response = requests.post(
            f"{BASE_URL}/api/checklist/1/toggle",
            headers={"Content-Type": "application/json"}
        )

        if response.status_code == 200:
            data = response.json()
            print(f"✅ Checklist item #1 toggled: is_completed = {data.get('is_completed')}")
            return True
        else:
            print(f"❌ Erreur: {response.status_code}")
            return False
    return False


def test_create_journal_entry():
    """Test: Créer une entrée journal"""
    print("\n2️⃣ Test: Créer entrée journal")
    print("-" * 50)

    entry_data = {
        "title": "Test depuis API",
        "content": "Cette entrée a été créée via l'API REST pour tester l'édition.",
        "entry_type": "NOTE",
        "author": "Test Script"
    }

    response = requests.post(
        f"{BASE_URL}/api/journal",
        json=entry_data,
        headers={"Content-Type": "application/json"}
    )

    if response.status_code == 201:
        data = response.json()
        print(f"✅ Journal entry créée: ID = {data.get('id')}")
        return True
    else:
        print(f"❌ Erreur: {response.status_code} - {response.text}")
        return False


def test_update_task_status():
    """Test: Mettre à jour le statut d'une tâche"""
    print("\n3️⃣ Test: Mettre à jour statut tâche")
    print("-" * 50)

    # Mettre tâche #1 en IN_PROGRESS
    response = requests.put(
        f"{BASE_URL}/api/tasks/1",
        json={"status": "IN_PROGRESS"},
        headers={"Content-Type": "application/json"}
    )

    if response.status_code == 200:
        data = response.json()
        if data.get('success'):
            print("✅ Tâche #1 mise à jour: status = IN_PROGRESS")

            # Remettre en COMPLETED après 2 secondes
            time.sleep(2)
            response = requests.put(
                f"{BASE_URL}/api/tasks/1",
                json={"status": "COMPLETED"},
                headers={"Content-Type": "application/json"}
            )

            if response.status_code == 200:
                print("✅ Tâche #1 complétée: status = COMPLETED")
                return True
    else:
        print(f"❌ Erreur: {response.status_code}")
        return False

    return False


def test_create_budget_item():
    """Test: Créer un item budget"""
    print("\n4️⃣ Test: Créer item budget")
    print("-" * 50)

    budget_data = {
        "category": "Test",
        "description": "Item de test créé via API",
        "estimated_cost": 1500.00,
        "actual_cost": None,
        "paid": False
    }

    response = requests.post(
        f"{BASE_URL}/api/budget",
        json=budget_data,
        headers={"Content-Type": "application/json"}
    )

    if response.status_code == 201:
        data = response.json()
        item_id = data.get('id')
        print(f"✅ Budget item créé: ID = {item_id}")

        # Supprimer l'item de test après
        time.sleep(1)
        response = requests.delete(f"{BASE_URL}/api/budget/{item_id}")
        if response.status_code == 200:
            print(f"✅ Budget item #{item_id} supprimé (cleanup)")
            return True
    else:
        print(f"❌ Erreur: {response.status_code}")
        return False

    return False


def main():
    """Exécuter tous les tests"""
    print("=" * 50)
    print("🧪 TEST DES API D'ÉDITION")
    print("=" * 50)

    # Vérifier que le serveur est accessible
    try:
        response = requests.get(BASE_URL, timeout=2)
        if response.status_code != 200:
            print(f"❌ Serveur non accessible sur {BASE_URL}")
            return
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return

    print(f"✅ Serveur accessible sur {BASE_URL}")

    # Exécuter les tests
    results = []
    results.append(("Toggle checklist", test_checklist_toggle()))
    time.sleep(1)

    results.append(("Create journal entry", test_create_journal_entry()))
    time.sleep(1)

    results.append(("Update task status", test_update_task_status()))
    time.sleep(1)

    results.append(("Create/Delete budget item", test_create_budget_item()))

    # Résumé
    print("\n" + "=" * 50)
    print("📊 RÉSUMÉ DES TESTS")
    print("=" * 50)

    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")

    total = len(results)
    passed = sum(1 for _, success in results if success)

    print(f"\n🎯 Résultat: {passed}/{total} tests réussis")

    if passed == total:
        print("✅ Tous les tests sont passés !")
    else:
        print(f"⚠️ {total - passed} test(s) échoué(s)")


if __name__ == '__main__':
    main()
