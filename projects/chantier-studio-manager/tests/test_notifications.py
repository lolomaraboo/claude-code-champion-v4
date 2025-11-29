#!/usr/bin/env python3
"""
Script pour créer des données de test qui déclencheront des notifications
"""
from database import get_db
from models import Task, Material, BudgetItem
from datetime import datetime, timedelta

def create_test_data():
    """Crée des données de test pour les notifications"""

    print("=" * 70)
    print("🧪 CRÉATION DE DONNÉES DE TEST POUR NOTIFICATIONS")
    print("=" * 70)

    db = get_db()

    with next(db.get_session()) as session:
        # 1. Créer une tâche proche de l'échéance (2 jours)
        print("\n1️⃣ Création d'une tâche urgente...")
        urgent_task = Task(
            phase="Tests",
            title="Tâche urgente - Test notification",
            description="Cette tâche a une échéance dans 2 jours pour tester les rappels",
            status="IN_PROGRESS",
            priority=1,
            assigned_to="Jean Dupont",  # Chef de chantier
            start_date=datetime.now() - timedelta(days=5),
            end_date=datetime.now() + timedelta(days=2),  # Dans 2 jours
            estimated_duration_days=7
        )
        session.add(urgent_task)
        print(f"   ✅ Tâche créée: '{urgent_task.title}'")
        print(f"   📅 Échéance: {urgent_task.end_date.strftime('%d/%m/%Y')}")

        # 2. Créer un matériau avec stock bas
        print("\n2️⃣ Création d'un matériau en stock bas...")
        low_stock_material = Material(
            category="Test Notifications",
            name="Laine de roche - Test alerte stock",
            description="Matériau de test pour alerte stock bas",
            quantity_needed=100,
            unit="m²",
            quantity_ordered=50,
            quantity_received=50,
            quantity_used=45,
            stock_current=5,  # Stock actuel très bas
            stock_minimum=20,  # Minimum requis
            unit_price=15.50,
            supplier="Fournisseur Test",
            supplier_contact="test@fournisseur.fr"
        )
        session.add(low_stock_material)
        print(f"   ✅ Matériau créé: '{low_stock_material.name}'")
        print(f"   📦 Stock actuel: {low_stock_material.stock_current} {low_stock_material.unit}")
        print(f"   ⚠️  Stock minimum: {low_stock_material.stock_minimum} {low_stock_material.unit}")
        print(f"   🚨 ALERTE: Stock inférieur au minimum!")

        # 3. Créer des items de budget avec dépassement
        print("\n3️⃣ Création d'items de budget en dépassement...")

        # Item 1 - dépassement léger
        budget_item_1 = BudgetItem(
            category="Matériaux Test",
            description="Isolant acoustique - Test budget",
            estimated_cost=5000.00,
            actual_cost=5600.00,  # +12% dépassement
            paid=True
        )
        session.add(budget_item_1)

        # Item 2 - dépassement important
        budget_item_2 = BudgetItem(
            category="Matériaux Test",
            description="Plaques de plâtre - Test budget",
            estimated_cost=3000.00,
            actual_cost=3500.00,  # +16.7% dépassement
            paid=False
        )
        session.add(budget_item_2)

        print(f"   ✅ Items de budget créés")
        print(f"   💰 Catégorie 'Matériaux Test':")
        print(f"      - Estimé: 8 000.00 €")
        print(f"      - Réel: 9 100.00 €")
        print(f"      - Dépassement: +1 100.00 € (+13.75%)")
        print(f"   🚨 ALERTE: Dépassement > 10%!")

        session.commit()

        print("\n" + "=" * 70)
        print("✅ Données de test créées avec succès!")
        print("=" * 70)

        print("\n📋 RÉSUMÉ DES ALERTES ATTENDUES:")
        print("   1. Rappel de tâche pour 'Jean Dupont' (chef@chantier.fr)")
        print("   2. Alerte stock bas pour admins (admin@chantier.fr)")
        print("   3. Alerte budget pour admins (admin@chantier.fr)")
        print("\n💡 Connectez-vous en tant qu'admin et cliquez sur 'Vérifier maintenant'")
        print("   sur le Dashboard pour déclencher les notifications.")


if __name__ == '__main__':
    create_test_data()
