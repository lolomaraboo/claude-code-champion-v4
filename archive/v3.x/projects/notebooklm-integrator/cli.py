#!/usr/bin/env python3
"""
NotebookLM Integrator CLI - Import and analyze NotebookLM transcriptions
"""

import click
import json
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from datetime import datetime
import sys

# Add current directory to path for local imports
sys.path.insert(0, str(Path(__file__).parent))

from notebooklm_parser import NotebookLMParser, NotebookContent
from content_analyzer import ContentAnalyzer, AnalysisResult
from event_emitter import NotebookLMEventEmitter
from stats_visualizer import StatsVisualizer

console = Console()


class NotebookLMIntegrator:
    """Main integrator class"""

    def __init__(self):
        self.ccc_root = Path(__file__).parent.parent.parent
        self.data_dir = self.ccc_root / ".mem0" / "notebooklm"
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.imports_file = self.data_dir / "imports.json"
        self.parser = NotebookLMParser()
        self.analyzer = ContentAnalyzer(self.ccc_root)
        self.event_emitter = NotebookLMEventEmitter(self.ccc_root)
        self.visualizer = StatsVisualizer(self.data_dir)

    def load_imports(self) -> dict:
        """Load import history"""
        if self.imports_file.exists():
            with open(self.imports_file, 'r') as f:
                return json.load(f)
        return {'imports': []}

    def save_import(self, import_data: dict) -> None:
        """Save import to history"""
        imports = self.load_imports()
        imports['imports'].append(import_data)

        with open(self.imports_file, 'w') as f:
            json.dump(imports, f, indent=2)

    def save_import_update(self, imports: dict) -> None:
        """Update the imports file"""
        with open(self.imports_file, 'w') as f:
            json.dump(imports, f, indent=2)

    def import_html(self, html_path: Path, auto_analyze: bool = True) -> dict:
        """Import a NotebookLM HTML export"""
        console.print(f"\n[cyan]📥 Importing NotebookLM export from:[/cyan] {html_path}")

        # Parse HTML
        try:
            notes = self.parser.parse_file(html_path)
        except Exception as e:
            console.print(f"[red]❌ Error parsing HTML:[/red] {e}")
            return None

        console.print(f"[green]✅ Parsed {len(notes)} notes[/green]\n")

        # Save parsed notes
        import_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        notes_dir = self.data_dir / "notes" / import_id
        notes_dir.mkdir(parents=True, exist_ok=True)

        # Export to JSON and Markdown
        json_path = notes_dir / "notes.json"
        self.parser.export_to_json(json_path)

        md_dir = notes_dir / "markdown"
        md_files = self.parser.export_to_markdown(md_dir)

        console.print(f"[green]✅ Exported to:[/green]")
        console.print(f"  • JSON: {json_path}")
        console.print(f"  • Markdown: {md_dir} ({len(md_files)} files)\n")

        # Save import record
        import_data = {
            'import_id': import_id,
            'imported_at': datetime.now().isoformat(),
            'source_file': str(html_path),
            'notes_count': len(notes),
            'notes_dir': str(notes_dir),
            'analyzed': False
        }
        self.save_import(import_data)

        # Emit event to Event Bus
        self.event_emitter.emit_imported(
            import_id=import_id,
            notes_count=len(notes),
            source_file=str(html_path)
        )

        # Auto-analyze if requested
        if auto_analyze:
            self.analyze_import(import_id)
            import_data['analyzed'] = True

        return import_data

    def analyze_import(self, import_id: str) -> None:
        """Analyze an imported NotebookLM export"""
        console.print(f"\n[cyan]🔍 Analyzing import {import_id}...[/cyan]\n")

        # Load notes
        notes_dir = self.data_dir / "notes" / import_id
        json_path = notes_dir / "notes.json"

        if not json_path.exists():
            console.print(f"[red]❌ Import {import_id} not found[/red]")
            return

        with open(json_path, 'r') as f:
            data = json.load(f)
            notes = data['notes']

        # Analyze each note
        all_tool_suggestions = []
        all_idea_suggestions = []
        all_insights = []
        all_topics = set()
        created_ideas = []

        for note in notes:
            console.print(f"[dim]Analyzing: {note['title']}[/dim]")

            analysis = self.analyzer.analyze_content(
                content=note['content'],
                title=note['title'],
                context=f"Source: NotebookLM {note['source_type']}"
            )

            all_tool_suggestions.extend(analysis.tool_suggestions)
            all_idea_suggestions.extend(analysis.idea_suggestions)
            all_insights.extend(analysis.key_insights)
            all_topics.update(analysis.topics)

            # Create ideas in CCC (ignore errors for individual ideas)
            try:
                idea_ids = self.analyzer.create_ideas_from_analysis(analysis)
                created_ideas.extend(idea_ids)
            except Exception as e:
                console.print(f"[yellow]⚠️  Warning: Some ideas could not be created: {e}[/yellow]")

        # Save analysis results
        analysis_path = notes_dir / "analysis.json"
        analysis_data = {
            'analyzed_at': datetime.now().isoformat(),
            'tool_suggestions': all_tool_suggestions,
            'idea_suggestions': all_idea_suggestions,
            'key_insights': all_insights[:20],  # Top 20
            'topics': list(all_topics)[:30],  # Top 30
            'created_ideas': created_ideas
        }

        with open(analysis_path, 'w') as f:
            json.dump(analysis_data, f, indent=2)

        # Update import record to mark as analyzed
        imports = self.load_imports()
        for imp in imports['imports']:
            if imp['import_id'] == import_id:
                imp['analyzed'] = True
                break
        self.save_import_update(imports)

        # Emit events to Event Bus
        self.event_emitter.emit_analyzed(import_id, analysis_data)
        if created_ideas:
            self.event_emitter.emit_idea_created(import_id, created_ideas)

        # Display results
        self._display_analysis_results(analysis_data)

    def _display_analysis_results(self, analysis: dict) -> None:
        """Display analysis results in a nice format"""
        console.print(Panel.fit(
            "[bold green]✨ Analysis Complete![/bold green]",
            box=box.DOUBLE
        ))

        # Tool suggestions
        if analysis['tool_suggestions']:
            console.print("\n[bold cyan]🔧 Tool Integration Suggestions:[/bold cyan]")
            table = Table(show_header=True, box=box.SIMPLE)
            table.add_column("Tool", style="cyan")
            table.add_column("Reason", style="white")
            table.add_column("Priority", style="yellow")

            for tool in analysis['tool_suggestions'][:10]:
                table.add_row(
                    tool['tool'],
                    tool['reason'][:60] + "..." if len(tool['reason']) > 60 else tool['reason'],
                    tool['priority']
                )

            console.print(table)

        # Idea suggestions
        if analysis['idea_suggestions']:
            console.print(f"\n[bold cyan]💡 Generated {len(analysis['idea_suggestions'])} Idea Suggestions[/bold cyan]")

        # Created ideas
        if analysis['created_ideas']:
            console.print(f"\n[bold green]✅ Created {len(analysis['created_ideas'])} ideas in CCC:[/bold green]")
            for idea_id in analysis['created_ideas']:
                console.print(f"  • Idea #{idea_id}")

        # Topics
        if analysis['topics']:
            console.print(f"\n[bold cyan]📚 Main Topics:[/bold cyan]")
            console.print(f"  {', '.join(analysis['topics'][:15])}")

        console.print()

    def list_imports(self) -> None:
        """List all imports"""
        imports = self.load_imports()

        if not imports['imports']:
            console.print("[yellow]No imports found[/yellow]")
            return

        table = Table(show_header=True, box=box.ROUNDED)
        table.add_column("Import ID", style="cyan")
        table.add_column("Date", style="white")
        table.add_column("Notes", style="yellow")
        table.add_column("Analyzed", style="green")

        for imp in imports['imports']:
            table.add_row(
                imp['import_id'],
                imp['imported_at'][:19],
                str(imp['notes_count']),
                "✅" if imp.get('analyzed', False) else "⏳"
            )

        console.print(table)

    def show_import(self, import_id: str) -> None:
        """Show details of a specific import"""
        notes_dir = self.data_dir / "notes" / import_id
        json_path = notes_dir / "notes.json"
        analysis_path = notes_dir / "analysis.json"

        if not json_path.exists():
            console.print(f"[red]❌ Import {import_id} not found[/red]")
            return

        # Load notes
        with open(json_path, 'r') as f:
            data = json.load(f)

        console.print(Panel.fit(
            f"[bold]Import {import_id}[/bold]\n"
            f"Exported: {data['exported_at'][:19]}\n"
            f"Total notes: {data['total_notes']}",
            box=box.DOUBLE
        ))

        # Show notes
        table = Table(show_header=True, box=box.SIMPLE)
        table.add_column("#", style="cyan", width=3)
        table.add_column("Title", style="white")
        table.add_column("Type", style="yellow")
        table.add_column("Words", style="green")

        for i, note in enumerate(data['notes'], 1):
            table.add_row(
                str(i),
                note['title'][:50],
                note['source_type'],
                str(note['metadata']['word_count'])
            )

        console.print(table)

        # Show analysis if available
        if analysis_path.exists():
            with open(analysis_path, 'r') as f:
                analysis = json.load(f)
            console.print(f"\n[green]✅ Analyzed: {analysis['analyzed_at'][:19]}[/green]")
            console.print(f"  • Created {len(analysis.get('created_ideas', []))} ideas")
            console.print(f"  • Found {len(analysis.get('tool_suggestions', []))} tool suggestions")


