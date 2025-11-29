"""
Générateur d'exports PDF pour le Chantier Studio Manager
"""
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from datetime import datetime
from io import BytesIO


class PDFExporter:
    """Classe pour générer des rapports PDF"""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()

    def _create_custom_styles(self):
        """Crée des styles personnalisés"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#2E86AB'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))

        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#2E86AB'),
            spaceAfter=12,
            spaceBefore=12
        ))

        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['BodyText'],
            fontSize=10,
            alignment=TA_LEFT
        ))

    def export_project_summary(self, project_config, stats, project_name="Chantier Studio"):
        """
        Génère un rapport de synthèse du projet

        Args:
            project_config: Configuration du projet
            stats: Dictionnaire avec les statistiques (tasks, budget, materials)
            project_name: Nom du projet

        Returns:
            BytesIO: Fichier PDF en mémoire
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4,
                                rightMargin=2*cm, leftMargin=2*cm,
                                topMargin=2*cm, bottomMargin=2*cm)

        story = []

        # Titre
        title = Paragraph(f"Rapport de Synthèse<br/>{project_name}", self.styles['CustomTitle'])
        story.append(title)

        # Date de génération
        date_text = f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}"
        date_para = Paragraph(date_text, self.styles['CustomBody'])
        story.append(date_para)
        story.append(Spacer(1, 0.5*cm))

        # Informations projet
        story.append(Paragraph("Informations Projet", self.styles['CustomHeading']))

        if project_config:
            project_data = [
                ['Nom du projet:', project_config.project_name],
                ['Description:', project_config.project_description or '-'],
                ['Chef de projet:', project_config.project_manager or '-'],
                ['Localisation:', project_config.location or '-'],
                ['Date de début:', project_config.start_date.strftime('%d/%m/%Y') if project_config.start_date else '-'],
                ['Date de fin prévue:', project_config.target_end_date.strftime('%d/%m/%Y') if project_config.target_end_date else '-'],
                ['Statut:', project_config.status or '-'],
            ]

            project_table = Table(project_data, colWidths=[6*cm, 11*cm])
            project_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#E8F4F8')),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(project_table)

        story.append(Spacer(1, 1*cm))

        # Statistiques Planning
        story.append(Paragraph("Statistiques Planning", self.styles['CustomHeading']))

        tasks_stats = stats.get('tasks', {})
        tasks_data = [
            ['Métrique', 'Valeur'],
            ['Total des tâches', str(tasks_stats.get('total', 0))],
            ['Tâches terminées', str(tasks_stats.get('completed', 0))],
            ['Tâches en cours', str(tasks_stats.get('in_progress', 0))],
            ['Tâches à faire', str(tasks_stats.get('todo', 0))],
            ['Tâches bloquées', str(tasks_stats.get('blocked', 0))],
            ['Taux d\'avancement', f"{tasks_stats.get('completion_rate', 0):.1f}%"],
        ]

        tasks_table = Table(tasks_data, colWidths=[10*cm, 7*cm])
        tasks_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86AB')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8F9FA')]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(tasks_table)

        story.append(Spacer(1, 1*cm))

        # Statistiques Budget
        story.append(Paragraph("Statistiques Budget", self.styles['CustomHeading']))

        budget_stats = stats.get('budget', {})
        budget_data = [
            ['Métrique', 'Montant'],
            ['Budget estimé total', f"{budget_stats.get('total_estimated', 0):.2f} €"],
            ['Dépenses réelles', f"{budget_stats.get('total_actual', 0):.2f} €"],
            ['Écart', f"{budget_stats.get('variance', 0):.2f} €"],
            ['Montant payé', f"{budget_stats.get('total_paid', 0):.2f} €"],
            ['Reste à payer', f"{budget_stats.get('remaining', 0):.2f} €"],
            ['Taux d\'utilisation', f"{budget_stats.get('utilization_rate', 0):.1f}%"],
        ]

        budget_table = Table(budget_data, colWidths=[10*cm, 7*cm])
        budget_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86AB')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8F9FA')]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(budget_table)

        story.append(Spacer(1, 1*cm))

        # Statistiques Matériaux
        story.append(Paragraph("Statistiques Matériaux", self.styles['CustomHeading']))

        materials_stats = stats.get('materials', {})
        materials_data = [
            ['Métrique', 'Valeur'],
            ['Total de matériaux', str(materials_stats.get('total', 0))],
            ['Matériaux livrés', str(materials_stats.get('delivered', 0))],
            ['En attente de livraison', str(materials_stats.get('pending', 0))],
            ['Alertes stock bas', str(materials_stats.get('low_stock', 0))],
        ]

        materials_table = Table(materials_data, colWidths=[10*cm, 7*cm])
        materials_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86AB')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8F9FA')]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(materials_table)

        # Footer
        story.append(Spacer(1, 2*cm))
        footer = Paragraph(
            f"<i>Rapport généré par Chantier Studio Manager - {datetime.now().strftime('%d/%m/%Y')}</i>",
            self.styles['CustomBody']
        )
        story.append(footer)

        # Construire le PDF
        doc.build(story)

        buffer.seek(0)
        return buffer
