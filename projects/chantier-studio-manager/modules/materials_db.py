"""
Module 3: Base de Données Matériaux et Équipements
Gestion de l'inventaire, commandes et livraisons
"""
from datetime import datetime
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from models import Material
from database import get_db

console = Console()


class MaterialsDatabase:
    """Gestionnaire de matériaux et équipements"""

    def __init__(self):
        self.db = get_db()

    def add_material(
        self,
        session: Session,
        category: str,
        name: str,
        quantity_needed: float,
        unit: str,
        description: str = None,
        brand: str = None,
        model: str = None,
        unit_price: float = None,
        supplier: str = None,
        supplier_contact: str = None,
        supplier_website: str = None,
        specifications: str = None,
        notes: str = None
    ) -> Material:
        """Ajoute un matériau/équipement"""
        total_cost = None
        if unit_price and quantity_needed:
            total_cost = unit_price * quantity_needed

        material = Material(
            category=category,
            name=name,
            description=description,
            brand=brand,
            model=model,
            quantity_needed=quantity_needed,
            unit=unit,
            unit_price=unit_price,
            total_cost=total_cost,
            supplier=supplier,
            supplier_contact=supplier_contact,
            supplier_website=supplier_website,
            specifications=specifications,
            notes=notes
        )
        session.add(material)
        session.commit()
        return material

    def update_order_status(
        self,
        session: Session,
        material_id: int,
        quantity_ordered: float = None,
        order_date: datetime = None,
        delivery_date: datetime = None
    ) -> Material:
        """Met à jour le statut de commande"""
        material = session.query(Material).filter(Material.id == material_id).first()
        if not material:
            raise ValueError(f"Matériau #{material_id} introuvable")

        if quantity_ordered is not None:
            material.quantity_ordered = quantity_ordered
        if order_date:
            material.order_date = order_date
        if delivery_date:
            material.delivery_date = delivery_date

        material.updated_at = datetime.now()
        session.commit()
        return material

    def update_delivery_status(
        self,
        session: Session,
        material_id: int,
        quantity_received: float,
        delivered: bool = True
    ) -> Material:
        """Met à jour le statut de livraison"""
        material = session.query(Material).filter(Material.id == material_id).first()
        if not material:
            raise ValueError(f"Matériau #{material_id} introuvable")

        material.quantity_received = quantity_received
        material.delivered = delivered
        material.updated_at = datetime.now()

        session.commit()
        return material

    def get_materials(
        self,
        session: Session,
        category: str = None,
        delivered: bool = None,
        ordered: bool = None
    ) -> List[Material]:
        """Récupère les matériaux"""
        query = session.query(Material)

        if category:
            query = query.filter(Material.category == category)
        if delivered is not None:
            query = query.filter(Material.delivered == delivered)
        if ordered is not None:
            if ordered:
                query = query.filter(Material.quantity_ordered > 0)
            else:
                query = query.filter(Material.quantity_ordered == 0)

        return query.order_by(Material.category, Material.name).all()

    def get_material(self, session: Session, material_id: int) -> Optional[Material]:
        """Récupère un matériau par son ID"""
        return session.query(Material).filter(Material.id == material_id).first()

    def delete_material(self, session: Session, material_id: int) -> bool:
        """Supprime un matériau"""
        material = self.get_material(session, material_id)
        if material:
            session.delete(material)
            session.commit()
            return True
        return False

    def get_materials_to_order(self, session: Session) -> List[Material]:
        """Récupère les matériaux à commander"""
        return session.query(Material).filter(
            Material.quantity_ordered < Material.quantity_needed,
            Material.delivered == False
        ).all()

    def get_pending_deliveries(self, session: Session) -> List[Material]:
        """Récupère les livraisons en attente"""
        return session.query(Material).filter(
            Material.quantity_ordered > 0,
            Material.delivered == False
        ).all()

    def get_inventory_summary(self, session: Session) -> Dict:
        """Génère un résumé de l'inventaire"""
        all_materials = session.query(Material).all()
        total_items = len(all_materials)

        # Statuts
        ordered = len([m for m in all_materials if m.quantity_ordered > 0])
        delivered = len([m for m in all_materials if m.delivered])
        to_order = len([m for m in all_materials if m.quantity_ordered < m.quantity_needed])
        pending = len([m for m in all_materials if m.quantity_ordered > 0 and not m.delivered])

        # Coûts
        total_cost_estimated = sum(m.total_cost for m in all_materials if m.total_cost)

        # Par catégorie
        categories = session.query(Material.category).distinct().all()
        by_category = {}

        for (cat,) in categories:
            cat_materials = [m for m in all_materials if m.category == cat]
            by_category[cat] = {
                "count": len(cat_materials),
                "delivered": len([m for m in cat_materials if m.delivered]),
                "to_order": len([m for m in cat_materials if m.quantity_ordered < m.quantity_needed])
            }

        return {
            "total_items": total_items,
            "ordered": ordered,
            "delivered": delivered,
            "to_order": to_order,
            "pending_deliveries": pending,
            "total_cost_estimated": total_cost_estimated,
            "by_category": by_category,
            "completion_rate": (delivered / total_items * 100) if total_items > 0 else 0
        }

    def search_materials(self, session: Session, search_term: str) -> List[Material]:
        """Recherche des matériaux par nom, marque ou catégorie"""
        search = f"%{search_term}%"
        return session.query(Material).filter(
            (Material.name.ilike(search)) |
            (Material.brand.ilike(search)) |
            (Material.category.ilike(search)) |
            (Material.description.ilike(search))
        ).all()

    def display_materials(self, materials: List[Material], title: str = "Matériaux et Équipements"):
        """Affiche les matériaux dans un tableau"""
        if not materials:
            console.print("[yellow]Aucun matériau à afficher[/yellow]")
            return

        table = Table(title=title, show_header=True, header_style="bold magenta")
        table.add_column("ID", style="cyan", width=6)
        table.add_column("Catégorie", style="blue")
        table.add_column("Nom", style="white")
        table.add_column("Qté Nécessaire", justify="right")
        table.add_column("Commandé", justify="right", style="yellow")
        table.add_column("Reçu", justify="right", style="green")
        table.add_column("Statut", justify="center")
        table.add_column("Fournisseur")

        for material in materials:
            # Statut
            if material.delivered:
                status = "✅ Livré"
                status_color = "green"
            elif material.quantity_ordered > 0:
                status = "📦 Commandé"
                status_color = "yellow"
            else:
                status = "⏳ À commander"
                status_color = "red"

            status_display = f"[{status_color}]{status}[/{status_color}]"

            table.add_row(
                str(material.id),
                material.category,
                f"{material.name} ({material.brand or 'N/A'})" if material.brand else material.name,
                f"{material.quantity_needed} {material.unit}",
                f"{material.quantity_ordered} {material.unit}" if material.quantity_ordered > 0 else "-",
                f"{material.quantity_received} {material.unit}" if material.quantity_received > 0 else "-",
                status_display,
                material.supplier or "-"
            )

        console.print(table)

    def display_inventory_summary(self, session: Session):
        """Affiche le résumé de l'inventaire"""
        summary = self.get_inventory_summary(session)

        summary_text = f"""
📦 Total d'articles : {summary['total_items']}
✅ Livrés : {summary['delivered']} ({summary['completion_rate']:.1f}%)
📋 Commandés : {summary['ordered']}
⏳ À commander : {summary['to_order']}
🚚 Livraisons en attente : {summary['pending_deliveries']}

💰 Coût total estimé : {summary['total_cost_estimated']:.2f}€
        """

        console.print(Panel(summary_text, title="Résumé de l'Inventaire", border_style="green"))

        # Par catégorie
        if summary["by_category"]:
            console.print("\n[bold]Inventaire par Catégorie:[/bold]")
            cat_table = Table(show_header=True)
            cat_table.add_column("Catégorie", style="cyan")
            cat_table.add_column("Total", justify="right")
            cat_table.add_column("Livrés", justify="right", style="green")
            cat_table.add_column("À commander", justify="right", style="yellow")

            for cat, data in summary["by_category"].items():
                cat_table.add_row(
                    cat,
                    str(data["count"]),
                    str(data["delivered"]),
                    str(data["to_order"])
                )

            console.print(cat_table)

    def export_shopping_list(self, session: Session) -> str:
        """Génère une liste de courses pour les matériaux à commander"""
        materials = self.get_materials_to_order(session)

        if not materials:
            return "✅ Tous les matériaux sont commandés !"

        output = ["📝 LISTE DE COURSES - MATÉRIAUX À COMMANDER\n"]
        output.append("=" * 60 + "\n")

        # Grouper par catégorie
        by_category = {}
        for material in materials:
            if material.category not in by_category:
                by_category[material.category] = []
            by_category[material.category].append(material)

        for category, items in by_category.items():
            output.append(f"\n🔹 {category.upper()}")
            output.append("-" * 60)

            for item in items:
                needed = item.quantity_needed - item.quantity_ordered
                output.append(f"\n  □ {item.name}")
                if item.brand:
                    output.append(f"    Marque : {item.brand}")
                if item.model:
                    output.append(f"    Modèle : {item.model}")
                output.append(f"    Quantité : {needed} {item.unit}")
                if item.unit_price:
                    output.append(f"    Prix estimé : {item.unit_price * needed:.2f}€")
                if item.supplier:
                    output.append(f"    Fournisseur suggéré : {item.supplier}")
                if item.supplier_website:
                    output.append(f"    Site : {item.supplier_website}")

        total_cost = sum(
            (m.quantity_needed - m.quantity_ordered) * (m.unit_price or 0)
            for m in materials if m.unit_price
        )
        output.append(f"\n\n💰 Coût total estimé : {total_cost:.2f}€")

        return "\n".join(output)
