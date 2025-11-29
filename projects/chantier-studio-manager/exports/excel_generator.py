"""
Générateur d'exports Excel pour le Chantier Studio Manager
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
from io import BytesIO


class ExcelExporter:
    """Classe pour générer des exports Excel"""

    def __init__(self):
        self.wb = Workbook()
        self.header_fill = PatternFill(start_color="2E86AB", end_color="2E86AB", fill_type="solid")
        self.header_font = Font(color="FFFFFF", bold=True, size=11)
        self.border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

    def _style_header_row(self, ws, row=1, max_col=10):
        """Applique le style aux en-têtes"""
        for col in range(1, max_col + 1):
            cell = ws.cell(row=row, column=col)
            cell.fill = self.header_fill
            cell.font = self.header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = self.border

    def _auto_size_columns(self, ws):
        """Ajuste automatiquement la largeur des colonnes"""
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

    def export_tasks(self, tasks_by_phase, project_name="Chantier Studio"):
        """
        Exporte les tâches vers Excel

        Args:
            tasks_by_phase: Dict {phase: [tasks]}
            project_name: Nom du projet

        Returns:
            BytesIO: Fichier Excel en mémoire
        """
        ws = self.wb.active
        ws.title = "Planning Tâches"

        # En-tête du document
        ws.merge_cells('A1:I1')
        ws['A1'] = f"Planning des tâches - {project_name}"
        ws['A1'].font = Font(size=16, bold=True, color="2E86AB")
        ws['A1'].alignment = Alignment(horizontal='center')

        ws.merge_cells('A2:I2')
        ws['A2'] = f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}"
        ws['A2'].alignment = Alignment(horizontal='center')

        # En-têtes des colonnes
        headers = ['Phase', 'ID', 'Tâche', 'Statut', 'Priorité', 'Assigné à', 'Début', 'Fin', 'Durée (j)']
        for col, header in enumerate(headers, 1):
            ws.cell(row=4, column=col, value=header)

        self._style_header_row(ws, row=4, max_col=len(headers))

        # Données
        row = 5
        for phase, tasks in tasks_by_phase.items():
            for task in tasks:
                ws.cell(row=row, column=1, value=phase)
                ws.cell(row=row, column=2, value=task.id)
                ws.cell(row=row, column=3, value=task.title)
                ws.cell(row=row, column=4, value=task.status)
                ws.cell(row=row, column=5, value=task.priority)
                ws.cell(row=row, column=6, value=task.assigned_to or '-')
                ws.cell(row=row, column=7, value=task.start_date.strftime('%d/%m/%Y') if task.start_date else '-')
                ws.cell(row=row, column=8, value=task.end_date.strftime('%d/%m/%Y') if task.end_date else '-')
                ws.cell(row=row, column=9, value=task.estimated_duration_days or '-')

                # Style pour le statut
                status_cell = ws.cell(row=row, column=4)
                if task.status == 'COMPLETED':
                    status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                elif task.status == 'IN_PROGRESS':
                    status_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                elif task.status == 'BLOCKED':
                    status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

                # Bordures
                for col in range(1, len(headers) + 1):
                    ws.cell(row=row, column=col).border = self.border

                row += 1

                # Ajouter les sous-tâches récursivement
                if hasattr(task, 'subtasks') and task.subtasks:
                    row = self._add_subtasks(ws, task.subtasks, row, phase, depth=1)

        self._auto_size_columns(ws)

        # Sauvegarder dans BytesIO
        output = BytesIO()
        self.wb.save(output)
        output.seek(0)
        return output

    def _add_subtasks(self, ws, subtasks, start_row, phase, depth=1):
        """Ajoute les sous-tâches récursivement avec indentation"""
        row = start_row
        indent = "  " * depth

        for task in subtasks:
            ws.cell(row=row, column=1, value=phase)
            ws.cell(row=row, column=2, value=task.id)
            ws.cell(row=row, column=3, value=f"{indent}↳ {task.title}")
            ws.cell(row=row, column=4, value=task.status)
            ws.cell(row=row, column=5, value=task.priority)
            ws.cell(row=row, column=6, value=task.assigned_to or '-')
            ws.cell(row=row, column=7, value=task.start_date.strftime('%d/%m/%Y') if task.start_date else '-')
            ws.cell(row=row, column=8, value=task.end_date.strftime('%d/%m/%Y') if task.end_date else '-')
            ws.cell(row=row, column=9, value=task.estimated_duration_days or '-')

            # Style
            status_cell = ws.cell(row=row, column=4)
            if task.status == 'COMPLETED':
                status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            elif task.status == 'IN_PROGRESS':
                status_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            elif task.status == 'BLOCKED':
                status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

            for col in range(1, 10):
                ws.cell(row=row, column=col).border = self.border

            row += 1

            # Récursion pour les sous-sous-tâches
            if hasattr(task, 'subtasks') and task.subtasks:
                row = self._add_subtasks(ws, task.subtasks, row, phase, depth + 1)

        return row

    def export_budget(self, budget_items, project_name="Chantier Studio"):
        """
        Exporte le budget vers Excel

        Args:
            budget_items: Liste des lignes de budget
            project_name: Nom du projet

        Returns:
            BytesIO: Fichier Excel en mémoire
        """
        ws = self.wb.active
        ws.title = "Budget"

        # En-tête
        ws.merge_cells('A1:H1')
        ws['A1'] = f"Budget - {project_name}"
        ws['A1'].font = Font(size=16, bold=True, color="2E86AB")
        ws['A1'].alignment = Alignment(horizontal='center')

        ws.merge_cells('A2:H2')
        ws['A2'] = f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}"
        ws['A2'].alignment = Alignment(horizontal='center')

        # En-têtes
        headers = ['ID', 'Catégorie', 'Description', 'Estimé (€)', 'Réel (€)', 'Écart (€)', 'Payé', 'Fournisseur']
        for col, header in enumerate(headers, 1):
            ws.cell(row=4, column=col, value=header)

        self._style_header_row(ws, row=4, max_col=len(headers))

        # Données
        row = 5
        total_estimated = 0
        total_actual = 0

        for item in budget_items:
            ws.cell(row=row, column=1, value=item.id)
            ws.cell(row=row, column=2, value=item.category)
            ws.cell(row=row, column=3, value=item.description)
            ws.cell(row=row, column=4, value=item.estimated_cost)
            ws.cell(row=row, column=5, value=item.actual_cost)
            ws.cell(row=row, column=6, value=item.actual_cost - item.estimated_cost)
            ws.cell(row=row, column=7, value='Oui' if item.paid else 'Non')
            ws.cell(row=row, column=8, value=item.supplier or '-')

            # Format monétaire
            for col in [4, 5, 6]:
                ws.cell(row=row, column=col).number_format = '#,##0.00 €'

            # Couleur pour l'écart
            ecart_cell = ws.cell(row=row, column=6)
            if item.actual_cost > item.estimated_cost:
                ecart_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            elif item.actual_cost < item.estimated_cost:
                ecart_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")

            # Bordures
            for col in range(1, len(headers) + 1):
                ws.cell(row=row, column=col).border = self.border

            total_estimated += item.estimated_cost
            total_actual += item.actual_cost
            row += 1

        # Ligne de total
        row += 1
        ws.cell(row=row, column=3, value="TOTAL").font = Font(bold=True)
        ws.cell(row=row, column=4, value=total_estimated).font = Font(bold=True)
        ws.cell(row=row, column=4).number_format = '#,##0.00 €'
        ws.cell(row=row, column=5, value=total_actual).font = Font(bold=True)
        ws.cell(row=row, column=5).number_format = '#,##0.00 €'
        ws.cell(row=row, column=6, value=total_actual - total_estimated).font = Font(bold=True)
        ws.cell(row=row, column=6).number_format = '#,##0.00 €'

        self._auto_size_columns(ws)

        output = BytesIO()
        self.wb.save(output)
        output.seek(0)
        return output

    def export_materials(self, materials, project_name="Chantier Studio"):
        """
        Exporte l'inventaire des matériaux vers Excel

        Args:
            materials: Liste des matériaux
            project_name: Nom du projet

        Returns:
            BytesIO: Fichier Excel en mémoire
        """
        ws = self.wb.active
        ws.title = "Inventaire Matériaux"

        # En-tête
        ws.merge_cells('A1:K1')
        ws['A1'] = f"Inventaire Matériaux - {project_name}"
        ws['A1'].font = Font(size=16, bold=True, color="2E86AB")
        ws['A1'].alignment = Alignment(horizontal='center')

        ws.merge_cells('A2:K2')
        ws['A2'] = f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}"
        ws['A2'].alignment = Alignment(horizontal='center')

        # En-têtes
        headers = ['ID', 'Catégorie', 'Nom', 'Marque', 'Nécessaire', 'Commandé', 'Reçu',
                   'Utilisé', 'Stock actuel', 'Stock min', 'Prix unitaire (€)']
        for col, header in enumerate(headers, 1):
            ws.cell(row=4, column=col, value=header)

        self._style_header_row(ws, row=4, max_col=len(headers))

        # Données
        row = 5
        for mat in materials:
            ws.cell(row=row, column=1, value=mat.id)
            ws.cell(row=row, column=2, value=mat.category)
            ws.cell(row=row, column=3, value=mat.name)
            ws.cell(row=row, column=4, value=mat.brand or '-')
            ws.cell(row=row, column=5, value=f"{mat.quantity_needed} {mat.unit}")
            ws.cell(row=row, column=6, value=f"{mat.quantity_ordered} {mat.unit}")
            ws.cell(row=row, column=7, value=f"{mat.quantity_received} {mat.unit}")
            ws.cell(row=row, column=8, value=f"{mat.quantity_used} {mat.unit}")
            ws.cell(row=row, column=9, value=f"{mat.stock_current} {mat.unit}")
            ws.cell(row=row, column=10, value=f"{mat.stock_minimum} {mat.unit}")
            ws.cell(row=row, column=11, value=mat.unit_price or 0)

            # Format prix
            ws.cell(row=row, column=11).number_format = '#,##0.00 €'

            # Alerte stock
            stock_cell = ws.cell(row=row, column=9)
            if mat.stock_current < mat.stock_minimum:
                stock_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            elif mat.stock_current < mat.stock_minimum * 1.5:
                stock_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            else:
                stock_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")

            # Bordures
            for col in range(1, len(headers) + 1):
                ws.cell(row=row, column=col).border = self.border

            row += 1

        self._auto_size_columns(ws)

        output = BytesIO()
        self.wb.save(output)
        output.seek(0)
        return output
