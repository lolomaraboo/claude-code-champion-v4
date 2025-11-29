"""
Tests basiques pour Chantier Studio Manager
"""
import pytest
import sys
from pathlib import Path
import tempfile
import os

# Ajouter le répertoire parent au path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import Database, init_database
from models import ProjectConfig, Task, BudgetItem, Material, ChecklistItem, JournalEntry
from modules import ProjectPlanner, BudgetManager, MaterialsDatabase, Checklist, Journal


@pytest.fixture
def temp_db():
    """Crée une base de données temporaire pour les tests"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name

    db = init_database(db_path)
    yield db

    # Cleanup
    os.unlink(db_path)


class TestDatabase:
    """Tests de la base de données"""

    def test_init_database(self, temp_db):
        """Test d'initialisation de la base"""
        assert temp_db is not None
        assert os.path.exists(temp_db.db_path)

    def test_create_project_config(self, temp_db):
        """Test de création de config projet"""
        with next(temp_db.get_session()) as session:
            config = ProjectConfig(
                project_name="Test Studio",
                project_description="Test project",
                status="PLANNING"
            )
            session.add(config)
            session.commit()

            # Vérifier
            saved_config = session.query(ProjectConfig).first()
            assert saved_config is not None
            assert saved_config.project_name == "Test Studio"


class TestProjectPlanner:
    """Tests du module Planning"""

    def test_create_task(self, temp_db):
        """Test de création de tâche"""
        planner = ProjectPlanner()

        with next(temp_db.get_session()) as session:
            task = planner.create_task(
                session,
                phase="Test Phase",
                title="Test Task",
                description="Test description",
                priority=1,
                estimated_days=5
            )

            assert task.id is not None
            assert task.phase == "Test Phase"
            assert task.title == "Test Task"
            assert task.status == "TODO"

    def test_update_task_status(self, temp_db):
        """Test de mise à jour de statut"""
        planner = ProjectPlanner()

        with next(temp_db.get_session()) as session:
            # Créer une tâche
            task = planner.create_task(session, "Phase", "Task")

            # Mettre à jour
            updated_task = planner.update_task_status(session, task.id, "IN_PROGRESS")

            assert updated_task.status == "IN_PROGRESS"

    def test_get_progress_stats(self, temp_db):
        """Test des statistiques de progression"""
        planner = ProjectPlanner()

        with next(temp_db.get_session()) as session:
            # Créer quelques tâches
            planner.create_task(session, "Phase1", "Task1")
            planner.create_task(session, "Phase1", "Task2")
            task3 = planner.create_task(session, "Phase2", "Task3")

            # Compléter une tâche
            planner.update_task_status(session, task3.id, "COMPLETED")

            # Vérifier les stats
            stats = planner.get_progress_stats(session)
            assert stats['total'] == 3
            assert stats['completed'] == 1
            assert stats['todo'] == 2
            assert stats['completion_rate'] == pytest.approx(33.33, rel=0.01)


class TestBudgetManager:
    """Tests du module Budget"""

    def test_add_budget_item(self, temp_db):
        """Test d'ajout de ligne de budget"""
        manager = BudgetManager()

        with next(temp_db.get_session()) as session:
            item = manager.add_budget_item(
                session,
                category="Matériaux",
                description="Test material",
                estimated_cost=1000.0
            )

            assert item.id is not None
            assert item.category == "Matériaux"
            assert item.estimated_cost == 1000.0
            assert item.actual_cost == 0.0

    def test_update_actual_cost(self, temp_db):
        """Test de mise à jour du coût réel"""
        manager = BudgetManager()

        with next(temp_db.get_session()) as session:
            # Créer un item
            item = manager.add_budget_item(
                session, "Matériaux", "Test", 1000.0
            )

            # Mettre à jour le coût réel
            updated = manager.update_actual_cost(
                session, item.id, 950.0, paid=True
            )

            assert updated.actual_cost == 950.0
            assert updated.paid is True

    def test_get_budget_summary(self, temp_db):
        """Test du résumé budgétaire"""
        manager = BudgetManager()

        with next(temp_db.get_session()) as session:
            # Créer quelques items
            manager.add_budget_item(session, "Cat1", "Item1", 1000.0)
            manager.add_budget_item(session, "Cat1", "Item2", 500.0)
            item3 = manager.add_budget_item(session, "Cat2", "Item3", 750.0)

            # Payer un item
            manager.update_actual_cost(session, item3.id, 750.0, paid=True)

            # Vérifier le résumé
            summary = manager.get_budget_summary(session)
            assert summary['total_estimated'] == 2250.0
            assert summary['total_actual'] == 750.0
            assert summary['total_paid'] == 750.0


