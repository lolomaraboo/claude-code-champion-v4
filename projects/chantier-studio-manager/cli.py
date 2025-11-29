#!/usr/bin/env python3
"""
CLI principale du Chantier Studio Manager
Système complet de gestion de chantier pour studio d'enregistrement
"""
import click
from datetime import datetime
from pathlib import Path
import sys

# Ajouter le répertoire parent au PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent))

from database import init_database, get_db
from models import ProjectConfig
from modules import ProjectPlanner, BudgetManager, MaterialsDatabase, Checklist, Journal
from utils.export import export_all_formats, PDFExporter, ExcelExporter
from utils.visualizer import ProjectVisualizer
from utils.json_handler import JSONHandler
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """🏗️ Chantier Studio Manager - Gestion complète de votre chantier"""
    pass


# ========== Commandes Générales ==========

@cli.command()
@click.option('--db-path', default=None, help='Chemin vers la base de données')
def init(db_path):
    """Initialise un nouveau projet de chantier"""
    console.print("[bold blue]🏗️ Initialisation du Chantier Studio Manager[/bold blue]\n")

    db = init_database(db_path)

    # Créer la configuration du projet
    with next(db.get_session()) as session:
        config = session.query(ProjectConfig).first()
        if not config:
            # Demander les informations
            project_name = click.prompt("Nom du projet", default="Mon Studio d'Enregistrement")
            description = click.prompt("Description", default="Construction d'un studio professionnel")
            manager = click.prompt("Chef de projet", default="")
            budget = click.prompt("Budget total (€)", type=float, default=0.0)

            config = ProjectConfig(
                project_name=project_name,
                project_description=description,
                project_manager=manager if manager else None,
                total_budget=budget if budget > 0 else None,
                status="PLANNING",
                start_date=datetime.now()
            )
            session.add(config)
            session.commit()

            console.print("\n[green]✅ Projet initialisé avec succès ![/green]")

            # Proposer de créer une checklist par défaut
            if click.confirm("\nVoulez-vous créer une checklist par défaut pour studio d'enregistrement ?"):
                checklist = Checklist()
                count = checklist.create_default_studio_checklist(session)
                console.print(f"[green]✅ {count} items de checklist créés[/green]")
        else:
            console.print("[yellow]⚠️ Projet déjà initialisé[/yellow]")


@cli.command()
def status():
    """Affiche le statut global du projet"""
    db = get_db()

    with next(db.get_session()) as session:
        # Configuration
        config = session.query(ProjectConfig).first()
        if not config:
            console.print("[red]❌ Projet non initialisé. Utilisez 'init' d'abord.[/red]")
            return

        console.print(f"\n[bold blue]📊 Statut du Projet: {config.project_name}[/bold blue]\n")

        # Planning
        planner = ProjectPlanner()
        planner.display_progress(session)

        # Budget
        console.print()
        budget = BudgetManager()
        budget.display_budget_summary(session)

        # Matériaux
        console.print()
        materials = MaterialsDatabase()
        materials.display_inventory_summary(session)

        # Checklist
        console.print()
        checklist = Checklist()
        checklist.display_summary(session)

        # Journal
        console.print()
        journal = Journal()
        journal.display_stats(session)


@cli.command()
@click.option('--format', type=click.Choice(['pdf', 'excel', 'all']), default='all', help='Format d\'export')
@click.option('--output', '-o', help='Nom du fichier de sortie')
def export(format, output):
    """Exporte les données du projet"""
    db = get_db()

    with next(db.get_session()) as session:
        console.print(f"\n[bold blue]📤 Export des données ({format})[/bold blue]\n")

        if format == 'all':
            results = export_all_formats(session, output)
            console.print("[green]✅ Export réussi :[/green]")
            for fmt, filepath in results.items():
                console.print(f"  - {fmt.upper()}: {filepath}")
        elif format == 'pdf':
            exporter = PDFExporter()
            filepath = exporter.export_project_report(session, output)
            console.print(f"[green]✅ PDF exporté: {filepath}[/green]")
        elif format == 'excel':
            exporter = ExcelExporter()
            filepath = exporter.export_project_workbook(session, output)
            console.print(f"[green]✅ Excel exporté: {filepath}[/green]")


@cli.command()
@click.option('--output-dir', '-o', default='exports/graphs', help='Dossier de sortie')
@click.option('--type', '-t',
              type=click.Choice(['all', 'tasks', 'budget', 'materials', 'checklist', 'status', 'timeline']),
              default='all',
              help='Type de graphique à générer')
