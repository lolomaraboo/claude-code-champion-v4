"""
Utilitaires d'export (PDF, Excel)
"""
from datetime import datetime
from pathlib import Path
from typing import List, Dict
from sqlalchemy.orm import Session

# PDF
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Excel
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.drawing.image import Image as XLImage

from models import Task, BudgetItem, Material, ChecklistItem, JournalEntry, ProjectConfig
from utils.visualizer import ProjectVisualizer


class PDFExporter:
    """Exporteur PDF"""

    def __init__(self, output_dir: str = "exports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.styles = getSampleStyleSheet()

    def export_project_report(
        self,
        session: Session,
        filename: str = None
    ) -> str:
        """Exporte un rapport complet du projet en PDF"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"rapport_chantier_{timestamp}.pdf"

        filepath = self.output_dir / filename
        doc = SimpleDocTemplate(str(filepath), pagesize=A4)

        # Configuration du projet
        config = session.query(ProjectConfig).first()

        # Éléments du document
        elements = []

        # Titre
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1E3A8A'),
            spaceAfter=30,
            alignment=1  # Center
        )
        title = Paragraph("Rapport de Chantier - Studio d'Enregistrement", title_style)
        elements.append(title)

        # Date
        date_text = f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}"
        date_para = Paragraph(date_text, self.styles['Normal'])
        elements.append(date_para)
        elements.append(Spacer(1, 20))

        # Informations du projet
        if config:
            elements.append(Paragraph("Informations du Projet", self.styles['Heading2']))
            project_data = [
                ["Nom du projet", config.project_name],
                ["Statut", config.status],
                ["Chef de projet", config.project_manager or "N/A"],
                ["Date de début", config.start_date.strftime('%d/%m/%Y') if config.start_date else "N/A"],
                ["Date cible", config.target_end_date.strftime('%d/%m/%Y') if config.target_end_date else "N/A"],
                ["Budget total", f"{config.total_budget:.2f} €" if config.total_budget else "N/A"]
            ]
            project_table = Table(project_data, colWidths=[6*cm, 10*cm])
            project_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#E5E7EB')),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            elements.append(project_table)
            elements.append(Spacer(1, 20))

        # Tâches
        elements.append(Paragraph("Progression des Tâches", self.styles['Heading2']))
        tasks = session.query(Task).all()
        if tasks:
            task_data = [["ID", "Phase", "Titre", "Statut", "Priorité"]]
            for task in tasks[:20]:  # Limiter à 20 tâches
                task_data.append([
                    str(task.id),
                    task.phase[:20],
                    task.title[:30],
                    task.status,
                    "⭐" * (6 - task.priority) if task.priority <= 5 else str(task.priority)
                ])

            task_table = Table(task_data, colWidths=[1.5*cm, 4*cm, 6*cm, 3*cm, 2*cm])
            task_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B82F6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            elements.append(task_table)
        else:
            elements.append(Paragraph("Aucune tâche enregistrée", self.styles['Normal']))

        elements.append(Spacer(1, 20))

        # Graphiques
        elements.append(Paragraph("Graphiques de Progression", self.styles['Heading2']))
        elements.append(Spacer(1, 10))

        try:
            visualizer = ProjectVisualizer()

            # Graphique des tâches
            task_graph_bytes = visualizer.get_graph_as_bytes(session, 'tasks_by_phase')
            if task_graph_bytes:
                import io
                from PIL import Image as PILImage
                img_buffer = io.BytesIO(task_graph_bytes)
                pil_img = PILImage.open(img_buffer)

                # Sauvegarder temporairement
                temp_path = self.output_dir / "temp_task_graph.png"
                pil_img.save(temp_path)

                task_graph = Image(str(temp_path), width=15*cm, height=7.5*cm)
                elements.append(task_graph)
                elements.append(Spacer(1, 10))

                # Nettoyer
                temp_path.unlink(missing_ok=True)

            # Graphique budget
            budget_graph_bytes = visualizer.get_graph_as_bytes(session, 'budget')
            if budget_graph_bytes:
                import io
                from PIL import Image as PILImage
                img_buffer = io.BytesIO(budget_graph_bytes)
                pil_img = PILImage.open(img_buffer)

                temp_path = self.output_dir / "temp_budget_graph.png"
                pil_img.save(temp_path)

                budget_graph = Image(str(temp_path), width=15*cm, height=7.5*cm)
                elements.append(budget_graph)

                temp_path.unlink(missing_ok=True)

        except Exception as e:
            elements.append(Paragraph(f"Erreur génération graphiques: {str(e)}", self.styles['Normal']))

        elements.append(PageBreak())

        # Budget
        elements.append(Paragraph("Résumé Budgétaire", self.styles['Heading2']))
        budget_items = session.query(BudgetItem).all()
        if budget_items:
            budget_data = [["Catégorie", "Description", "Estimé", "Réel", "Écart"]]
            for item in budget_items[:30]:
                ecart = item.actual_cost - item.estimated_cost
                budget_data.append([
                    item.category[:15],
                    item.description[:30],
                    f"{item.estimated_cost:.2f} €",
                    f"{item.actual_cost:.2f} €",
                    f"{ecart:+.2f} €"
                ])

            budget_table = Table(budget_data, colWidths=[3*cm, 5*cm, 3*cm, 3*cm, 2.5*cm])
            budget_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#10B981')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            elements.append(budget_table)
        else:
            elements.append(Paragraph("Aucune ligne budgétaire", self.styles['Normal']))

        # Générer le PDF
        doc.build(elements)
        return str(filepath)


class ExcelExporter:
    """Exporteur Excel"""

    def __init__(self, output_dir: str = "exports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def export_project_workbook(
        self,
        session: Session,
        filename: str = None
    ) -> str:
        """Exporte un classeur Excel complet"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"chantier_studio_{timestamp}.xlsx"

        filepath = self.output_dir / filename
        wb = Workbook()

        # Styles
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Feuille 1: Informations du projet
        ws_info = wb.active
        ws_info.title = "Projet"

        config = session.query(ProjectConfig).first()
        if config:
            ws_info.append(["Chantier Studio Manager"])
            ws_info.append([])
            ws_info.append(["Nom du projet", config.project_name])
            ws_info.append(["Description", config.project_description])
            ws_info.append(["Statut", config.status])
            ws_info.append(["Chef de projet", config.project_manager])
            ws_info.append(["Budget total", config.total_budget])
            ws_info.append(["Date de début", config.start_date])
            ws_info.append(["Date cible", config.target_end_date])

            # Mise en forme
            ws_info['A1'].font = Font(bold=True, size=16)
            for row in range(3, 10):
                ws_info[f'A{row}'].font = Font(bold=True)

        # Feuille 2: Tâches
        ws_tasks = wb.create_sheet("Tâches")
        ws_tasks.append(["ID", "Phase", "Titre", "Description", "Statut", "Priorité", "Date début", "Date fin estimée", "Assigné à"])

        # Header style
        for cell in ws_tasks[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border
            cell.alignment = Alignment(horizontal="center", vertical="center")

        tasks = session.query(Task).all()
        for task in tasks:
            ws_tasks.append([
                task.id,
                task.phase,
                task.title,
                task.description,
                task.status,
                task.priority,
                task.start_date,
                task.end_date,
                task.assigned_to
            ])

        # Auto-ajuster les colonnes
        for column in ws_tasks.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws_tasks.column_dimensions[column_letter].width = adjusted_width

        # Feuille 3: Budget
        ws_budget = wb.create_sheet("Budget")
        ws_budget.append(["ID", "Catégorie", "Description", "Coût Estimé", "Coût Réel", "Écart", "Payé", "Fournisseur"])

        for cell in ws_budget[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border

        budget_items = session.query(BudgetItem).all()
        for item in budget_items:
            ecart = item.actual_cost - item.estimated_cost
            ws_budget.append([
                item.id,
                item.category,
                item.description,
                item.estimated_cost,
                item.actual_cost,
                ecart,
                "Oui" if item.paid else "Non",
                item.supplier
            ])

        # Feuille 4: Matériaux
        ws_materials = wb.create_sheet("Matériaux")
        ws_materials.append([
            "ID", "Catégorie", "Nom", "Marque", "Qté Nécessaire", "Unité",
            "Qté Commandée", "Qté Reçue", "Prix Unitaire", "Coût Total", "Fournisseur", "Livré"
        ])

        for cell in ws_materials[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border

        materials = session.query(Material).all()
        for material in materials:
            ws_materials.append([
                material.id,
                material.category,
                material.name,
                material.brand,
                material.quantity_needed,
                material.unit,
                material.quantity_ordered,
                material.quantity_received,
                material.unit_price,
                material.total_cost,
                material.supplier,
                "Oui" if material.delivered else "Non"
            ])

        # Feuille 5: Checklist
        ws_checklist = wb.create_sheet("Checklist")
        ws_checklist.append([
            "ID", "Catégorie", "Phase", "Titre", "Complété", "Date complétion",
            "Vérifié", "Obligatoire"
        ])

        for cell in ws_checklist[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border

        checklist_items = session.query(ChecklistItem).all()
        for item in checklist_items:
            ws_checklist.append([
                item.id,
                item.category,
                item.phase,
                item.title,
                "Oui" if item.is_completed else "Non",
                item.completed_date,
                "Oui" if item.verified else "Non",
                "Oui" if item.is_mandatory else "Non"
            ])

        # Feuille 6: Graphiques
        try:
            ws_graphs = wb.create_sheet("Graphiques")
            ws_graphs.append(["Graphiques de progression du projet"])
            ws_graphs['A1'].font = Font(bold=True, size=14)

            visualizer = ProjectVisualizer()

            # Générer et insérer les graphiques
            row = 3
            for graph_type, title in [
                ('tasks_by_phase', 'Tâches par phase'),
                ('budget', 'Budget estimé vs réel'),
                ('materials', 'Statut des matériaux'),
                ('checklist', 'Progression de la checklist')
            ]:
                graph_bytes = visualizer.get_graph_as_bytes(session, graph_type)
                if graph_bytes:
                    # Sauvegarder temporairement
                    import io
                    from PIL import Image as PILImage

                    temp_path = self.output_dir / f"temp_{graph_type}.png"
                    img_buffer = io.BytesIO(graph_bytes)
                    pil_img = PILImage.open(img_buffer)
                    pil_img.save(temp_path)

                    # Insérer dans Excel
                    ws_graphs[f'A{row}'] = title
                    ws_graphs[f'A{row}'].font = Font(bold=True, size=12)

                    img = XLImage(str(temp_path))
                    img.width = 600
                    img.height = 300
                    ws_graphs.add_image(img, f'A{row + 1}')

                    row += 20  # Espace pour le prochain graphique

                    # Nettoyer
                    temp_path.unlink(missing_ok=True)

        except Exception as e:
            # Si erreur graphiques, continuer quand même
            print(f"Erreur génération graphiques Excel: {e}")

        # Sauvegarder
        wb.save(filepath)
        return str(filepath)


def export_all_formats(session: Session, base_filename: str = None) -> Dict[str, str]:
    """Exporte dans tous les formats disponibles"""
    results = {}

    # PDF
    pdf_exporter = PDFExporter()
    pdf_file = pdf_exporter.export_project_report(session, base_filename + ".pdf" if base_filename else None)
    results['pdf'] = pdf_file

    # Excel
    excel_exporter = ExcelExporter()
    excel_file = excel_exporter.export_project_workbook(session, base_filename + ".xlsx" if base_filename else None)
    results['excel'] = excel_file

    return results