class TestMaterialsDatabase:
    """Tests du module Matériaux"""

    def test_add_material(self, temp_db):
        """Test d'ajout de matériau"""
        materials_db = MaterialsDatabase()

        with next(temp_db.get_session()) as session:
            material = materials_db.add_material(
                session,
                category="Isolation",
                name="Laine de roche",
                quantity_needed=100,
                unit="m²",
                unit_price=15.0
            )

            assert material.id is not None
            assert material.name == "Laine de roche"
            assert material.quantity_needed == 100
            assert material.total_cost == 1500.0

    def test_order_and_delivery(self, temp_db):
        """Test de commande et livraison"""
        materials_db = MaterialsDatabase()

        with next(temp_db.get_session()) as session:
            # Créer un matériau
            material = materials_db.add_material(
                session, "Cat", "Material", 100, "m²"
            )

            # Commander
            materials_db.update_order_status(session, material.id, quantity_ordered=100)

            # Livrer
            delivered = materials_db.update_delivery_status(
                session, material.id, 100, delivered=True
            )

            assert delivered.quantity_ordered == 100
            assert delivered.quantity_received == 100
            assert delivered.delivered is True


class TestChecklist:
    """Tests du module Checklist"""

    def test_add_item(self, temp_db):
        """Test d'ajout d'item checklist"""
        checklist = Checklist()

        with next(temp_db.get_session()) as session:
            item = checklist.add_item(
                session,
                category="SAFETY",
                title="Test safety check",
                is_mandatory=True,
                verification_required=True
            )

            assert item.id is not None
            assert item.category == "SAFETY"
            assert item.is_mandatory is True
            assert item.is_completed is False

    def test_mark_completed_and_verified(self, temp_db):
        """Test de complétion et vérification"""
        checklist = Checklist()

        with next(temp_db.get_session()) as session:
            # Créer un item
            item = checklist.add_item(
                session, "SAFETY", "Check", verification_required=True
            )

            # Marquer comme complété
            completed = checklist.mark_completed(session, item.id, completed_by="John")
            assert completed.is_completed is True
            assert completed.completed_by == "John"

            # Vérifier
            verified = checklist.mark_verified(session, item.id, verified_by="Inspector")
            assert verified.verified is True
            assert verified.verified_by == "Inspector"


class TestJournal:
    """Tests du module Journal"""

    def test_add_entry(self, temp_db):
        """Test d'ajout d'entrée journal"""
        journal = Journal()

        with next(temp_db.get_session()) as session:
            entry = journal.add_entry(
                session,
                title="Test Entry",
                content="Test content",
                entry_type="NOTE",
                weather="Sunny"
            )

            assert entry.id is not None
            assert entry.title == "Test Entry"
            assert entry.entry_type == "NOTE"
            assert entry.weather == "Sunny"

    def test_get_journal_stats(self, temp_db):
        """Test des statistiques du journal"""
        journal = Journal()

        with next(temp_db.get_session()) as session:
            # Créer quelques entrées
            journal.add_entry(session, "Entry 1", "Content 1", entry_type="NOTE")
            journal.add_entry(session, "Entry 2", "Content 2", entry_type="ISSUE")
            journal.add_entry(session, "Entry 3", "Content 3", entry_type="NOTE")

            stats = journal.get_journal_stats(session)
            assert stats['total_entries'] == 3
            assert stats['by_type']['NOTE'] == 2
            assert stats['by_type']['ISSUE'] == 1


def test_full_workflow(temp_db):
    """Test d'un workflow complet"""
    # Créer la config du projet
    with next(temp_db.get_session()) as session:
        config = ProjectConfig(
            project_name="Mon Studio",
            total_budget=10000.0,
            status="PLANNING"
        )
        session.add(config)
        session.commit()

    # Créer une tâche
    planner = ProjectPlanner()
    with next(temp_db.get_session()) as session:
        task = planner.create_task(session, "Phase1", "Installation isolation")

    # Ajouter un budget pour cette tâche
    budget = BudgetManager()
    with next(temp_db.get_session()) as session:
        budget_item = budget.add_budget_item(
            session, "Matériaux", "Isolation", 1500.0, task_id=task.id
        )

    # Ajouter un matériau
    materials = MaterialsDatabase()
    with next(temp_db.get_session()) as session:
        material = materials.add_material(
            session, "Isolation", "Laine de roche", 50, "m²", unit_price=15.0
        )

    # Ajouter une entrée journal
    journal = Journal()
    with next(temp_db.get_session()) as session:
        entry = journal.add_entry(
            session, "Début travaux", "Démarrage de l'isolation",
            entry_type="PROGRESS", task_id=task.id
        )

    # Vérifier que tout est lié
    assert task.id is not None
    assert budget_item.task_id == task.id
    assert entry.task_id == task.id


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