@click.group()
def cli():
    """NotebookLM Integrator - Import and analyze NotebookLM transcriptions"""
    pass


@cli.command()
@click.argument('html_file', type=click.Path(exists=True))
@click.option('--no-analyze', is_flag=True, help='Skip automatic analysis')
def import_notes(html_file, no_analyze):
    """Import NotebookLM HTML export"""
    integrator = NotebookLMIntegrator()
    integrator.import_html(Path(html_file), auto_analyze=not no_analyze)


@cli.command()
@click.argument('import_id')
def analyze(import_id):
    """Analyze an imported NotebookLM export"""
    integrator = NotebookLMIntegrator()
    integrator.analyze_import(import_id)


@cli.command()
def list():
    """List all imports"""
    integrator = NotebookLMIntegrator()
    integrator.list_imports()


@cli.command()
@click.argument('import_id')
def show(import_id):
    """Show details of a specific import"""
    integrator = NotebookLMIntegrator()
    integrator.show_import(import_id)


@cli.command()
def stats():
    """Show statistics"""
    integrator = NotebookLMIntegrator()
    imports = integrator.load_imports()

    total = len(imports['imports'])
    analyzed = sum(1 for imp in imports['imports'] if imp.get('analyzed', False))
    total_notes = sum(imp['notes_count'] for imp in imports['imports'])

    console.print(Panel.fit(
        f"[bold cyan]NotebookLM Integrator Statistics[/bold cyan]\n\n"
        f"Total imports: {total}\n"
        f"Analyzed: {analyzed}\n"
        f"Total notes: {total_notes}",
        box=box.DOUBLE
    ))


@cli.command()
def dashboard():
    """🎨 Show beautiful analytics dashboard with charts"""
    integrator = NotebookLMIntegrator()
    imports = integrator.load_imports()

    # Load all analysis results
    analysis_results = []
    for imp in imports['imports']:
        if imp.get('analyzed', False):
            analysis_path = integrator.data_dir / "notes" / imp['import_id'] / "analysis.json"
            if analysis_path.exists():
                with open(analysis_path, 'r') as f:
                    analysis_results.append(json.load(f))

    # Generate and display dashboard
    dashboard = integrator.visualizer.generate_full_dashboard(
        imports['imports'],
        analysis_results
    )

    console.print(dashboard)


if __name__ == '__main__':
    cli()