def graphs(output_dir, type):
    """Génère des graphiques de progression du projet"""
    db = get_db()
    visualizer = ProjectVisualizer(output_dir=output_dir)

    with next(db.get_session()) as session:
        console.print("\n[bold blue]📊 Génération des graphiques[/bold blue]\n")

        generated = []

        try:
            if type == 'all':
                # Générer tous les graphiques
                paths = visualizer.generate_all_graphs(session)
                generated.extend(paths)
            elif type == 'tasks':
                # Graphique tâches par phase
                path = visualizer.task_completion_by_phase(session)
                if path:
                    generated.append(path)
            elif type == 'status':
                # Distribution des statuts
                path = visualizer.task_status_distribution(session)
                if path:
                    generated.append(path)
            elif type == 'budget':
                # Graphique budget
                path = visualizer.budget_overview(session)
                if path:
                    generated.append(path)
            elif type == 'materials':
                # Graphique matériaux
                path = visualizer.materials_status(session)
                if path:
                    generated.append(path)
            elif type == 'checklist':
                # Graphique checklist
                path = visualizer.checklist_progress(session)
                if path:
                    generated.append(path)
            elif type == 'timeline':
                # Timeline/Gantt du projet
                path = visualizer.project_timeline(session)
                if path:
                    generated.append(path)

            # Afficher les résultats
            if generated:
                console.print("[green]✅ Graphiques générés avec succès:[/green]\n")
                for path in generated:
                    console.print(f"  📈 {path}")

                console.print(f"\n[cyan]Total: {len(generated)} graphique(s)[/cyan]")
            else:
                console.print("[yellow]⚠️ Aucun graphique généré (données insuffisantes)[/yellow]")

        except Exception as e:
            console.print(f"[red]❌ Erreur lors de la génération: {e}[/red]")


# ========== Planning ==========

@cli.group()
def plan():
    """Gestion du planning et des tâches"""
    pass


@plan.command('add')
@click.option('--phase', '-p', required=True, help='Phase du projet')
@click.option('--title', '-t', required=True, help='Titre de la tâche')
@click.option('--description', '-d', help='Description')
@click.option('--priority', type=int, default=3, help='Priorité (1-5, 1=haute)')
@click.option('--days', type=int, help='Durée estimée en jours')
@click.option('--assigned', '-a', help='Personne assignée')
def plan_add(phase, title, description, priority, days, assigned):
    """Ajoute une nouvelle tâche"""
    db = get_db()
    planner = ProjectPlanner()

    with next(db.get_session()) as session:
        task = planner.create_task(
            session, phase, title, description, priority, days, assigned_to=assigned
        )
        console.print(f"[green]✅ Tâche #{task.id} créée[/green]")


@plan.command('list')
@click.option('--phase', '-p', help='Filtrer par phase')
@click.option('--status', '-s', help='Filtrer par statut')
def plan_list(phase, status):
    """Liste les tâches"""
    db = get_db()
    planner = ProjectPlanner()

    with next(db.get_session()) as session:
        tasks = planner.get_tasks_by_phase(session, phase, status)
        title = "Toutes les tâches"
        if phase:
            title = f"Tâches - Phase: {phase}"
        if status:
            title += f" - Statut: {status}"
        planner.display_tasks(tasks, title)


@plan.command('update')
@click.argument('task_id', type=int)
@click.option('--status', '-s', required=True, type=click.Choice(['TODO', 'IN_PROGRESS', 'BLOCKED', 'COMPLETED', 'CANCELLED']))
def plan_update(task_id, status):
    """Met à jour le statut d'une tâche"""
    db = get_db()
    planner = ProjectPlanner()

    with next(db.get_session()) as session:
        task = planner.update_task_status(session, task_id, status)
        console.print(f"[green]✅ Tâche #{task.id} mise à jour: {status}[/green]")


@plan.command('progress')
def plan_progress():
    """Affiche la progression du projet"""
    db = get_db()
    planner = ProjectPlanner()

    with next(db.get_session()) as session:
        planner.display_progress(session)


# ========== Budget ==========

@cli.group()
def budget():
    """Gestion du budget"""
    pass


