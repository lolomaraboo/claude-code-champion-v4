"""
Module de gestion JSON pour import/export des données
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session

from models import (
    ProjectConfig, Task, BudgetItem, Material, ChecklistItem, JournalEntry,
    Base
)


class JSONHandler:
    """Gestionnaire d'import/export JSON pour le projet"""

    @staticmethod
    def serialize_datetime(dt: Optional[datetime]) -> Optional[str]:
        """Convertit datetime en string ISO"""
        return dt.isoformat() if dt else None

    @staticmethod
    def deserialize_datetime(dt_str: Optional[str]) -> Optional[datetime]:
        """Convertit string ISO en datetime"""
        if not dt_str:
            return None
        try:
            return datetime.fromisoformat(dt_str)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def model_to_dict(obj: Base) -> Dict[str, Any]:
        """
        Convertit un modèle SQLAlchemy en dictionnaire

        Args:
            obj: Instance du modèle

        Returns:
            Dictionnaire avec les données
        """
        data = {}
        for column in obj.__table__.columns:
            value = getattr(obj, column.name)

            # Gérer les datetimes
            if isinstance(value, datetime):
                value = JSONHandler.serialize_datetime(value)

            data[column.name] = value

        return data

    def export_project_config(self, session: Session) -> Optional[Dict[str, Any]]:
        """Exporte la configuration du projet"""
        config = session.query(ProjectConfig).first()
        if not config:
            return None
        return self.model_to_dict(config)

    def export_tasks(self, session: Session) -> List[Dict[str, Any]]:
        """Exporte toutes les tâches"""
        tasks = session.query(Task).all()
        return [self.model_to_dict(task) for task in tasks]

    def export_budget_items(self, session: Session) -> List[Dict[str, Any]]:
        """Exporte toutes les lignes de budget"""
        items = session.query(BudgetItem).all()
        return [self.model_to_dict(item) for item in items]

    def export_materials(self, session: Session) -> List[Dict[str, Any]]:
        """Exporte tous les matériaux"""
        materials = session.query(Material).all()
        return [self.model_to_dict(mat) for mat in materials]

    def export_checklist_items(self, session: Session) -> List[Dict[str, Any]]:
        """Exporte tous les items de checklist"""
        items = session.query(ChecklistItem).all()
        return [self.model_to_dict(item) for item in items]

    def export_journal_entries(self, session: Session) -> List[Dict[str, Any]]:
        """Exporte toutes les entrées du journal"""
        entries = session.query(JournalEntry).all()
        return [self.model_to_dict(entry) for entry in entries]

    def export_all(self, session: Session, output_path: str) -> Path:
        """
        Exporte toutes les données du projet en JSON

        Args:
            session: Session SQLAlchemy
            output_path: Chemin du fichier de sortie

        Returns:
            Path du fichier créé
        """
        data = {
            'export_date': datetime.now().isoformat(),
            'version': '1.0',
            'project_config': self.export_project_config(session),
            'tasks': self.export_tasks(session),
            'budget_items': self.export_budget_items(session),
            'materials': self.export_materials(session),
            'checklist_items': self.export_checklist_items(session),
            'journal_entries': self.export_journal_entries(session),
            'statistics': {
                'total_tasks': len(self.export_tasks(session)),
                'total_budget_items': len(self.export_budget_items(session)),
                'total_materials': len(self.export_materials(session)),
                'total_checklist_items': len(self.export_checklist_items(session)),
                'total_journal_entries': len(self.export_journal_entries(session))
            }
        }

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        return output_file

    def export_selective(
        self,
        session: Session,
        output_path: str,
        include_config: bool = True,
        include_tasks: bool = True,
        include_budget: bool = True,
        include_materials: bool = True,
        include_checklist: bool = True,
        include_journal: bool = True
    ) -> Path:
        """
        Exporte sélectivement certaines données

        Args:
            session: Session SQLAlchemy
            output_path: Chemin du fichier de sortie
            include_*: Booléens pour inclure ou non chaque section

        Returns:
            Path du fichier créé
        """
        data = {
            'export_date': datetime.now().isoformat(),
            'version': '1.0',
            'export_type': 'selective'
        }

        if include_config:
            data['project_config'] = self.export_project_config(session)

        if include_tasks:
            data['tasks'] = self.export_tasks(session)

        if include_budget:
            data['budget_items'] = self.export_budget_items(session)

        if include_materials:
            data['materials'] = self.export_materials(session)

        if include_checklist:
            data['checklist_items'] = self.export_checklist_items(session)

        if include_journal:
            data['journal_entries'] = self.export_journal_entries(session)

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        return output_file

    def import_all(
        self,
        session: Session,
        json_path: str,
        mode: str = 'add',
        skip_existing: bool = True
    ) -> Dict[str, int]:
        """
        Importe des données depuis un fichier JSON

        Args:
            session: Session SQLAlchemy
            json_path: Chemin du fichier JSON
            mode: 'add' (ajouter), 'replace' (remplacer tout), 'update' (mettre à jour)
            skip_existing: Si True, ignore les enregistrements avec même ID

        Returns:
            Dictionnaire avec les statistiques d'import
        """
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        stats = {
            'config': 0,
            'tasks': 0,
            'budget_items': 0,
            'materials': 0,
            'checklist_items': 0,
            'journal_entries': 0,
            'errors': 0
        }

        # Mode replace: supprimer toutes les données existantes
        if mode == 'replace':
            session.query(JournalEntry).delete()
            session.query(ChecklistItem).delete()
            session.query(Material).delete()
            session.query(BudgetItem).delete()
            session.query(Task).delete()
            session.query(ProjectConfig).delete()
            session.commit()

        # Importer la configuration
        if 'project_config' in data and data['project_config']:
            stats['config'] += self._import_project_config(
                session, data['project_config'], mode, skip_existing
            )

        # Importer les tâches
        if 'tasks' in data:
            stats['tasks'] += self._import_tasks(
                session, data['tasks'], mode, skip_existing
            )

        # Importer le budget
        if 'budget_items' in data:
            stats['budget_items'] += self._import_budget_items(
                session, data['budget_items'], mode, skip_existing
            )

        # Importer les matériaux
        if 'materials' in data:
            stats['materials'] += self._import_materials(
                session, data['materials'], mode, skip_existing
            )

        # Importer la checklist
        if 'checklist_items' in data:
            stats['checklist_items'] += self._import_checklist_items(
                session, data['checklist_items'], mode, skip_existing
            )

        # Importer le journal
        if 'journal_entries' in data:
            stats['journal_entries'] += self._import_journal_entries(
                session, data['journal_entries'], mode, skip_existing
            )

        session.commit()
        return stats

    def _import_project_config(
        self,
        session: Session,
        data: Dict[str, Any],
        mode: str,
        skip_existing: bool
    ) -> int:
        """Importe la configuration du projet"""
        try:
            # Convertir les datetimes
            for field in ['start_date', 'target_end_date', 'actual_end_date', 'created_at', 'updated_at']:
                if field in data:
                    data[field] = self.deserialize_datetime(data[field])

            existing = session.query(ProjectConfig).filter_by(id=data.get('id')).first()

            if existing and skip_existing and mode != 'update':
                return 0
            elif existing and mode == 'update':
                for key, value in data.items():
                    if key != 'id':
                        setattr(existing, key, value)
                return 1
            else:
                config = ProjectConfig(**data)
                session.add(config)
                return 1
        except Exception as e:
            print(f"Erreur import config: {e}")
            return 0

    def _import_tasks(
        self,
        session: Session,
        tasks_data: List[Dict[str, Any]],
        mode: str,
        skip_existing: bool
    ) -> int:
        """Importe les tâches"""
        count = 0
        for data in tasks_data:
            try:
                # Convertir les datetimes
                for field in ['start_date', 'end_date', 'created_at', 'updated_at', 'completed_at']:
                    if field in data:
                        data[field] = self.deserialize_datetime(data[field])

                existing = session.query(Task).filter_by(id=data.get('id')).first()

                if existing and skip_existing and mode != 'update':
                    continue
                elif existing and mode == 'update':
                    for key, value in data.items():
                        if key != 'id':
                            setattr(existing, key, value)
                    count += 1
                else:
                    task = Task(**data)
                    session.add(task)
                    count += 1
            except Exception as e:
                print(f"Erreur import tâche: {e}")
                continue

        return count

    def _import_budget_items(
        self,
        session: Session,
        items_data: List[Dict[str, Any]],
        mode: str,
        skip_existing: bool
    ) -> int:
        """Importe les lignes de budget"""
        count = 0
        for data in items_data:
            try:
                # Convertir les datetimes
                for field in ['payment_date', 'created_at', 'updated_at']:
                    if field in data:
                        data[field] = self.deserialize_datetime(data[field])

                existing = session.query(BudgetItem).filter_by(id=data.get('id')).first()

                if existing and skip_existing and mode != 'update':
                    continue
                elif existing and mode == 'update':
                    for key, value in data.items():
                        if key != 'id':
                            setattr(existing, key, value)
                    count += 1
                else:
                    item = BudgetItem(**data)
                    session.add(item)
                    count += 1
            except Exception as e:
                print(f"Erreur import budget: {e}")
                continue

        return count

    def _import_materials(
        self,
        session: Session,
        materials_data: List[Dict[str, Any]],
        mode: str,
        skip_existing: bool
    ) -> int:
        """Importe les matériaux"""
        count = 0
        for data in materials_data:
            try:
                # Convertir les datetimes
                for field in ['order_date', 'delivery_date', 'created_at', 'updated_at']:
                    if field in data:
                        data[field] = self.deserialize_datetime(data[field])

                existing = session.query(Material).filter_by(id=data.get('id')).first()

                if existing and skip_existing and mode != 'update':
                    continue
                elif existing and mode == 'update':
                    for key, value in data.items():
                        if key != 'id':
                            setattr(existing, key, value)
                    count += 1
                else:
                    material = Material(**data)
                    session.add(material)
                    count += 1
            except Exception as e:
                print(f"Erreur import matériau: {e}")
                continue

        return count

    def _import_checklist_items(
        self,
        session: Session,
        items_data: List[Dict[str, Any]],
        mode: str,
        skip_existing: bool
    ) -> int:
        """Importe les items de checklist"""
        count = 0
        for data in items_data:
            try:
                # Convertir les datetimes
                for field in ['completed_date', 'verified_date', 'created_at', 'updated_at']:
                    if field in data:
                        data[field] = self.deserialize_datetime(data[field])

                existing = session.query(ChecklistItem).filter_by(id=data.get('id')).first()

                if existing and skip_existing and mode != 'update':
                    continue
                elif existing and mode == 'update':
                    for key, value in data.items():
                        if key != 'id':
                            setattr(existing, key, value)
                    count += 1
                else:
                    item = ChecklistItem(**data)
                    session.add(item)
                    count += 1
            except Exception as e:
                print(f"Erreur import checklist: {e}")
                continue

        return count

    def _import_journal_entries(
        self,
        session: Session,
        entries_data: List[Dict[str, Any]],
        mode: str,
        skip_existing: bool
    ) -> int:
        """Importe les entrées du journal"""
        count = 0
        for data in entries_data:
            try:
                # Convertir les datetimes
                for field in ['date', 'created_at', 'updated_at']:
                    if field in data:
                        data[field] = self.deserialize_datetime(data[field])

                existing = session.query(JournalEntry).filter_by(id=data.get('id')).first()

                if existing and skip_existing and mode != 'update':
                    continue
                elif existing and mode == 'update':
                    for key, value in data.items():
                        if key != 'id':
                            setattr(existing, key, value)
                    count += 1
                else:
                    entry = JournalEntry(**data)
                    session.add(entry)
                    count += 1
            except Exception as e:
                print(f"Erreur import journal: {e}")
                continue

        return count

    def validate_json(self, json_path: str) -> Dict[str, Any]:
        """
        Valide un fichier JSON d'import

        Returns:
            Dictionnaire avec les résultats de validation
        """
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            results = {
                'valid': True,
                'errors': [],
                'warnings': [],
                'summary': {}
            }

            # Vérifier la version
            if 'version' not in data:
                results['warnings'].append("Pas de version spécifiée")

            # Compter les éléments
            for key in ['tasks', 'budget_items', 'materials', 'checklist_items', 'journal_entries']:
                if key in data and isinstance(data[key], list):
                    results['summary'][key] = len(data[key])

            # Vérifier la configuration
            if 'project_config' in data and data['project_config']:
                results['summary']['has_config'] = True

            return results

        except json.JSONDecodeError as e:
            return {
                'valid': False,
                'errors': [f"JSON invalide: {e}"],
                'warnings': [],
                'summary': {}
            }
        except Exception as e:
            return {
                'valid': False,
                'errors': [f"Erreur: {e}"],
                'warnings': [],
                'summary': {}
            }
