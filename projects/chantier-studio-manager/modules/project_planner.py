"""
Module 1: Gestionnaire de Projet et Planning
Gestion des tâches, phases et dépendances du chantier
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
import json

from models import Task, TaskStatus
from database import get_db

console = Console()


class ProjectPlanner:
    """Gestionnaire de projet et planning"""

    def __init__(self):
        self.db = get_db()

    def create_task(
        self,
        session: Session,
        phase: str,
        title: str,
        description: str = None,
        priority: int = 3,
        estimated_days: int = None,
        start_date: datetime = None,
        dependencies: List[int] = None,
        assigned_to: str = None
    ) -> Task:
        """Crée une nouvelle tâche"""
        task = Task(
            phase=phase,
            title=title,
            description=description,
            priority=priority,
            estimated_duration_days=estimated_days,
            start_date=start_date,
            dependencies=json.dumps(dependencies) if dependencies else None,
            assigned_to=assigned_to,
            status="TODO"
        )
        session.add(task)
        session.commit()
        return task

    def update_task_status(
        self,
        session: Session,
        task_id: int,
        status: str
    ) -> Task:
        """Met à jour le statut d'une tâche"""
        task = session.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise ValueError(f"Tâche #{task_id} introuvable")

        task.status = status
        task.updated_at = datetime.now()

        if status == "COMPLETED":
            task.completed_at = datetime.now()
            # Calculer la durée réelle
            if task.start_date:
                task.actual_duration_days = (datetime.now() - task.start_date).days

        session.commit()
        return task

    def get_tasks_by_phase(
        self,
        session: Session,
        phase: str = None,
        status: str = None
    ) -> List[Task]:
        """Récupère les tâches par phase et/ou statut"""
        query = session.query(Task)

        if phase:
            query = query.filter(Task.phase == phase)
        if status:
            query = query.filter(Task.status == status)

        return query.order_by(Task.priority, Task.created_at).all()

    def get_task(self, session: Session, task_id: int) -> Optional[Task]:
        """Récupère une tâche par son ID"""
        return session.query(Task).filter(Task.id == task_id).first()

    def delete_task(self, session: Session, task_id: int) -> bool:
        """Supprime une tâche"""
        task = self.get_task(session, task_id)
        if task:
            session.delete(task)
            session.commit()
            return True
        return False

    def get_blocked_tasks(self, session: Session) -> List[Task]:
        """Récupère les tâches bloquées"""
        return session.query(Task).filter(Task.status == "BLOCKED").all()

    def check_dependencies(self, session: Session, task_id: int) -> Dict:
        """Vérifie si les dépendances d'une tâche sont satisfaites"""
        task = self.get_task(session, task_id)
        if not task or not task.dependencies:
            return {"satisfied": True, "pending": []}

        dependencies = json.loads(task.dependencies)
        pending = []

        for dep_id in dependencies:
            dep_task = self.get_task(session, dep_id)
            if dep_task and dep_task.status != "COMPLETED":
                pending.append({
                    "id": dep_id,
                    "title": dep_task.title,
                    "status": dep_task.status
                })

        return {
            "satisfied": len(pending) == 0,
            "pending": pending
        }

    def get_progress_stats(self, session: Session) -> Dict:
        """Calcule les statistiques de progression"""
        all_tasks = session.query(Task).all()
        total = len(all_tasks)

        if total == 0:
            return {
                "total": 0,
                "completed": 0,
                "in_progress": 0,
                "todo": 0,
                "blocked": 0,
                "completion_rate": 0.0
            }

        completed = len([t for t in all_tasks if t.status == "COMPLETED"])
        in_progress = len([t for t in all_tasks if t.status == "IN_PROGRESS"])
        todo = len([t for t in all_tasks if t.status == "TODO"])
        blocked = len([t for t in all_tasks if t.status == "BLOCKED"])

        return {
            "total": total,
            "completed": completed,
            "in_progress": in_progress,
            "todo": todo,
            "blocked": blocked,
            "completion_rate": (completed / total) * 100
        }

    def display_tasks(self, tasks: List[Task], title: str = "Tâches"):
        """Affiche les tâches dans un tableau formaté"""
        if not tasks:
            console.print(f"[yellow]Aucune tâche à afficher[/yellow]")
            return

        table = Table(title=title, show_header=True, header_style="bold magenta")
        table.add_column("ID", style="cyan", width=6)
        table.add_column("Phase", style="blue")
        table.add_column("Titre", style="white")
        table.add_column("Statut", style="green")
        table.add_column("Priorité", justify="center")
        table.add_column("Assigné à")
        table.add_column("Durée estimée")

        for task in tasks:
            # Couleur du statut
            status_colors = {
                "TODO": "yellow",
                "IN_PROGRESS": "blue",
                "COMPLETED": "green",
                "BLOCKED": "red",
                "CANCELLED": "dim"
            }
            status_color = status_colors.get(task.status, "white")
            status_display = f"[{status_color}]{task.status}[/{status_color}]"

            # Priorité
            priority_display = "⭐" * (6 - task.priority) if task.priority <= 5 else str(task.priority)

            # Durée
            duration = f"{task.estimated_duration_days}j" if task.estimated_duration_days else "-"

            table.add_row(
                str(task.id),
                task.phase,
                task.title,
                status_display,
                priority_display,
                task.assigned_to or "-",
                duration
            )

        console.print(table)

    def display_progress(self, session: Session):
        """Affiche la progression globale du projet"""
        stats = self.get_progress_stats(session)

        progress_text = f"""
📊 Progression globale : {stats['completion_rate']:.1f}%

Tâches totales : {stats['total']}
✅ Terminées : {stats['completed']}
🔵 En cours : {stats['in_progress']}
⏳ À faire : {stats['todo']}
🔴 Bloquées : {stats['blocked']}
        """

        console.print(Panel(progress_text, title="Progression du Projet", border_style="green"))
