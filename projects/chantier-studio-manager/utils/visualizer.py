"""
Module de visualisation pour le Chantier Studio Manager
Génération de graphiques pour le suivi du projet
"""
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import io
from collections import Counter

from models import Task, BudgetItem, Material, ChecklistItem
from sqlalchemy.orm import Session


class ProjectVisualizer:
    """Générateur de graphiques pour le projet"""

    def __init__(self, output_dir: str = "exports/graphs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Configuration du style
        plt.style.use('seaborn-v0_8-darkgrid')
        self.colors = {
            'primary': '#2E86AB',
            'success': '#06A77D',
            'warning': '#F77F00',
            'danger': '#D62828',
            'info': '#4ECDC4',
            'secondary': '#95B8D1'
        }

    def generate_all_graphs(self, session: Session, prefix: str = "project") -> List[Path]:
        """
        Génère tous les graphiques disponibles

        Returns:
            Liste des chemins des fichiers générés
        """
        graphs = []

        try:
            graphs.append(self.task_completion_by_phase(session, f"{prefix}_tasks_by_phase"))
        except Exception as e:
            print(f"Erreur graphique tâches par phase: {e}")

        try:
            graphs.append(self.task_status_distribution(session, f"{prefix}_tasks_status"))
        except Exception as e:
            print(f"Erreur graphique statut tâches: {e}")

        try:
            graphs.append(self.budget_overview(session, f"{prefix}_budget"))
        except Exception as e:
            print(f"Erreur graphique budget: {e}")

        try:
            graphs.append(self.materials_status(session, f"{prefix}_materials"))
        except Exception as e:
            print(f"Erreur graphique matériaux: {e}")

        try:
            graphs.append(self.checklist_progress(session, f"{prefix}_checklist"))
        except Exception as e:
            print(f"Erreur graphique checklist: {e}")

        try:
            graphs.append(self.project_timeline(session, f"{prefix}_timeline"))
        except Exception as e:
            print(f"Erreur graphique timeline: {e}")

        return [g for g in graphs if g is not None]

    def task_completion_by_phase(self, session: Session, filename: str = "tasks_by_phase") -> Path:
        """Graphique de complétion des tâches par phase"""
        tasks = session.query(Task).all()

        if not tasks:
            return None

        # Grouper par phase
        phase_data = {}
        for task in tasks:
            phase = task.phase or "Sans phase"
            if phase not in phase_data:
                phase_data[phase] = {'total': 0, 'completed': 0}

            phase_data[phase]['total'] += 1
            if task.status == "COMPLETED":
                phase_data[phase]['completed'] += 1

        # Préparer les données
        phases = list(phase_data.keys())
        totals = [phase_data[p]['total'] for p in phases]
        completed = [phase_data[p]['completed'] for p in phases]
        remaining = [totals[i] - completed[i] for i in range(len(phases))]

        # Créer le graphique
        fig, ax = plt.subplots(figsize=(12, 6))
        x = range(len(phases))

        ax.bar(x, completed, label='Terminées', color=self.colors['success'])
        ax.bar(x, remaining, bottom=completed, label='En cours/À faire', color=self.colors['warning'])

        ax.set_xlabel('Phases')
        ax.set_ylabel('Nombre de tâches')
        ax.set_title('Progression des tâches par phase', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(phases, rotation=45, ha='right')
        ax.legend()
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        output_path = self.output_dir / f"{filename}.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        return output_path

    def task_status_distribution(self, session: Session, filename: str = "tasks_status") -> Path:
        """Camembert de distribution des statuts de tâches"""
        tasks = session.query(Task).all()

        if not tasks:
            return None

        # Compter les statuts
        status_counts = Counter([task.status for task in tasks])

        # Couleurs par statut
        status_colors = {
            'TODO': self.colors['info'],
            'IN_PROGRESS': self.colors['warning'],
            'BLOCKED': self.colors['danger'],
            'COMPLETED': self.colors['success'],
            'CANCELLED': self.colors['secondary']
        }

        labels = list(status_counts.keys())
        sizes = list(status_counts.values())
        colors = [status_colors.get(label, self.colors['primary']) for label in labels]

        # Créer le graphique
        fig, ax = plt.subplots(figsize=(10, 8))
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            colors=colors,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'fontsize': 11}
        )

        # Améliorer l'apparence
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')

        ax.set_title('Distribution des statuts de tâches', fontsize=14, fontweight='bold')

        plt.tight_layout()
        output_path = self.output_dir / f"{filename}.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        return output_path

    def budget_overview(self, session: Session, filename: str = "budget") -> Path:
        """Graphique comparatif budget estimé vs réel par catégorie"""
        items = session.query(BudgetItem).all()

        if not items:
            return None

        # Grouper par catégorie
        category_data = {}
        for item in items:
            cat = item.category or "Autre"
            if cat not in category_data:
                category_data[cat] = {'estimated': 0, 'actual': 0}

            category_data[cat]['estimated'] += item.estimated_cost or 0
            category_data[cat]['actual'] += item.actual_cost or 0

        # Préparer les données
        categories = list(category_data.keys())
        estimated = [category_data[c]['estimated'] for c in categories]
        actual = [category_data[c]['actual'] for c in categories]

        # Créer le graphique
        fig, ax = plt.subplots(figsize=(12, 6))
        x = range(len(categories))
        width = 0.35

        ax.bar([i - width/2 for i in x], estimated, width, label='Estimé', color=self.colors['primary'])
        ax.bar([i + width/2 for i in x], actual, width, label='Réel', color=self.colors['warning'])

        ax.set_xlabel('Catégories')
        ax.set_ylabel('Montant (€)')
        ax.set_title('Budget: Estimé vs Réel par catégorie', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=45, ha='right')
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()
        output_path = self.output_dir / f"{filename}.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        return output_path

    def materials_status(self, session: Session, filename: str = "materials") -> Path:
        """Graphique de statut des matériaux (nécessaire/commandé/reçu)"""
        materials = session.query(Material).all()

        if not materials:
            return None

        # Grouper par catégorie
        category_data = {}
        for mat in materials:
            cat = mat.category or "Autre"
            if cat not in category_data:
                category_data[cat] = {'needed': 0, 'ordered': 0, 'received': 0}

            category_data[cat]['needed'] += mat.quantity_needed or 0
            category_data[cat]['ordered'] += mat.quantity_ordered or 0
            category_data[cat]['received'] += mat.quantity_received or 0

        # Préparer les données
        categories = list(category_data.keys())
        needed = [category_data[c]['needed'] for c in categories]
        ordered = [category_data[c]['ordered'] for c in categories]
        received = [category_data[c]['received'] for c in categories]

        # Créer le graphique
        fig, ax = plt.subplots(figsize=(12, 6))
        x = range(len(categories))
        width = 0.25

        ax.bar([i - width for i in x], needed, width, label='Nécessaire', color=self.colors['info'])
        ax.bar(x, ordered, width, label='Commandé', color=self.colors['warning'])
        ax.bar([i + width for i in x], received, width, label='Reçu', color=self.colors['success'])

        ax.set_xlabel('Catégories de matériaux')
        ax.set_ylabel('Quantité')
        ax.set_title('Statut des matériaux par catégorie', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=45, ha='right')
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()
        output_path = self.output_dir / f"{filename}.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        return output_path

    def checklist_progress(self, session: Session, filename: str = "checklist") -> Path:
        """Graphique de progression de la checklist par catégorie"""
        items = session.query(ChecklistItem).all()

        if not items:
            return None

        # Grouper par catégorie
        category_data = {}
        for item in items:
            cat = item.category or "Autre"
            if cat not in category_data:
                category_data[cat] = {'total': 0, 'completed': 0, 'verified': 0}

            category_data[cat]['total'] += 1
            if item.is_completed:
                category_data[cat]['completed'] += 1
            if item.verified:
                category_data[cat]['verified'] += 1

        # Préparer les données
        categories = list(category_data.keys())
        total = [category_data[c]['total'] for c in categories]
        completed = [category_data[c]['completed'] for c in categories]
        verified = [category_data[c]['verified'] for c in categories]

        # Calculer les pourcentages
        completion_pct = [(completed[i] / total[i] * 100) if total[i] > 0 else 0
                          for i in range(len(categories))]
        verification_pct = [(verified[i] / total[i] * 100) if total[i] > 0 else 0
                           for i in range(len(categories))]

        # Créer le graphique
        fig, ax = plt.subplots(figsize=(12, 6))
        x = range(len(categories))
        width = 0.35

        ax.bar([i - width/2 for i in x], completion_pct, width,
               label='Complétés (%)', color=self.colors['warning'])
        ax.bar([i + width/2 for i in x], verification_pct, width,
               label='Vérifiés (%)', color=self.colors['success'])

        ax.set_xlabel('Catégories')
        ax.set_ylabel('Pourcentage (%)')
        ax.set_title('Progression de la checklist par catégorie', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=45, ha='right')
        ax.set_ylim(0, 105)
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()
        output_path = self.output_dir / f"{filename}.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        return output_path

    def get_graph_as_bytes(self, session: Session, graph_type: str) -> Optional[bytes]:
        """
        Génère un graphique et le retourne comme bytes (pour PDF/exports)

        Args:
            session: Session SQLAlchemy
            graph_type: Type de graphique ('tasks_by_phase', 'budget', etc.)

        Returns:
            bytes du PNG ou None
        """
        # Générer le graphique en mémoire
        buf = io.BytesIO()

        try:
            if graph_type == 'tasks_by_phase':
                self._generate_task_phase_graph(session, buf)
            elif graph_type == 'budget':
                self._generate_budget_graph(session, buf)
            elif graph_type == 'materials':
                self._generate_materials_graph(session, buf)
            elif graph_type == 'checklist':
                self._generate_checklist_graph(session, buf)
            else:
                return None

            buf.seek(0)
            return buf.getvalue()
        except Exception as e:
            print(f"Erreur génération graphique {graph_type}: {e}")
            return None

    def _generate_task_phase_graph(self, session: Session, buf: io.BytesIO):
        """Génère graphique tâches par phase en mémoire"""
        tasks = session.query(Task).all()
        if not tasks:
            return

        phase_data = {}
        for task in tasks:
            phase = task.phase or "Sans phase"
            if phase not in phase_data:
                phase_data[phase] = {'total': 0, 'completed': 0}
            phase_data[phase]['total'] += 1
            if task.status == "COMPLETED":
                phase_data[phase]['completed'] += 1

        phases = list(phase_data.keys())
        totals = [phase_data[p]['total'] for p in phases]
        completed = [phase_data[p]['completed'] for p in phases]
        remaining = [totals[i] - completed[i] for i in range(len(phases))]

        fig, ax = plt.subplots(figsize=(10, 5))
        x = range(len(phases))
        ax.bar(x, completed, label='Terminées', color=self.colors['success'])
        ax.bar(x, remaining, bottom=completed, label='En cours/À faire', color=self.colors['warning'])
        ax.set_xticks(x)
        ax.set_xticklabels(phases, rotation=45, ha='right')
        ax.legend()
        plt.tight_layout()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        plt.close()

    def _generate_budget_graph(self, session: Session, buf: io.BytesIO):
        """Génère graphique budget en mémoire"""
        items = session.query(BudgetItem).all()
        if not items:
            return

        category_data = {}
        for item in items:
            cat = item.category or "Autre"
            if cat not in category_data:
                category_data[cat] = {'estimated': 0, 'actual': 0}
            category_data[cat]['estimated'] += item.estimated_cost or 0
            category_data[cat]['actual'] += item.actual_cost or 0

        categories = list(category_data.keys())
        estimated = [category_data[c]['estimated'] for c in categories]
        actual = [category_data[c]['actual'] for c in categories]

        fig, ax = plt.subplots(figsize=(10, 5))
        x = range(len(categories))
        width = 0.35
        ax.bar([i - width/2 for i in x], estimated, width, label='Estimé', color=self.colors['primary'])
        ax.bar([i + width/2 for i in x], actual, width, label='Réel', color=self.colors['warning'])
        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=45, ha='right')
        ax.legend()
        plt.tight_layout()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        plt.close()

    def _generate_materials_graph(self, session: Session, buf: io.BytesIO):
        """Génère graphique matériaux en mémoire"""
        materials = session.query(Material).all()
        if not materials:
            return

        category_data = {}
        for mat in materials:
            cat = mat.category or "Autre"
            if cat not in category_data:
                category_data[cat] = {'needed': 0, 'ordered': 0, 'received': 0}
            category_data[cat]['needed'] += mat.quantity_needed or 0
            category_data[cat]['ordered'] += mat.quantity_ordered or 0
            category_data[cat]['received'] += mat.quantity_received or 0

        categories = list(category_data.keys())
        needed = [category_data[c]['needed'] for c in categories]
        ordered = [category_data[c]['ordered'] for c in categories]
        received = [category_data[c]['received'] for c in categories]

        fig, ax = plt.subplots(figsize=(10, 5))
        x = range(len(categories))
        width = 0.25
        ax.bar([i - width for i in x], needed, width, label='Nécessaire', color=self.colors['info'])
        ax.bar(x, ordered, width, label='Commandé', color=self.colors['warning'])
        ax.bar([i + width for i in x], received, width, label='Reçu', color=self.colors['success'])
        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=45, ha='right')
        ax.legend()
        plt.tight_layout()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        plt.close()

    def _generate_checklist_graph(self, session: Session, buf: io.BytesIO):
        """Génère graphique checklist en mémoire"""
        items = session.query(ChecklistItem).all()
        if not items:
            return

        category_data = {}
        for item in items:
            cat = item.category or "Autre"
            if cat not in category_data:
                category_data[cat] = {'total': 0, 'completed': 0}
            category_data[cat]['total'] += 1
            if item.is_completed:
                category_data[cat]['completed'] += 1

        categories = list(category_data.keys())
        completion_pct = [
            (category_data[c]['completed'] / category_data[c]['total'] * 100)
            if category_data[c]['total'] > 0 else 0
            for c in categories
        ]

        fig, ax = plt.subplots(figsize=(10, 5))
        x = range(len(categories))
        ax.bar(x, completion_pct, color=self.colors['success'])
        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=45, ha='right')
        ax.set_ylim(0, 105)
        plt.tight_layout()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        plt.close()

    def project_timeline(self, session: Session, filename: str = "timeline") -> Path:
        """
        Génère un graphique de timeline (Gantt simplifié) pour les tâches
        """
        from models import ProjectConfig

        tasks = session.query(Task).all()
        if not tasks:
            return None

        # Filtrer les tâches avec dates
        tasks_with_dates = [t for t in tasks if t.start_date or t.end_date]
        if not tasks_with_dates:
            return None

        # Obtenir les dates du projet
        config = session.query(ProjectConfig).first()
        project_start = config.start_date if config else None

        # Préparer les données
        task_data = []
        for task in tasks_with_dates:
            # Utiliser les dates de la tâche ou estimer
            start = task.start_date if task.start_date else project_start
            if not start:
                continue

            if task.end_date:
                end = task.end_date
            elif task.estimated_duration_days:
                from datetime import timedelta
                end = start + timedelta(days=task.estimated_duration_days)
            else:
                from datetime import timedelta
                end = start + timedelta(days=7)  # Durée par défaut

            # Couleur selon le statut
            color = {
                'COMPLETED': self.colors['success'],
                'IN_PROGRESS': self.colors['warning'],
                'BLOCKED': self.colors['danger'],
                'TODO': self.colors['info'],
                'CANCELLED': self.colors['secondary']
            }.get(task.status, self.colors['primary'])

            task_data.append({
                'name': f"{task.phase or 'Sans phase'}: {task.title}",
                'start': start,
                'end': end,
                'status': task.status,
                'color': color
            })

        if not task_data:
            return None

        # Trier par date de début
        task_data.sort(key=lambda x: x['start'])

        # Créer le graphique
        fig, ax = plt.subplots(figsize=(14, max(6, len(task_data) * 0.4)))

        # Tracer les barres horizontales
        for i, task in enumerate(task_data):
            duration = (task['end'] - task['start']).days
            ax.barh(i, duration, left=mdates.date2num(task['start']),
                   height=0.8, color=task['color'], alpha=0.8, edgecolor='black', linewidth=0.5)

            # Ajouter le label de statut
            label = task['status']
            ax.text(mdates.date2num(task['end']) + 0.5, i, label,
                   va='center', fontsize=8, style='italic')

        # Configuration des axes
        ax.set_yticks(range(len(task_data)))
        ax.set_yticklabels([t['name'] for t in task_data], fontsize=9)
        ax.set_xlabel('Date', fontsize=11)
        ax.set_title('Timeline du Projet (Gantt)', fontsize=14, fontweight='bold')

        # Formater l'axe X comme dates
        ax.xaxis_date()
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m/%Y'))
        ax.xaxis.set_major_locator(mdates.AutoDateLocator())

        # Rotation des labels
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

        # Grille
        ax.grid(True, alpha=0.3, axis='x')

        # Légende
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor=self.colors['success'], label='Terminé'),
            Patch(facecolor=self.colors['warning'], label='En cours'),
            Patch(facecolor=self.colors['info'], label='À faire'),
            Patch(facecolor=self.colors['danger'], label='Bloqué')
        ]
        ax.legend(handles=legend_elements, loc='upper right', fontsize=9)

        plt.tight_layout()
        output_path = self.output_dir / f"{filename}.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        return output_path
