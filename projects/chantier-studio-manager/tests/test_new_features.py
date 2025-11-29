"""
Tests pour les nouvelles fonctionnalités: Graphiques et Import/Export JSON
"""
import pytest
import json
from pathlib import Path
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base, ProjectConfig, Task, BudgetItem, Material, ChecklistItem
from utils.visualizer import ProjectVisualizer
from utils.json_handler import JSONHandler


@pytest.fixture
def session():
    """Crée une session de test en mémoire"""
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Ajouter des données de test
    config = ProjectConfig(
        project_name="Test Studio",
        project_description="Studio de test",
        status="IN_PROGRESS",
        total_budget=50000.0
    )
    session.add(config)

    # Tâches
    for i in range(5):
        task = Task(
            phase="Phase Test",
            title=f"Tâche {i+1}",
            status="COMPLETED" if i < 2 else "TODO",
            priority=i % 5 + 1
        )
        session.add(task)

    # Budget
    for i in range(3):
        budget_item = BudgetItem(
            category="Matériaux",
            description=f"Item {i+1}",
            estimated_cost=1000.0 * (i+1),
            actual_cost=900.0 * (i+1)
        )
        session.add(budget_item)

    # Matériaux
    for i in range(3):
        material = Material(
            category="Isolation acoustique",
            name=f"Matériau {i+1}",
            quantity_needed=100.0,
            quantity_ordered=50.0,
            quantity_received=25.0,
            unit="m²"
        )
        session.add(material)

    # Checklist
    for i in range(4):
        checklist_item = ChecklistItem(
            category="ACOUSTIC",
            title=f"Item checklist {i+1}",
            is_completed=i < 2
        )
        session.add(checklist_item)

    session.commit()
    yield session
    session.close()


class TestVisualizer:
    """Tests pour le module de visualisation"""

    def test_visualizer_creation(self, tmp_path):
        """Test de création du visualiseur"""
        output_dir = tmp_path / "graphs"
        visualizer = ProjectVisualizer(str(output_dir))
        assert visualizer.output_dir.exists()

    def test_task_completion_graph(self, session, tmp_path):
        """Test de génération du graphique des tâches"""
        visualizer = ProjectVisualizer(str(tmp_path))
        graph_path = visualizer.task_completion_by_phase(session, "test_tasks")

        assert graph_path is not None
        assert graph_path.exists()
        assert graph_path.suffix == '.png'

    def test_budget_overview_graph(self, session, tmp_path):
        """Test de génération du graphique budget"""
        visualizer = ProjectVisualizer(str(tmp_path))
        graph_path = visualizer.budget_overview(session, "test_budget")

        assert graph_path is not None
        assert graph_path.exists()

    def test_materials_status_graph(self, session, tmp_path):
        """Test de génération du graphique matériaux"""
        visualizer = ProjectVisualizer(str(tmp_path))
        graph_path = visualizer.materials_status(session, "test_materials")

        assert graph_path is not None
        assert graph_path.exists()

    def test_checklist_progress_graph(self, session, tmp_path):
        """Test de génération du graphique checklist"""
        visualizer = ProjectVisualizer(str(tmp_path))
        graph_path = visualizer.checklist_progress(session, "test_checklist")

        assert graph_path is not None
        assert graph_path.exists()

    def test_generate_all_graphs(self, session, tmp_path):
        """Test de génération de tous les graphiques"""
        visualizer = ProjectVisualizer(str(tmp_path))
        graphs = visualizer.generate_all_graphs(session)

        assert len(graphs) > 0
        for graph in graphs:
            assert graph.exists()

    def test_empty_data_graphs(self, tmp_path):
        """Test graphiques avec données vides"""
        # Session vide
        engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        empty_session = Session()

        visualizer = ProjectVisualizer(str(tmp_path))
        graphs = visualizer.generate_all_graphs(empty_session)

        # Doit retourner une liste, même vide
        assert isinstance(graphs, list)

        empty_session.close()

    def test_graph_as_bytes(self, session):
        """Test de génération de graphique en bytes"""
        visualizer = ProjectVisualizer()
        graph_bytes = visualizer.get_graph_as_bytes(session, 'tasks_by_phase')

        if graph_bytes:  # Si données disponibles
            assert isinstance(graph_bytes, bytes)
            assert len(graph_bytes) > 0