@budget.command('add')
@click.option('--category', '-c', required=True, help='Catégorie')
@click.option('--description', '-d', required=True, help='Description')
@click.option('--estimated', '-e', required=True, type=float, help='Coût estimé')
@click.option('--supplier', '-s', help='Fournisseur')
def budget_add(category, description, estimated, supplier):
    """Ajoute une ligne de budget"""
    db = get_db()
    manager = BudgetManager()

    with next(db.get_session()) as session:
        item = manager.add_budget_item(session, category, description, estimated, supplier=supplier)
        console.print(f"[green]✅ Ligne budget #{item.id} créée[/green]")


@budget.command('pay')
@click.argument('item_id', type=int)
@click.option('--amount', '-a', required=True, type=float, help='Montant payé')
@click.option('--invoice', '-i', help='Numéro de facture')
def budget_pay(item_id, amount, invoice):
    """Enregistre un paiement"""
    db = get_db()
    manager = BudgetManager()

    with next(db.get_session()) as session:
        item = manager.update_actual_cost(session, item_id, amount, paid=True, invoice_number=invoice)
        console.print(f"[green]✅ Paiement enregistré pour #{item.id}: {amount}€[/green]")


@budget.command('list')
@click.option('--category', '-c', help='Filtrer par catégorie')
@click.option('--unpaid', is_flag=True, help='Seulement les non payés')
def budget_list(category, unpaid):
    """Liste les lignes de budget"""
    db = get_db()
    manager = BudgetManager()

    with next(db.get_session()) as session:
        items = manager.get_budget_items(session, category, paid=False if unpaid else None)
        title = "Budget"
        if category:
            title += f" - {category}"
        if unpaid:
            title += " - Non payés"
        manager.display_budget_items(items, title)


@budget.command('summary')
def budget_summary():
    """Affiche le résumé du budget"""
    db = get_db()
    manager = BudgetManager()

    with next(db.get_session()) as session:
        manager.display_budget_summary(session)


# ========== Matériaux ==========

@cli.group()
def materials():
    """Gestion des matériaux et équipements"""
    pass


@materials.command('add')
@click.option('--category', '-c', required=True, help='Catégorie')
@click.option('--name', '-n', required=True, help='Nom du matériau')
@click.option('--quantity', '-q', required=True, type=float, help='Quantité nécessaire')
@click.option('--unit', '-u', required=True, help='Unité (m², kg, unité, etc.)')
@click.option('--brand', '-b', help='Marque')
@click.option('--price', '-p', type=float, help='Prix unitaire')
@click.option('--supplier', '-s', help='Fournisseur')
def materials_add(category, name, quantity, unit, brand, price, supplier):
    """Ajoute un matériau"""
    db = get_db()
    materials_db = MaterialsDatabase()

    with next(db.get_session()) as session:
        material = materials_db.add_material(
            session, category, name, quantity, unit,
            brand=brand, unit_price=price, supplier=supplier
        )
        console.print(f"[green]✅ Matériau #{material.id} ajouté[/green]")


@materials.command('order')
@click.argument('material_id', type=int)
@click.option('--quantity', '-q', required=True, type=float, help='Quantité commandée')
def materials_order(material_id, quantity):
    """Enregistre une commande"""
    db = get_db()
    materials_db = MaterialsDatabase()

    with next(db.get_session()) as session:
        material = materials_db.update_order_status(
            session, material_id, quantity_ordered=quantity, order_date=datetime.now()
        )
        console.print(f"[green]✅ Commande enregistrée pour #{material.id}: {quantity} {material.unit}[/green]")


@materials.command('receive')
@click.argument('material_id', type=int)
@click.option('--quantity', '-q', required=True, type=float, help='Quantité reçue')
def materials_receive(material_id, quantity):
    """Enregistre une livraison"""
    db = get_db()
    materials_db = MaterialsDatabase()

    with next(db.get_session()) as session:
        material = materials_db.update_delivery_status(session, material_id, quantity, delivered=True)
        console.print(f"[green]✅ Livraison enregistrée pour #{material.id}: {quantity} {material.unit}[/green]")


@materials.command('list')
@click.option('--category', '-c', help='Filtrer par catégorie')
@click.option('--to-order', is_flag=True, help='Seulement ceux à commander')
@click.option('--pending', is_flag=True, help='Livraisons en attente')
def materials_list(category, to_order, pending):
    """Liste les matériaux"""
    db = get_db()
    materials_db = MaterialsDatabase()

    with next(db.get_session()) as session:
        if to_order:
            items = materials_db.get_materials_to_order(session)
            title = "Matériaux à Commander"
        elif pending:
            items = materials_db.get_pending_deliveries(session)
            title = "Livraisons en Attente"
        else:
            items = materials_db.get_materials(session, category)
            title = f"Matériaux - {category}" if category else "Tous les Matériaux"

        materials_db.display_materials(items, title)


