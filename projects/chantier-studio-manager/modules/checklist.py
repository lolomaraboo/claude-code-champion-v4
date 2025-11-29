"""
Module 4: Checklist de Construction
Gestion des contrôles, vérifications et conformité
"""
from datetime import datetime
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from models import ChecklistItem
from database import get_db

console = Console()


class Checklist:
    """Gestionnaire de checklist de construction"""

    def __init__(self):
        self.db = get_db()

    def add_item(
        self,
        session: Session,
        category: str,
        title: str,
        description: str = None,
        phase: str = None,
        is_mandatory: bool = True,
        verification_required: bool = False,
        notes: str = None
    ) -> ChecklistItem:
        """Ajoute un item à la checklist"""
        item = ChecklistItem(
            category=category,
            phase=phase,
            title=title,
            description=description,
            is_mandatory=is_mandatory,
            verification_required=verification_required,
            notes=notes
        )
        session.add(item)
        session.commit()
        return item

    def mark_completed(
        self,
        session: Session,
        item_id: int,
        completed_by: str = None,
        notes: str = None,
        documentation_path: str = None
    ) -> ChecklistItem:
        """Marque un item comme complété"""
        item = session.query(ChecklistItem).filter(ChecklistItem.id == item_id).first()
        if not item:
            raise ValueError(f"Item checklist #{item_id} introuvable")

        item.is_completed = True
        item.completed_date = datetime.now()
        item.completed_by = completed_by
        if notes:
            item.notes = notes
        if documentation_path:
            item.documentation_path = documentation_path
        item.updated_at = datetime.now()

        session.commit()
        return item

    def mark_verified(
        self,
        session: Session,
        item_id: int,
        verified_by: str,
        notes: str = None
    ) -> ChecklistItem:
        """Marque un item comme vérifié"""
        item = session.query(ChecklistItem).filter(ChecklistItem.id == item_id).first()
        if not item:
            raise ValueError(f"Item checklist #{item_id} introuvable")

        if not item.is_completed:
            raise ValueError(f"L'item #{item_id} doit être complété avant d'être vérifié")

        item.verified = True
        item.verified_date = datetime.now()
        item.verified_by = verified_by
        if notes:
            item.notes = item.notes + "\n" + notes if item.notes else notes
        item.updated_at = datetime.now()

        session.commit()
        return item

    def uncheck_item(self, session: Session, item_id: int) -> ChecklistItem:
        """Annule la complétion d'un item"""
        item = session.query(ChecklistItem).filter(ChecklistItem.id == item_id).first()
        if not item:
            raise ValueError(f"Item checklist #{item_id} introuvable")

        item.is_completed = False
        item.completed_date = None
        item.completed_by = None
        item.verified = False
        item.verified_date = None
        item.verified_by = None
        item.updated_at = datetime.now()

        session.commit()
        return item

    def get_items(
        self,
        session: Session,
        category: str = None,
        phase: str = None,
        completed: bool = None,
        verified: bool = None,
        mandatory_only: bool = False
    ) -> List[ChecklistItem]:
        """Récupère les items de la checklist"""
        query = session.query(ChecklistItem)

        if category:
            query = query.filter(ChecklistItem.category == category)
        if phase:
            query = query.filter(ChecklistItem.phase == phase)
        if completed is not None:
            query = query.filter(ChecklistItem.is_completed == completed)
        if verified is not None:
            query = query.filter(ChecklistItem.verified == verified)
        if mandatory_only:
            query = query.filter(ChecklistItem.is_mandatory == True)

        return query.order_by(ChecklistItem.category, ChecklistItem.created_at).all()

    def get_item(self, session: Session, item_id: int) -> Optional[ChecklistItem]:
        """Récupère un item par son ID"""
        return session.query(ChecklistItem).filter(ChecklistItem.id == item_id).first()

    def delete_item(self, session: Session, item_id: int) -> bool:
        """Supprime un item"""
        item = self.get_item(session, item_id)
        if item:
            session.delete(item)
            session.commit()
            return True
        return False

    def get_pending_verifications(self, session: Session) -> List[ChecklistItem]:
        """Récupère les items en attente de vérification"""
        return session.query(ChecklistItem).filter(
            ChecklistItem.is_completed == True,
            ChecklistItem.verification_required == True,
            ChecklistItem.verified == False
        ).all()

    def get_incomplete_mandatory(self, session: Session) -> List[ChecklistItem]:
        """Récupère les items obligatoires non complétés"""
        return session.query(ChecklistItem).filter(
            ChecklistItem.is_mandatory == True,
            ChecklistItem.is_completed == False
        ).all()

    def get_checklist_summary(self, session: Session) -> Dict:
        """Génère un résumé de la checklist"""
        all_items = session.query(ChecklistItem).all()
        total = len(all_items)

        if total == 0:
            return {
                "total": 0,
                "completed": 0,
                "pending": 0,
                "mandatory_pending": 0,
                "awaiting_verification": 0,
                "verified": 0,
                "completion_rate": 0.0,
                "verification_rate": 0.0,
                "by_category": {}
            }

        completed = len([i for i in all_items if i.is_completed])
        pending = total - completed
        mandatory_pending = len([i for i in all_items if i.is_mandatory and not i.is_completed])
        awaiting_verification = len([
            i for i in all_items
            if i.is_completed and i.verification_required and not i.verified
        ])
        verified = len([i for i in all_items if i.verified])

        # Par catégorie
        categories = session.query(ChecklistItem.category).distinct().all()
        by_category = {}

        for (cat,) in categories:
            cat_items = [i for i in all_items if i.category == cat]
            by_category[cat] = {
                "total": len(cat_items),
                "completed": len([i for i in cat_items if i.is_completed]),
                "pending": len([i for i in cat_items if not i.is_completed])
            }

        # Par phase
        phases = session.query(ChecklistItem.phase).distinct().all()
        by_phase = {}

        for (phase,) in phases:
            if phase:
                phase_items = [i for i in all_items if i.phase == phase]
                by_phase[phase] = {
                    "total": len(phase_items),
                    "completed": len([i for i in phase_items if i.is_completed])
                }

        return {
            "total": total,
            "completed": completed,
            "pending": pending,
            "mandatory_pending": mandatory_pending,
            "awaiting_verification": awaiting_verification,
            "verified": verified,
            "completion_rate": (completed / total) * 100,
            "verification_rate": (verified / completed * 100) if completed > 0 else 0,
            "by_category": by_category,
            "by_phase": by_phase
        }

    def display_items(self, items: List[ChecklistItem], title: str = "Checklist"):
        """Affiche les items dans un tableau"""
        if not items:
            console.print("[yellow]Aucun item à afficher[/yellow]")
            return

        table = Table(title=title, show_header=True, header_style="bold magenta")
        table.add_column("ID", style="cyan", width=6)
        table.add_column("Catégorie", style="blue")
        table.add_column("Phase")
        table.add_column("Titre", style="white")
        table.add_column("Statut", justify="center")
        table.add_column("Obligatoire", justify="center")
        table.add_column("Vérifié", justify="center")

        for item in items:
            # Statut
            if item.is_completed:
                if item.verification_required and not item.verified:
                    status = "⏳ À vérifier"
                    status_color = "yellow"
                elif item.verified:
                    status = "✅ Vérifié"
                    status_color = "green"
                else:
                    status = "✅ Complété"
                    status_color = "green"
            else:
                status = "❌ À faire"
                status_color = "red"

            status_display = f"[{status_color}]{status}[/{status_color}]"

            # Obligatoire
            mandatory_icon = "⚠️" if item.is_mandatory else "ℹ️"

            # Vérifié
            verified_icon = "✅" if item.verified else ("⏳" if item.verification_required else "-")

            table.add_row(
                str(item.id),
                item.category,
                item.phase or "-",
                item.title,
                status_display,
                mandatory_icon,
                verified_icon
            )

        console.print(table)

    def display_summary(self, session: Session):
        """Affiche le résumé de la checklist"""
        summary = self.get_checklist_summary(session)

        if summary["total"] == 0:
            console.print("[yellow]Aucun item dans la checklist[/yellow]")
            return

        summary_text = f"""
📋 Total d'items : {summary['total']}
✅ Complétés : {summary['completed']} ({summary['completion_rate']:.1f}%)
⏳ En attente : {summary['pending']}
⚠️ Obligatoires en attente : {summary['mandatory_pending']}
🔍 En attente de vérification : {summary['awaiting_verification']}
✓ Vérifiés : {summary['verified']} ({summary['verification_rate']:.1f}% des complétés)
        """

        console.print(Panel(summary_text, title="Résumé de la Checklist", border_style="green"))

        # Alertes
        if summary["mandatory_pending"] > 0:
            console.print(
                f"\n[bold red]⚠️ ATTENTION : {summary['mandatory_pending']} items obligatoires "
                f"non complétés ![/bold red]"
            )

        if summary["awaiting_verification"] > 0:
            console.print(
                f"\n[bold yellow]⏳ {summary['awaiting_verification']} items en attente "
                f"de vérification[/bold yellow]"
            )

        # Par catégorie
        if summary["by_category"]:
            console.print("\n[bold]Progression par Catégorie:[/bold]")
            cat_table = Table(show_header=True)
            cat_table.add_column("Catégorie", style="cyan")
            cat_table.add_column("Total", justify="right")
            cat_table.add_column("Complétés", justify="right", style="green")
            cat_table.add_column("En attente", justify="right", style="yellow")
            cat_table.add_column("Progression", justify="right")

            for cat, data in summary["by_category"].items():
                progress = (data["completed"] / data["total"] * 100) if data["total"] > 0 else 0
                cat_table.add_row(
                    cat,
                    str(data["total"]),
                    str(data["completed"]),
                    str(data["pending"]),
                    f"{progress:.0f}%"
                )

            console.print(cat_table)

    def create_default_studio_checklist(self, session: Session) -> int:
        """Crée une checklist par défaut pour un studio d'enregistrement"""
        default_items = [
            # Permis et autorisations
            {
                "category": "PERMITS",
                "phase": "Préparation",
                "title": "Permis de construire obtenu",
                "description": "Obtenir tous les permis nécessaires auprès de la mairie",
                "is_mandatory": True,
                "verification_required": True
            },
            {
                "category": "PERMITS",
                "phase": "Préparation",
                "title": "Assurance chantier souscrite",
                "description": "Assurance décennale et responsabilité civile",
                "is_mandatory": True,
                "verification_required": True
            },
            # Sécurité
            {
                "category": "SAFETY",
                "phase": "Gros œuvre",
                "title": "Sécurité électrique vérifiée",
                "description": "Conformité aux normes NF C 15-100",
                "is_mandatory": True,
                "verification_required": True
            },
            {
                "category": "SAFETY",
                "phase": "Finitions",
                "title": "Détecteurs de fumée installés",
                "description": "Installation de détecteurs dans toutes les pièces",
                "is_mandatory": True,
                "verification_required": False
            },
            # Acoustique
            {
                "category": "ACOUSTIC",
                "phase": "Isolation acoustique",
                "title": "Isolation des murs vérifiée",
                "description": "Test d'isolation acoustique des murs (min 50 dB)",
                "is_mandatory": True,
                "verification_required": True
            },
            {
                "category": "ACOUSTIC",
                "phase": "Isolation acoustique",
                "title": "Isolation du plafond vérifiée",
                "description": "Test d'isolation du plafond",
                "is_mandatory": True,
                "verification_required": True
            },
            {
                "category": "ACOUSTIC",
                "phase": "Isolation acoustique",
                "title": "Isolation du sol vérifiée",
                "description": "Plancher flottant et isolation phonique",
                "is_mandatory": True,
                "verification_required": True
            },
            {
                "category": "ACOUSTIC",
                "phase": "Finitions",
                "title": "Traitement acoustique installé",
                "description": "Panneaux absorbants, bass traps, diffuseurs",
                "is_mandatory": True,
                "verification_required": False
            },
            # Électricité
            {
                "category": "ELECTRICAL",
                "phase": "Électricité et câblage",
                "title": "Tableau électrique dédié installé",
                "description": "Installation d'un tableau électrique dédié au studio",
                "is_mandatory": True,
                "verification_required": True
            },
            {
                "category": "ELECTRICAL",
                "phase": "Électricité et câblage",
                "title": "Prises secteur filtrées installées",
                "description": "Installation de prises avec filtres anti-parasites",
                "is_mandatory": True,
                "verification_required": False
            },
            {
                "category": "ELECTRICAL",
                "phase": "Électricité et câblage",
                "title": "Mise à la terre vérifiée",
                "description": "Test de la mise à la terre et mesure de résistance",
                "is_mandatory": True,
                "verification_required": True
            },
            # Ventilation
            {
                "category": "VENTILATION",
                "phase": "Finitions",
                "title": "Système de ventilation installé",
                "description": "VMC ou système de ventilation silencieux",
                "is_mandatory": True,
                "verification_required": False
            },
            {
                "category": "VENTILATION",
                "phase": "Tests et réglages",
                "title": "Débit d'air vérifié",
                "description": "Mesure du débit d'air et niveau sonore",
                "is_mandatory": True,
                "verification_required": True
            },
            # Contrôle qualité
            {
                "category": "QUALITY",
                "phase": "Tests et réglages",
                "title": "Test d'isolation acoustique global",
                "description": "Mesure finale de l'isolation entre pièces",
                "is_mandatory": True,
                "verification_required": True
            },
            {
                "category": "QUALITY",
                "phase": "Tests et réglages",
                "title": "Test de temps de réverbération",
                "description": "Mesure RT60 dans chaque pièce",
                "is_mandatory": True,
                "verification_required": True
            },
            {
                "category": "QUALITY",
                "phase": "Tests et réglages",
                "title": "Test de réponse en fréquence",
                "description": "Analyse acoustique de la pièce",
                "is_mandatory": False,
                "verification_required": True
            }
        ]

        count = 0
        for item_data in default_items:
            self.add_item(session, **item_data)
            count += 1

        return count