class TestJSONHandler:
    """Tests pour le gestionnaire JSON"""

    def test_json_handler_creation(self):
        """Test de création du handler"""
        handler = JSONHandler()
        assert handler is not None

    def test_export_all(self, session, tmp_path):
        """Test d'export complet"""
        handler = JSONHandler()
        output_path = tmp_path / "export_test.json"

        result_path = handler.export_all(session, str(output_path))

        assert Path(result_path).exists()

        # Vérifier le contenu
        with open(result_path, 'r') as f:
            data = json.load(f)

        assert 'export_date' in data
        assert 'version' in data
        assert 'project_config' in data
        assert 'tasks' in data
        assert 'budget_items' in data
        assert 'materials' in data
        assert 'checklist_items' in data
        assert 'statistics' in data

        # Vérifier les statistiques
        stats = data['statistics']
        assert stats['total_tasks'] == 5
        assert stats['total_budget_items'] == 3
        assert stats['total_materials'] == 3
        assert stats['total_checklist_items'] == 4

    def test_export_selective(self, session, tmp_path):
        """Test d'export sélectif"""
        handler = JSONHandler()
        output_path = tmp_path / "export_selective.json"

        result_path = handler.export_selective(
            session,
            str(output_path),
            include_tasks=True,
            include_budget=False,
            include_materials=False,
            include_checklist=False,
            include_journal=False
        )

        with open(result_path, 'r') as f:
            data = json.load(f)

        assert 'tasks' in data
        assert 'budget_items' not in data
        assert 'materials' not in data

    def test_import_all_add_mode(self, session, tmp_path):
        """Test d'import en mode add"""
        handler = JSONHandler()

        # Exporter d'abord
        export_path = tmp_path / "test_export.json"
        handler.export_all(session, str(export_path))

        # Créer une nouvelle session
        engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        new_session = Session()

        # Importer
        stats = handler.import_all(new_session, str(export_path), mode='add')

        assert stats['tasks'] == 5
        assert stats['budget_items'] == 3
        assert stats['materials'] == 3
        assert stats['checklist_items'] == 4

        # Vérifier que les données sont bien importées
        tasks = new_session.query(Task).all()
        assert len(tasks) == 5

        new_session.close()

    def test_import_all_replace_mode(self, session, tmp_path):
        """Test d'import en mode replace"""
        handler = JSONHandler()

        # Exporter
        export_path = tmp_path / "test_export.json"
        handler.export_all(session, str(export_path))

        # Modifier la session (ajouter des données)
        task = Task(phase="Extra Phase", title="Extra Task", status="TODO")
        session.add(task)
        session.commit()

        # Avant replace: 6 tâches
        assert session.query(Task).count() == 6

        # Import en mode replace
        stats = handler.import_all(session, str(export_path), mode='replace')

        # Après replace: 5 tâches (comme dans l'export)
        assert session.query(Task).count() == 5

    def test_validate_json(self, session, tmp_path):
        """Test de validation de fichier JSON"""
        handler = JSONHandler()

        # Créer un export valide
        export_path = tmp_path / "valid_export.json"
        handler.export_all(session, str(export_path))

        # Valider
        validation = handler.validate_json(str(export_path))

        assert validation['valid'] is True
        assert len(validation['errors']) == 0
        assert 'summary' in validation
        assert validation['summary']['total_tasks'] == 5

    def test_validate_invalid_json(self, tmp_path):
        """Test de validation avec JSON invalide"""
        handler = JSONHandler()

        # Créer un fichier JSON invalide
        invalid_path = tmp_path / "invalid.json"
        with open(invalid_path, 'w') as f:
            f.write("{ invalid json }")

        validation = handler.validate_json(str(invalid_path))

        assert validation['valid'] is False
        assert len(validation['errors']) > 0

    def test_datetime_serialization(self):
        """Test de sérialisation/désérialisation des datetime"""
        handler = JSONHandler()

        now = datetime.now()
        serialized = handler.serialize_datetime(now)
        assert isinstance(serialized, str)

        deserialized = handler.deserialize_datetime(serialized)
        assert isinstance(deserialized, datetime)
        assert deserialized.date() == now.date()

    def test_datetime_none_handling(self):
        """Test de gestion des datetime None"""
        handler = JSONHandler()

        assert handler.serialize_datetime(None) is None
        assert handler.deserialize_datetime(None) is None
        assert handler.deserialize_datetime("") is None

    def test_model_to_dict(self, session):
        """Test de conversion modèle -> dict"""
        handler = JSONHandler()

        task = session.query(Task).first()
        task_dict = handler.model_to_dict(task)

        assert isinstance(task_dict, dict)
        assert 'id' in task_dict
        assert 'phase' in task_dict
        assert 'title' in task_dict
        assert 'status' in task_dict


class TestIntegration:
    """Tests d'intégration des fonctionnalités"""

    def test_export_then_import_preserves_data(self, session, tmp_path):
        """Test que export puis import préserve les données"""
        handler = JSONHandler()

        # Récupérer les données originales
        original_tasks = session.query(Task).count()
        original_budget = session.query(BudgetItem).count()

        # Exporter
        export_path = tmp_path / "full_export.json"
        handler.export_all(session, str(export_path))

        # Créer nouvelle session et importer
        engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        new_session = Session()

        handler.import_all(new_session, str(export_path))

        # Vérifier
        assert new_session.query(Task).count() == original_tasks
        assert new_session.query(BudgetItem).count() == original_budget

        new_session.close()

    def test_graphs_and_json_workflow(self, session, tmp_path):
        """Test du workflow complet: données -> graphiques -> export JSON"""
        # Générer des graphiques
        visualizer = ProjectVisualizer(str(tmp_path / "graphs"))
        graphs = visualizer.generate_all_graphs(session)
        assert len(graphs) > 0

        # Exporter en JSON
        handler = JSONHandler()
        json_path = tmp_path / "project.json"
        handler.export_all(session, str(json_path))
        assert json_path.exists()

        # Valider le JSON
        validation = handler.validate_json(str(json_path))
        assert validation['valid'] is True


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