@materials.command('shopping-list')
def materials_shopping_list():
    """Génère une liste de courses"""
    db = get_db()
    materials_db = MaterialsDatabase()

    with next(db.get_session()) as session:
        shopping_list = materials_db.export_shopping_list(session)
        console.print(shopping_list)


# ========== Checklist ==========

@cli.group()
def checklist():
    """Gestion de la checklist de construction"""
    pass


@checklist.command('add')
@click.option('--category', '-c', required=True, help='Catégorie')
@click.option('--title', '-t', required=True, help='Titre')
@click.option('--phase', '-p', help='Phase')
@click.option('--mandatory', is_flag=True, help='Item obligatoire')
@click.option('--verify', is_flag=True, help='Nécessite vérification')
def checklist_add(category, title, phase, mandatory, verify):
    """Ajoute un item à la checklist"""
    db = get_db()
    check = Checklist()

    with next(db.get_session()) as session:
        item = check.add_item(
            session, category, title, phase=phase,
            is_mandatory=mandatory, verification_required=verify
        )
        console.print(f"[green]✅ Item checklist #{item.id} créé[/green]")


@checklist.command('check')
@click.argument('item_id', type=int)
@click.option('--by', help='Complété par')
def checklist_check(item_id, by):
    """Marque un item comme complété"""
    db = get_db()
    check = Checklist()

    with next(db.get_session()) as session:
        item = check.mark_completed(session, item_id, completed_by=by)
        console.print(f"[green]✅ Item #{item.id} marqué comme complété[/green]")


@checklist.command('verify')
@click.argument('item_id', type=int)
@click.option('--by', required=True, help='Vérifié par')
def checklist_verify(item_id, by):
    """Vérifie un item"""
    db = get_db()
    check = Checklist()

    with next(db.get_session()) as session:
        item = check.mark_verified(session, item_id, verified_by=by)
        console.print(f"[green]✅ Item #{item.id} vérifié[/green]")


@checklist.command('list')
@click.option('--category', '-c', help='Filtrer par catégorie')
@click.option('--phase', '-p', help='Filtrer par phase')
@click.option('--pending', is_flag=True, help='Seulement les non complétés')
def checklist_list(category, phase, pending):
    """Liste les items de la checklist"""
    db = get_db()
    check = Checklist()

    with next(db.get_session()) as session:
        items = check.get_items(
            session, category=category, phase=phase,
            completed=False if pending else None
        )
        title = "Checklist"
        if category:
            title += f" - {category}"
        if phase:
            title += f" - {phase}"
        if pending:
            title += " - En attente"
        check.display_items(items, title)


@checklist.command('summary')
def checklist_summary():
    """Affiche le résumé de la checklist"""
    db = get_db()
    check = Checklist()

    with next(db.get_session()) as session:
        check.display_summary(session)


# ========== Journal ==========

@cli.group()
def journal():
    """Journal de chantier"""
    pass


@journal.command('add')
@click.option('--title', '-t', required=True, help='Titre de l\'entrée')
@click.option('--content', '-c', required=True, help='Contenu')
@click.option('--type', type=click.Choice(['NOTE', 'ISSUE', 'SOLUTION', 'PROGRESS']), default='NOTE')
@click.option('--weather', '-w', help='Conditions météo')
def journal_add(title, content, type, weather):
    """Ajoute une entrée au journal"""
    db = get_db()
    j = Journal()

    with next(db.get_session()) as session:
        entry = j.add_entry(session, title, content, entry_type=type, weather=weather)
        console.print(f"[green]✅ Entrée journal #{entry.id} créée[/green]")


@journal.command('list')
@click.option('--type', help='Filtrer par type')
@click.option('--recent', type=int, help='N derniers jours')
@click.option('--detailed', is_flag=True, help='Affichage détaillé')
def journal_list(type, recent, detailed):
    """Liste les entrées du journal"""
    db = get_db()
    j = Journal()

    with next(db.get_session()) as session:
        if recent:
            entries = j.get_recent_entries(session, days=recent)
            title = f"Journal - {recent} derniers jours"
        elif type:
            entries = j.get_entries_by_type(session, type)
            title = f"Journal - Type: {type}"
        else:
            entries = j.get_entries(session, limit=20)
            title = "Journal - 20 dernières entrées"

        j.display_entries(entries, title, detailed=detailed)


