"""
Module 2: Gestionnaire de Budget
Gestion du budget, dépenses et suivi des coûts
"""
from datetime import datetime
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, BarColumn, TextColumn

from models import BudgetItem, ProjectConfig
from database import get_db

console = Console()


class BudgetManager:
    """Gestionnaire de budget"""

    def __init__(self):
        self.db = get_db()

    def add_budget_item(
        self,
        session: Session,
        category: str,
        description: str,
        estimated_cost: float,
        subcategory: str = None,
        supplier: str = None,
        task_id: int = None,
        notes: str = None
    ) -> BudgetItem:
        """Ajoute une ligne de budget"""
        item = BudgetItem(
            category=category,
            subcategory=subcategory,
            description=description,
            estimated_cost=estimated_cost,
            supplier=supplier,
            task_id=task_id,
            notes=notes
        )
        session.add(item)
        session.commit()
        return item

    def update_actual_cost(
        self,
        session: Session,
        item_id: int,
        actual_cost: float,
        paid: bool = False,
        payment_date: datetime = None,
        invoice_number: str = None
    ) -> BudgetItem:
        """Met à jour le coût réel d'une ligne de budget"""
        item = session.query(BudgetItem).filter(BudgetItem.id == item_id).first()
        if not item:
            raise ValueError(f"Ligne de budget #{item_id} introuvable")

        item.actual_cost = actual_cost
        item.paid = paid
        item.payment_date = payment_date or datetime.now() if paid else None
        item.invoice_number = invoice_number
        item.updated_at = datetime.now()

        session.commit()
        return item

    def get_budget_items(
        self,
        session: Session,
        category: str = None,
        paid: bool = None
    ) -> List[BudgetItem]:
        """Récupère les lignes de budget"""
        query = session.query(BudgetItem)

        if category:
            query = query.filter(BudgetItem.category == category)
        if paid is not None:
            query = query.filter(BudgetItem.paid == paid)

        return query.order_by(BudgetItem.category, BudgetItem.created_at).all()

    def get_budget_item(self, session: Session, item_id: int) -> Optional[BudgetItem]:
        """Récupère une ligne de budget par son ID"""
        return session.query(BudgetItem).filter(BudgetItem.id == item_id).first()

    def delete_budget_item(self, session: Session, item_id: int) -> bool:
        """Supprime une ligne de budget"""
        item = self.get_budget_item(session, item_id)
        if item:
            session.delete(item)
            session.commit()
            return True
        return False

    def get_total_estimated(self, session: Session, category: str = None) -> float:
        """Calcule le coût total estimé"""
        query = session.query(func.sum(BudgetItem.estimated_cost))
        if category:
            query = query.filter(BudgetItem.category == category)
        result = query.scalar()
        return result or 0.0

    def get_total_actual(self, session: Session, category: str = None) -> float:
        """Calcule le coût total réel"""
        query = session.query(func.sum(BudgetItem.actual_cost))
        if category:
            query = query.filter(BudgetItem.category == category)
        result = query.scalar()
        return result or 0.0

    def get_budget_summary(self, session: Session) -> Dict:
        """Génère un résumé du budget"""
        total_estimated = self.get_total_estimated(session)
        total_actual = self.get_total_actual(session)

        # Budget total du projet
        project_config = session.query(ProjectConfig).first()
        total_budget = project_config.total_budget if project_config else None

        # Par catégorie
        categories = session.query(BudgetItem.category).distinct().all()
        by_category = {}

        for (cat,) in categories:
            by_category[cat] = {
                "estimated": self.get_total_estimated(session, cat),
                "actual": self.get_total_actual(session, cat)
            }

        # Paiements
        paid_items = session.query(BudgetItem).filter(BudgetItem.paid == True).all()
        unpaid_items = session.query(BudgetItem).filter(BudgetItem.paid == False).all()

        total_paid = sum(item.actual_cost for item in paid_items)
        total_unpaid = sum(item.estimated_cost for item in unpaid_items)

        # Variance
        variance = total_actual - total_estimated
        variance_percent = (variance / total_estimated * 100) if total_estimated > 0 else 0

        return {
            "total_budget": total_budget,
            "total_estimated": total_estimated,
            "total_actual": total_actual,
            "variance": variance,
            "variance_percent": variance_percent,
            "total_paid": total_paid,
            "total_unpaid": total_unpaid,
            "by_category": by_category,
            "budget_used_percent": (total_actual / total_budget * 100) if total_budget else None
        }

    def check_budget_alerts(self, session: Session, threshold: float = 0.9) -> List[str]:
        """Vérifie les alertes budgétaires"""
        alerts = []
        summary = self.get_budget_summary(session)

        # Alerte dépassement global
        if summary["total_budget"]:
            usage = summary["total_actual"] / summary["total_budget"]
            if usage >= threshold:
                alerts.append(
                    f"⚠️ Budget global utilisé à {usage*100:.1f}% "
                    f"({summary['total_actual']:.2f}€ / {summary['total_budget']:.2f}€)"
                )

        # Alertes par catégorie
        for cat, data in summary["by_category"].items():
            if data["actual"] > data["estimated"]:
                overage = data["actual"] - data["estimated"]
                alerts.append(
                    f"🔴 Dépassement de {overage:.2f}€ dans la catégorie '{cat}'"
                )

        return alerts

    def display_budget_items(self, items: List[BudgetItem], title: str = "Lignes de Budget"):
        """Affiche les lignes de budget dans un tableau"""
        if not items:
            console.print("[yellow]Aucune ligne de budget à afficher[/yellow]")
            return

        table = Table(title=title, show_header=True, header_style="bold magenta")
        table.add_column("ID", style="cyan", width=6)
        table.add_column("Catégorie", style="blue")
        table.add_column("Description", style="white")
        table.add_column("Estimé", justify="right", style="yellow")
        table.add_column("Réel", justify="right", style="green")
        table.add_column("Payé", justify="center")
        table.add_column("Fournisseur")

        for item in items:
            paid_icon = "✅" if item.paid else "⏳"
            actual_display = f"{item.actual_cost:.2f}€" if item.actual_cost > 0 else "-"

            # Couleur pour le coût réel
            actual_style = "green" if item.actual_cost <= item.estimated_cost else "red"

            table.add_row(
                str(item.id),
                item.category,
                item.description,
                f"{item.estimated_cost:.2f}€",
                f"[{actual_style}]{actual_display}[/{actual_style}]",
                paid_icon,
                item.supplier or "-"
            )

        console.print(table)

    def display_budget_summary(self, session: Session):
        """Affiche le résumé du budget"""
        summary = self.get_budget_summary(session)

        # Barre de progression du budget
        if summary["total_budget"]:
            with Progress(
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            ) as progress:
                task = progress.add_task(
                    "[cyan]Budget utilisé",
                    total=summary["total_budget"],
                    completed=summary["total_actual"]
                )

        # Résumé textuel
        variance_color = "red" if summary["variance"] > 0 else "green"
        variance_sign = "+" if summary["variance"] > 0 else ""

        # Gérer le cas où le budget total n'est pas configuré
        budget_display = f"{summary['total_budget']:.2f}€" if summary['total_budget'] is not None else "Non configuré"

        summary_text = f"""
💰 Budget Total : {budget_display}
📊 Coût Estimé : {summary['total_estimated']:.2f}€
💵 Coût Réel : {summary['total_actual']:.2f}€
📈 Variance : [{variance_color}]{variance_sign}{summary['variance']:.2f}€ ({variance_sign}{summary['variance_percent']:.1f}%)[/{variance_color}]

✅ Payé : {summary['total_paid']:.2f}€
⏳ À payer : {summary['total_unpaid']:.2f}€
        """

        console.print(Panel(summary_text, title="Résumé du Budget", border_style="green"))

        # Alertes
        alerts = self.check_budget_alerts(session)
        if alerts:
            console.print("\n[bold red]⚠️ Alertes Budget:[/bold red]")
            for alert in alerts:
                console.print(f"  {alert}")

        # Par catégorie
        if summary["by_category"]:
            console.print("\n[bold]Budget par Catégorie:[/bold]")
            cat_table = Table(show_header=True)
            cat_table.add_column("Catégorie", style="cyan")
            cat_table.add_column("Estimé", justify="right")
            cat_table.add_column("Réel", justify="right")
            cat_table.add_column("Écart", justify="right")

            for cat, data in summary["by_category"].items():
                ecart = data["actual"] - data["estimated"]
                ecart_color = "red" if ecart > 0 else "green"
                ecart_sign = "+" if ecart > 0 else ""

                cat_table.add_row(
                    cat,
                    f"{data['estimated']:.2f}€",
                    f"{data['actual']:.2f}€",
                    f"[{ecart_color}]{ecart_sign}{ecart:.2f}€[/{ecart_color}]"
                )

            console.print(cat_table)
