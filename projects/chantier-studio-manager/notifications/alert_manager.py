"""
Gestionnaire d'alertes automatiques pour le Chantier Studio Manager
"""
from datetime import datetime, timedelta
from typing import List, Dict
from sqlalchemy.orm import Session


class AlertManager:
    """Gestionnaire pour détecter et envoyer les alertes"""

    def __init__(self, email_service):
        """
        Initialise le gestionnaire d'alertes

        Args:
            email_service: Instance de EmailService
        """
        self.email_service = email_service

    def check_task_deadlines(self, session: Session, days_before: int = 2):
        """
        Vérifie les tâches proches de leur échéance

        Args:
            session: Session SQLAlchemy
            days_before: Nombre de jours avant l'échéance pour alerter

        Returns:
            List[Dict]: Liste des tâches critiques
        """
        from models import Task, User

        today = datetime.now().date()
        deadline = today + timedelta(days=days_before)

        # Récupérer les tâches non terminées avec une échéance proche
        critical_tasks = session.query(Task).filter(
            Task.end_date != None,
            Task.end_date <= deadline,
            Task.end_date >= today,
            Task.status.in_(['TODO', 'IN_PROGRESS'])
        ).all()

        alerts_sent = []

        for task in critical_tasks:
            if task.assigned_to:
                # Trouver l'utilisateur assigné
                user = session.query(User).filter_by(name=task.assigned_to).first()

                if user and user.email:
                    # Envoyer le rappel
                    task_info = {
                        'id': task.id,
                        'title': task.title,
                        'phase': task.phase,
                        'priority': task.priority,
                        'status': task.status,
                        'end_date': task.end_date.strftime('%d/%m/%Y') if task.end_date else 'N/A',
                        'description': task.description
                    }

                    success = self.email_service.send_task_reminder(task_info, user.email)

                    if success:
                        alerts_sent.append({
                            'type': 'task_reminder',
                            'task_id': task.id,
                            'user_email': user.email,
                            'sent_at': datetime.now()
                        })

        return alerts_sent

    def check_low_stock(self, session: Session):
        """
        Vérifie les matériaux avec stock bas

        Args:
            session: Session SQLAlchemy

        Returns:
            List[Dict]: Liste des alertes de stock envoyées
        """
        from models import Material, User

        # Récupérer les matériaux avec stock bas
        low_stock_materials = session.query(Material).filter(
            Material.stock_current < Material.stock_minimum
        ).all()

        # Récupérer les emails des admins
        admins = session.query(User).filter_by(role='ADMIN').all()
        admin_emails = [admin.email for admin in admins if admin.email]

        alerts_sent = []

        if low_stock_materials and admin_emails:
            for material in low_stock_materials:
                material_info = {
                    'id': material.id,
                    'name': material.name,
                    'category': material.category,
                    'stock_current': material.stock_current,
                    'stock_minimum': material.stock_minimum,
                    'unit': material.unit,
                    'supplier': material.supplier,
                    'supplier_contact': material.supplier_contact
                }

                success = self.email_service.send_low_stock_alert(material_info, admin_emails)

                if success:
                    alerts_sent.append({
                        'type': 'low_stock',
                        'material_id': material.id,
                        'sent_to': admin_emails,
                        'sent_at': datetime.now()
                    })

        return alerts_sent

    def check_budget_overruns(self, session: Session, threshold_pct: float = 10.0):
        """
        Vérifie les dépassements budgétaires par catégorie

        Args:
            session: Session SQLAlchemy
            threshold_pct: Seuil de dépassement en % pour alerter

        Returns:
            List[Dict]: Liste des alertes budgétaires envoyées
        """
        from models import BudgetItem, User
        from sqlalchemy import func

        # Grouper par catégorie et calculer les totaux
        budget_by_category = session.query(
            BudgetItem.category,
            func.sum(BudgetItem.estimated_cost).label('total_estimated'),
            func.sum(BudgetItem.actual_cost).label('total_actual')
        ).group_by(BudgetItem.category).all()

        # Récupérer les emails des admins
        admins = session.query(User).filter_by(role='ADMIN').all()
        admin_emails = [admin.email for admin in admins if admin.email]

        alerts_sent = []

        if admin_emails:
            for category, estimated, actual in budget_by_category:
                if estimated > 0:
                    variance_pct = ((actual - estimated) / estimated) * 100

                    # Si dépassement supérieur au seuil
                    if variance_pct > threshold_pct:
                        success = self.email_service.send_budget_alert(
                            category, estimated, actual, admin_emails
                        )

                        if success:
                            alerts_sent.append({
                                'type': 'budget_overrun',
                                'category': category,
                                'variance_pct': variance_pct,
                                'sent_to': admin_emails,
                                'sent_at': datetime.now()
                            })

        return alerts_sent

    def run_all_checks(self, session: Session):
        """
        Execute toutes les vérifications d'alertes

        Args:
            session: Session SQLAlchemy

        Returns:
            Dict: Résumé des alertes envoyées
        """
        print("🔔 Exécution des vérifications d'alertes...")

        task_alerts = self.check_task_deadlines(session)
        stock_alerts = self.check_low_stock(session)
        budget_alerts = self.check_budget_overruns(session)

        summary = {
            'task_reminders': len(task_alerts),
            'stock_alerts': len(stock_alerts),
            'budget_alerts': len(budget_alerts),
            'total': len(task_alerts) + len(stock_alerts) + len(budget_alerts),
            'timestamp': datetime.now(),
            'details': {
                'tasks': task_alerts,
                'stock': stock_alerts,
                'budget': budget_alerts
            }
        }

        print(f"✅ Vérifications terminées:")
        print(f"   - {summary['task_reminders']} rappels de tâches")
        print(f"   - {summary['stock_alerts']} alertes de stock")
        print(f"   - {summary['budget_alerts']} alertes budgétaires")
        print(f"   Total: {summary['total']} alertes envoyées")

        return summary
