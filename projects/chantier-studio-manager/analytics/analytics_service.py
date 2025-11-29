"""
Service d'analytics pour calculer les KPIs et statistiques
"""
from typing import Dict, List, Any
from datetime import datetime, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from models import Task, Material, BudgetItem, ChecklistItem, JournalEntry


class AnalyticsService:
    """Service pour calculer les indicateurs de performance et statistiques"""

    def __init__(self):
        pass

    # =====================
    # KPIs Globaux
    # =====================

    def get_global_kpis(self, session: Session) -> Dict[str, Any]:
        """Calcule les KPIs globaux du projet"""

        # Tâches
        total_tasks = session.query(Task).count()
        completed_tasks = session.query(Task).filter(Task.status == 'COMPLETED').count()
        in_progress_tasks = session.query(Task).filter(Task.status == 'IN_PROGRESS').count()
        blocked_tasks = session.query(Task).filter(Task.status == 'BLOCKED').count()

        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0

        # Budget
        total_estimated = session.query(func.sum(BudgetItem.estimated_cost)).scalar() or 0
        total_actual = session.query(func.sum(BudgetItem.actual_cost)).scalar() or 0
        budget_variance = total_actual - total_estimated
        budget_variance_pct = (budget_variance / total_estimated * 100) if total_estimated > 0 else 0

        # Matériaux
        total_materials = session.query(Material).count()
        low_stock_materials = session.query(Material).filter(
            Material.stock_current < Material.stock_minimum
        ).count()

        # Checklist
        total_checklist = session.query(ChecklistItem).count()
        completed_checklist = session.query(ChecklistItem).filter(
            ChecklistItem.is_completed == True
        ).count()
        checklist_progress = (completed_checklist / total_checklist * 100) if total_checklist > 0 else 0

        return {
            'tasks': {
                'total': total_tasks,
                'completed': completed_tasks,
                'in_progress': in_progress_tasks,
                'blocked': blocked_tasks,
                'completion_rate': round(completion_rate, 1)
            },
            'budget': {
                'estimated': round(total_estimated, 2),
                'actual': round(total_actual, 2),
                'variance': round(budget_variance, 2),
                'variance_pct': round(budget_variance_pct, 1),
                'status': 'on_track' if budget_variance_pct < 10 else 'warning' if budget_variance_pct < 20 else 'critical'
            },
            'materials': {
                'total': total_materials,
                'low_stock': low_stock_materials,
                'stock_health': round((1 - low_stock_materials / total_materials) * 100, 1) if total_materials > 0 else 100
            },
            'checklist': {
                'total': total_checklist,
                'completed': completed_checklist,
                'progress': round(checklist_progress, 1)
            }
        }

    # =====================
    # Données pour Graphiques
    # =====================

    def get_tasks_by_status(self, session: Session) -> Dict[str, int]:
        """Distribution des tâches par statut"""
        statuses = ['TODO', 'IN_PROGRESS', 'COMPLETED', 'BLOCKED', 'CANCELLED']
        data = {}

        for status in statuses:
            count = session.query(Task).filter(Task.status == status).count()
            data[status] = count

        return data

    def get_tasks_by_priority(self, session: Session) -> Dict[str, int]:
        """Distribution des tâches par priorité"""
        priorities = session.query(
            Task.priority,
            func.count(Task.id).label('count')
        ).group_by(Task.priority).all()

        priority_labels = {1: 'Critique', 2: 'Haute', 3: 'Moyenne', 4: 'Basse', 5: 'Optionnelle'}
        data = {}

        for priority, count in priorities:
            label = priority_labels.get(priority, f'Priorité {priority}')
            data[label] = count

        return data

    def get_budget_by_category(self, session: Session) -> Dict[str, Dict[str, float]]:
        """Comparaison budget estimé vs réel par catégorie"""
        categories = session.query(
            BudgetItem.category,
            func.sum(BudgetItem.estimated_cost).label('estimated'),
            func.sum(BudgetItem.actual_cost).label('actual')
        ).group_by(BudgetItem.category).all()

        data = {}
        for category, estimated, actual in categories:
            data[category] = {
                'estimated': round(estimated or 0, 2),
                'actual': round(actual or 0, 2)
            }

        return data

    def get_materials_stock_status(self, session: Session) -> List[Dict[str, Any]]:
        """Top 10 matériaux avec leur statut de stock"""
        materials = session.query(Material).order_by(
            Material.stock_current.asc()
        ).limit(10).all()

        data = []
        for material in materials:
            status = 'critical' if material.stock_current < material.stock_minimum else 'ok'
            data.append({
                'name': material.name[:30] + '...' if len(material.name) > 30 else material.name,
                'current': material.stock_current or 0,
                'minimum': material.stock_minimum or 0,
                'status': status
            })

        return data

    def get_timeline_progress(self, session: Session) -> Dict[str, Any]:
        """Progression du projet dans le temps (derniers 30 jours)"""
        today = datetime.now()
        days = []
        completed_counts = []

        for i in range(29, -1, -1):
            date = today - timedelta(days=i)
            # Compter les tâches complétées à cette date
            count = session.query(Task).filter(
                Task.status == 'COMPLETED',
                func.date(Task.updated_at) <= date.date()
            ).count()

            days.append(date.strftime('%d/%m'))
            completed_counts.append(count)

        return {
            'labels': days,
            'values': completed_counts
        }

    def get_team_productivity(self, session: Session) -> Dict[str, int]:
        """Productivité par membre de l'équipe"""
        productivity = session.query(
            Task.assigned_to,
            func.count(Task.id).label('completed')
        ).filter(
            Task.status == 'COMPLETED',
            Task.assigned_to.isnot(None)
        ).group_by(Task.assigned_to).all()

        data = {}
        for member, completed in productivity:
            data[member] = completed

        return data

    # =====================
    # Statistiques Avancées
    # =====================

    def get_cost_efficiency(self, session: Session) -> Dict[str, Any]:
        """Analyse de l'efficacité des coûts"""

        # Budget par catégorie
        budget_analysis = session.query(
            BudgetItem.category,
            func.sum(BudgetItem.estimated_cost).label('estimated'),
            func.sum(BudgetItem.actual_cost).label('actual'),
            func.count(BudgetItem.id).label('items_count')
        ).group_by(BudgetItem.category).all()

        categories_data = []
        for category, estimated, actual, items_count in budget_analysis:
            variance = (actual or 0) - (estimated or 0)
            variance_pct = (variance / estimated * 100) if estimated and estimated > 0 else 0

            categories_data.append({
                'category': category,
                'estimated': round(estimated or 0, 2),
                'actual': round(actual or 0, 2),
                'variance': round(variance, 2),
                'variance_pct': round(variance_pct, 1),
                'items_count': items_count,
                'status': 'under' if variance < 0 else 'over' if variance > 0 else 'on_track'
            })

        # Trier par variance décroissante (dépassements en premier)
        categories_data.sort(key=lambda x: abs(x['variance_pct']), reverse=True)

        return {
            'categories': categories_data,
            'total_estimated': round(sum(c['estimated'] for c in categories_data), 2),
            'total_actual': round(sum(c['actual'] for c in categories_data), 2)
        }

    def get_schedule_health(self, session: Session) -> Dict[str, Any]:
        """Santé du planning (respect des délais)"""
        today = datetime.now()

        # Tâches complétées à temps
        completed_on_time = session.query(Task).filter(
            Task.status == 'COMPLETED',
            Task.end_date.isnot(None),
            func.date(Task.updated_at) <= Task.end_date
        ).count()

        # Tâches complétées en retard
        completed_late = session.query(Task).filter(
            Task.status == 'COMPLETED',
            Task.end_date.isnot(None),
            func.date(Task.updated_at) > Task.end_date
        ).count()

        # Tâches en cours avec risque de retard
        at_risk = session.query(Task).filter(
            Task.status.in_(['TODO', 'IN_PROGRESS']),
            Task.end_date.isnot(None),
            Task.end_date < today + timedelta(days=3)
        ).count()

        # Tâches déjà en retard
        overdue = session.query(Task).filter(
            Task.status.in_(['TODO', 'IN_PROGRESS']),
            Task.end_date.isnot(None),
            Task.end_date < today
        ).count()

        total_with_deadline = completed_on_time + completed_late
        on_time_rate = (completed_on_time / total_with_deadline * 100) if total_with_deadline > 0 else 0

        return {
            'on_time': completed_on_time,
            'late': completed_late,
            'at_risk': at_risk,
            'overdue': overdue,
            'on_time_rate': round(on_time_rate, 1),
            'health_score': round((1 - (completed_late + overdue) / max(total_with_deadline + overdue, 1)) * 100, 1)
        }

    def get_activity_summary(self, session: Session, days: int = 7) -> Dict[str, Any]:
        """Résumé de l'activité récente"""
        cutoff_date = datetime.now() - timedelta(days=days)

        # Nouvelles entrées journal
        journal_entries = session.query(JournalEntry).filter(
            JournalEntry.created_at >= cutoff_date
        ).count()

        # Tâches complétées
        tasks_completed = session.query(Task).filter(
            Task.status == 'COMPLETED',
            Task.updated_at >= cutoff_date
        ).count()

        # Nouvelles tâches créées
        tasks_created = session.query(Task).filter(
            Task.created_at >= cutoff_date
        ).count()

        # Modifications budget
        budget_changes = session.query(BudgetItem).filter(
            BudgetItem.updated_at >= cutoff_date
        ).count()

        return {
            'period_days': days,
            'journal_entries': journal_entries,
            'tasks_completed': tasks_completed,
            'tasks_created': tasks_created,
            'budget_changes': budget_changes,
            'total_activity': journal_entries + tasks_completed + tasks_created + budget_changes
        }