@journal.command('export')
@click.option('--output', '-o', help='Fichier de sortie')
def journal_export(output):
    """Exporte le journal en Markdown"""
    db = get_db()
    j = Journal()

    with next(db.get_session()) as session:
        filepath = j.export_to_markdown(session, output)
        console.print(f"[green]✅ Journal exporté: {filepath}[/green]")


# ========== Graphiques ==========

@cli.group()
def graph():
    """Génération de graphiques de progression"""
    pass


@graph.command('all')
@click.option('--output-dir', '-o', default='exports/graphs', help='Répertoire de sortie')
def graph_all(output_dir):
    """Génère tous les graphiques disponibles"""
    db = get_db()
    visualizer = ProjectVisualizer(output_dir)

    with next(db.get_session()) as session:
        console.print("\n[bold blue]📊 Génération des graphiques[/bold blue]\n")
        graphs = visualizer.generate_all_graphs(session)

        if graphs:
            console.print("[green]✅ Graphiques générés :[/green]")
            for graph_path in graphs:
                console.print(f"  - {graph_path.name}")
            console.print(f"\n[blue]📁 Dossier: {output_dir}[/blue]")
        else:
            console.print("[yellow]⚠️ Aucune donnée disponible pour générer des graphiques[/yellow]")


@graph.command('tasks')
@click.option('--output-dir', '-o', default='exports/graphs', help='Répertoire de sortie')
def graph_tasks(output_dir):
    """Génère le graphique des tâches par phase"""
    db = get_db()
    visualizer = ProjectVisualizer(output_dir)

    with next(db.get_session()) as session:
        console.print("\n[bold blue]📊 Graphique des tâches[/bold blue]\n")
        graph_path = visualizer.task_completion_by_phase(session)

        if graph_path:
            console.print(f"[green]✅ Graphique généré: {graph_path}[/green]")
        else:
            console.print("[yellow]⚠️ Aucune tâche disponible[/yellow]")


@graph.command('budget')
@click.option('--output-dir', '-o', default='exports/graphs', help='Répertoire de sortie')
def graph_budget(output_dir):
    """Génère le graphique du budget"""
    db = get_db()
    visualizer = ProjectVisualizer(output_dir)

    with next(db.get_session()) as session:
        console.print("\n[bold blue]📊 Graphique du budget[/bold blue]\n")
        graph_path = visualizer.budget_overview(session)

        if graph_path:
            console.print(f"[green]✅ Graphique généré: {graph_path}[/green]")
        else:
            console.print("[yellow]⚠️ Aucune donnée budgétaire disponible[/yellow]")


@graph.command('materials')
@click.option('--output-dir', '-o', default='exports/graphs', help='Répertoire de sortie')
def graph_materials(output_dir):
    """Génère le graphique des matériaux"""
    db = get_db()
    visualizer = ProjectVisualizer(output_dir)

    with next(db.get_session()) as session:
        console.print("\n[bold blue]📊 Graphique des matériaux[/bold blue]\n")
        graph_path = visualizer.materials_status(session)

        if graph_path:
            console.print(f"[green]✅ Graphique généré: {graph_path}[/green]")
        else:
            console.print("[yellow]⚠️ Aucun matériau disponible[/yellow]")


@graph.command('checklist')
@click.option('--output-dir', '-o', default='exports/graphs', help='Répertoire de sortie')
def graph_checklist(output_dir):
    """Génère le graphique de la checklist"""
    db = get_db()
    visualizer = ProjectVisualizer(output_dir)

    with next(db.get_session()) as session:
        console.print("\n[bold blue]📊 Graphique de la checklist[/bold blue]\n")
        graph_path = visualizer.checklist_progress(session)

        if graph_path:
            console.print(f"[green]✅ Graphique généré: {graph_path}[/green]")
        else:
            console.print("[yellow]⚠️ Aucun item de checklist disponible[/yellow]")


# ========== Import/Export JSON ==========

