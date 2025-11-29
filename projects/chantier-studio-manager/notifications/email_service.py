"""
Service d'envoi d'emails pour le Chantier Studio Manager
"""
from flask_mail import Mail, Message
from datetime import datetime
from typing import List, Dict, Optional


class EmailService:
    """Service pour envoyer des emails de notification"""

    def __init__(self, app=None, mail=None):
        """
        Initialise le service d'email

        Args:
            app: Application Flask (optionnel)
            mail: Instance Flask-Mail (optionnel)
        """
        self.app = app
        self.mail = mail
        self.sender = "noreply@chantier-studio.fr"

    def init_app(self, app, mail):
        """Configure le service avec l'app Flask"""
        self.app = app
        self.mail = mail
        self.sender = app.config.get('MAIL_DEFAULT_SENDER', 'noreply@chantier-studio.fr')

    def send_email(self, recipients: List[str], subject: str, body_html: str, body_text: str = None):
        """
        Envoie un email

        Args:
            recipients: Liste des destinataires
            subject: Sujet de l'email
            body_html: Corps HTML de l'email
            body_text: Corps texte plain (optionnel)

        Returns:
            bool: True si envoyé avec succès
        """
        try:
            msg = Message(
                subject=subject,
                sender=self.sender,
                recipients=recipients
            )
            msg.html = body_html
            if body_text:
                msg.body = body_text

            self.mail.send(msg)
            return True
        except Exception as e:
            print(f"❌ Erreur envoi email: {e}")
            return False

    def send_task_reminder(self, task: Dict, user_email: str):
        """
        Envoie un rappel pour une tâche proche de l'échéance

        Args:
            task: Dictionnaire avec les infos de la tâche
            user_email: Email de l'utilisateur assigné
        """
        subject = f"⏰ Rappel: Tâche '{task['title']}' à compléter"

        html_body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .header {{ background-color: #2E86AB; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; }}
                .task-box {{ background-color: #f8f9fa; border-left: 4px solid #FFA500; padding: 15px; margin: 15px 0; }}
                .footer {{ background-color: #f1f1f1; padding: 10px; text-align: center; font-size: 12px; color: #666; }}
                .btn {{ background-color: #2E86AB; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🏗️ Chantier Studio Manager</h1>
                <p>Rappel de tâche</p>
            </div>
            <div class="content">
                <p>Bonjour,</p>
                <p>Cette tâche approche de son échéance :</p>

                <div class="task-box">
                    <h2>{task['title']}</h2>
                    <p><strong>Phase:</strong> {task.get('phase', 'N/A')}</p>
                    <p><strong>Priorité:</strong> {task.get('priority', 'N/A')}</p>
                    <p><strong>Date limite:</strong> {task.get('end_date', 'Non définie')}</p>
                    <p><strong>Statut:</strong> {task.get('status', 'N/A')}</p>
                    {f"<p><strong>Description:</strong> {task.get('description', 'Aucune')}</p>" if task.get('description') else ''}
                </div>

                <p>Merci de compléter cette tâche avant la date limite.</p>
            </div>
            <div class="footer">
                <p>Cet email a été envoyé automatiquement par Chantier Studio Manager</p>
                <p>{datetime.now().strftime('%d/%m/%Y à %H:%M')}</p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Rappel de tâche - Chantier Studio Manager

        Bonjour,

        Cette tâche approche de son échéance :

        Titre: {task['title']}
        Phase: {task.get('phase', 'N/A')}
        Priorité: {task.get('priority', 'N/A')}
        Date limite: {task.get('end_date', 'Non définie')}
        Statut: {task.get('status', 'N/A')}

        Merci de compléter cette tâche avant la date limite.

        ---
        Cet email a été envoyé automatiquement par Chantier Studio Manager
        {datetime.now().strftime('%d/%m/%Y à %H:%M')}
        """

        return self.send_email([user_email], subject, html_body, text_body)

    def send_low_stock_alert(self, material: Dict, admin_emails: List[str]):
        """
        Envoie une alerte de stock bas

        Args:
            material: Dictionnaire avec les infos du matériau
            admin_emails: Liste des emails des admins
        """
        subject = f"🚨 Alerte Stock Bas: {material['name']}"

        html_body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .header {{ background-color: #DC3545; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; }}
                .alert-box {{ background-color: #fff3cd; border-left: 4px solid #DC3545; padding: 15px; margin: 15px 0; }}
                .footer {{ background-color: #f1f1f1; padding: 10px; text-align: center; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🏗️ Chantier Studio Manager</h1>
                <p>Alerte Stock Bas</p>
            </div>
            <div class="content">
                <p>Attention,</p>
                <p>Le stock d'un matériau est inférieur au minimum requis :</p>

                <div class="alert-box">
                    <h2>⚠️ {material['name']}</h2>
                    <p><strong>Catégorie:</strong> {material.get('category', 'N/A')}</p>
                    <p><strong>Stock actuel:</strong> {material.get('stock_current', 0)} {material.get('unit', '')}</p>
                    <p><strong>Stock minimum:</strong> {material.get('stock_minimum', 0)} {material.get('unit', '')}</p>
                    <p><strong>Fournisseur:</strong> {material.get('supplier', 'Non défini')}</p>
                    {f"<p><strong>Contact:</strong> {material.get('supplier_contact', 'N/A')}</p>" if material.get('supplier_contact') else ''}
                </div>

                <p style="color: #DC3545;"><strong>Action requise: Passer une commande</strong></p>
            </div>
            <div class="footer">
                <p>Cet email a été envoyé automatiquement par Chantier Studio Manager</p>
                <p>{datetime.now().strftime('%d/%m/%Y à %H:%M')}</p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Alerte Stock Bas - Chantier Studio Manager

        Attention,

        Le stock d'un matériau est inférieur au minimum requis :

        Nom: {material['name']}
        Catégorie: {material.get('category', 'N/A')}
        Stock actuel: {material.get('stock_current', 0)} {material.get('unit', '')}
        Stock minimum: {material.get('stock_minimum', 0)} {material.get('unit', '')}
        Fournisseur: {material.get('supplier', 'Non défini')}

        Action requise: Passer une commande

        ---
        Cet email a été envoyé automatiquement par Chantier Studio Manager
        {datetime.now().strftime('%d/%m/%Y à %H:%M')}
        """

        return self.send_email(admin_emails, subject, html_body, text_body)

    def send_budget_alert(self, category: str, estimated: float, actual: float, admin_emails: List[str]):
        """
        Envoie une alerte de dépassement budgétaire

        Args:
            category: Catégorie budgétaire
            estimated: Budget estimé
            actual: Dépense réelle
            admin_emails: Liste des emails des admins
        """
        variance_pct = ((actual - estimated) / estimated * 100) if estimated > 0 else 0
        subject = f"⚠️ Alerte Budget: Dépassement {category}"

        html_body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .header {{ background-color: #FFA500; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; }}
                .alert-box {{ background-color: #fff3cd; border-left: 4px solid #FFA500; padding: 15px; margin: 15px 0; }}
                .footer {{ background-color: #f1f1f1; padding: 10px; text-align: center; font-size: 12px; color: #666; }}
                .overspend {{ color: #DC3545; font-weight: bold; font-size: 1.2em; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🏗️ Chantier Studio Manager</h1>
                <p>Alerte Budgétaire</p>
            </div>
            <div class="content">
                <p>Attention,</p>
                <p>Un dépassement budgétaire a été détecté :</p>

                <div class="alert-box">
                    <h2>⚠️ {category}</h2>
                    <p><strong>Budget estimé:</strong> {estimated:.2f} €</p>
                    <p><strong>Dépense réelle:</strong> {actual:.2f} €</p>
                    <p class="overspend">Dépassement: {actual - estimated:.2f} € ({variance_pct:+.1f}%)</p>
                </div>

                <p style="color: #FFA500;"><strong>Vérifier les dépenses et ajuster si nécessaire</strong></p>
            </div>
            <div class="footer">
                <p>Cet email a été envoyé automatiquement par Chantier Studio Manager</p>
                <p>{datetime.now().strftime('%d/%m/%Y à %H:%M')}</p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Alerte Budgétaire - Chantier Studio Manager

        Attention,

        Un dépassement budgétaire a été détecté :

        Catégorie: {category}
        Budget estimé: {estimated:.2f} €
        Dépense réelle: {actual:.2f} €
        Dépassement: {actual - estimated:.2f} € ({variance_pct:+.1f}%)

        Vérifier les dépenses et ajuster si nécessaire

        ---
        Cet email a été envoyé automatiquement par Chantier Studio Manager
        {datetime.now().strftime('%d/%m/%Y à %H:%M')}
        """

        return self.send_email(admin_emails, subject, html_body, text_body)