@cli.command('json-export')
@click.option('--output', '-o', default='exports/project_export.json', help='Fichier de sortie')
@click.option('--selective', is_flag=True, help='Export sélectif (demande quoi exporter)')
@click.option('--no-config', is_flag=True, help='Ne pas exporter la configuration')
@click.option('--no-tasks', is_flag=True, help='Ne pas exporter les tâches')
@click.option('--no-budget', is_flag=True, help='Ne pas exporter le budget')
@click.option('--no-materials', is_flag=True, help='Ne pas exporter les matériaux')
@click.option('--no-checklist', is_flag=True, help='Ne pas exporter la checklist')
@click.option('--no-journal', is_flag=True, help='Ne pas exporter le journal')
def json_export_cmd(output, selective, no_config, no_tasks, no_budget, no_materials, no_checklist, no_journal):
    """Exporte les données du projet en JSON"""
    db = get_db()
    handler = JSONHandler()

    with next(db.get_session()) as session:
        console.print("\n[bold blue]💾 Export JSON[/bold blue]\n")

        if selective or any([no_config, no_tasks, no_budget, no_materials, no_checklist, no_journal]):
            # Export sélectif
            filepath = handler.export_selective(
                session,
                output,
                include_config=not no_config,
                include_tasks=not no_tasks,
                include_budget=not no_budget,
                include_materials=not no_materials,
                include_checklist=not no_checklist,
                include_journal=not no_journal
            )
            console.print(f"[green]✅ Export sélectif réussi: {filepath}[/green]")
        else:
            # Export complet
            filepath = handler.export_all(session, output)
            console.print(f"[green]✅ Export complet réussi: {filepath}[/green]")

        # Afficher les statistiques
        import json
        with open(filepath, 'r') as f:
            data = json.load(f)

        if 'statistics' in data:
            table = Table(title="Statistiques de l'export")
            table.add_column("Type", style="cyan")
            table.add_column("Nombre", style="green", justify="right")

            for key, value in data['statistics'].items():
                table.add_row(key.replace('total_', '').replace('_', ' ').title(), str(value))

            console.print()
            console.print(table)


@cli.command('json-import')
@click.argument('json_file', type=click.Path(exists=True))
@click.option('--mode', type=click.Choice(['add', 'replace', 'update']), default='add',
              help='Mode d\'import (add=ajouter, replace=tout remplacer, update=mettre à jour)')
@click.option('--force', is_flag=True, help='Ne pas demander de confirmation')
@click.option('--validate-only', is_flag=True, help='Valider seulement sans importer')
def json_import_cmd(json_file, mode, force, validate_only):
    """Importe des données depuis un fichier JSON"""
    handler = JSONHandler()

    # Valider le fichier
    console.print("\n[bold blue]📥 Import JSON[/bold blue]\n")
    console.print("[cyan]Validation du fichier...[/cyan]")

    validation = handler.validate_json(json_file)

    if not validation['valid']:
        console.print("[red]❌ Fichier JSON invalide :[/red]")
        for error in validation['errors']:
            console.print(f"  - {error}")
        return

    # Afficher les résultats de validation
    console.print("[green]✅ Fichier JSON valide[/green]\n")

    if validation['summary']:
        table = Table(title="Contenu du fichier")
        table.add_column("Type", style="cyan")
        table.add_column("Nombre", style="green", justify="right")

        for key, value in validation['summary'].items():
            if key == 'has_config':
                table.add_row("Configuration", "Oui" if value else "Non")
            else:
                table.add_row(key.replace('_', ' ').title(), str(value))

        console.print(table)
        console.print()

    if validate_only:
        return

    # Demander confirmation
    if not force and mode == 'replace':
        if not click.confirm(
            "\n⚠️  Mode REPLACE: Toutes les données existantes seront supprimées. Continuer ?"
        ):
            console.print("[yellow]Import annulé[/yellow]")
            return
    elif not force:
        if not click.confirm(f"\nImporter avec le mode '{mode}' ?"):
            console.print("[yellow]Import annulé[/yellow]")
            return

    # Importer
    db = get_db()
    with next(db.get_session()) as session:
        console.print(f"\n[cyan]Import en cours (mode: {mode})...[/cyan]\n")
        stats = handler.import_all(session, json_file, mode=mode)

        # Afficher les statistiques
        console.print("[green]✅ Import réussi :[/green]\n")

        result_table = Table(title="Résultats de l'import")
        result_table.add_column("Type", style="cyan")
        result_table.add_column("Importés", style="green", justify="right")

        for key, value in stats.items():
            if key != 'errors' and value > 0:
                result_table.add_row(key.replace('_', ' ').title(), str(value))

        console.print(result_table)

        if stats.get('errors', 0) > 0:
            console.print(f"\n[yellow]⚠️ {stats['errors']} erreurs durant l'import[/yellow]")


if __name__ == '__main__':
    cli()
