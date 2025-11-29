"""
Module 5: Journal de Chantier
Documentation quotidienne du chantier, notes, photos et incidents
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown
import json
from pathlib import Path

from models import JournalEntry
from database import get_db

console = Console()


class Journal:
    """Gestionnaire de journal de chantier"""

    def __init__(self):
        self.db = get_db()
        self.photos_dir = Path("journal_photos")
        self.photos_dir.mkdir(exist_ok=True)

    def add_entry(
        self,
        session: Session,
        title: str,
        content: str,
        entry_type: str = "NOTE",
        date: datetime = None,
        weather: str = None,
        people_present: List[str] = None,
        task_id: int = None,
        photos: List[str] = None,
        attachments: List[str] = None
    ) -> JournalEntry:
        """Ajoute une entrée au journal"""
        entry = JournalEntry(
            date=date or datetime.now(),
            title=title,
            content=content,
            entry_type=entry_type,
            weather=weather,
            people_present=json.dumps(people_present) if people_present else None,
            task_id=task_id,
            photos=json.dumps(photos) if photos else None,
            attachments=json.dumps(attachments) if attachments else None
        )
        session.add(entry)
        session.commit()
        return entry

    def update_entry(
        self,
        session: Session,
        entry_id: int,
        title: str = None,
        content: str = None,
        entry_type: str = None,
        weather: str = None,
        people_present: List[str] = None
    ) -> JournalEntry:
        """Met à jour une entrée"""
        entry = session.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
        if not entry:
            raise ValueError(f"Entrée journal #{entry_id} introuvable")

        if title:
            entry.title = title
        if content:
            entry.content = content
        if entry_type:
            entry.entry_type = entry_type
        if weather:
            entry.weather = weather
        if people_present:
            entry.people_present = json.dumps(people_present)

        entry.updated_at = datetime.now()
        session.commit()
        return entry

    def add_photo(
        self,
        session: Session,
        entry_id: int,
        photo_path: str
    ) -> JournalEntry:
        """Ajoute une photo à une entrée"""
        entry = session.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
        if not entry:
            raise ValueError(f"Entrée journal #{entry_id} introuvable")

        photos = json.loads(entry.photos) if entry.photos else []
        photos.append(photo_path)
        entry.photos = json.dumps(photos)
        entry.updated_at = datetime.now()

        session.commit()
        return entry

    def add_attachment(
        self,
        session: Session,
        entry_id: int,
        attachment_path: str
    ) -> JournalEntry:
        """Ajoute une pièce jointe à une entrée"""
        entry = session.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
        if not entry:
            raise ValueError(f"Entrée journal #{entry_id} introuvable")

        attachments = json.loads(entry.attachments) if entry.attachments else []
        attachments.append(attachment_path)
        entry.attachments = json.dumps(attachments)
        entry.updated_at = datetime.now()

        session.commit()
        return entry

    def get_entries(
        self,
        session: Session,
        entry_type: str = None,
        task_id: int = None,
        start_date: datetime = None,
        end_date: datetime = None,
        limit: int = None
    ) -> List[JournalEntry]:
        """Récupère les entrées du journal"""
        query = session.query(JournalEntry)

        if entry_type:
            query = query.filter(JournalEntry.entry_type == entry_type)
        if task_id:
            query = query.filter(JournalEntry.task_id == task_id)
        if start_date:
            query = query.filter(JournalEntry.date >= start_date)
        if end_date:
            query = query.filter(JournalEntry.date <= end_date)

        query = query.order_by(JournalEntry.date.desc())

        if limit:
            query = query.limit(limit)

        return query.all()

    def get_entry(self, session: Session, entry_id: int) -> Optional[JournalEntry]:
        """Récupère une entrée par son ID"""
        return session.query(JournalEntry).filter(JournalEntry.id == entry_id).first()

    def delete_entry(self, session: Session, entry_id: int) -> bool:
        """Supprime une entrée"""
        entry = self.get_entry(session, entry_id)
        if entry:
            session.delete(entry)
            session.commit()
            return True
        return False

    def get_recent_entries(self, session: Session, days: int = 7) -> List[JournalEntry]:
        """Récupère les entrées récentes"""
        start_date = datetime.now() - timedelta(days=days)
        return self.get_entries(session, start_date=start_date)

    def get_entries_by_type(self, session: Session, entry_type: str) -> List[JournalEntry]:
        """Récupère les entrées par type"""
        return self.get_entries(session, entry_type=entry_type)

    def get_issues(self, session: Session) -> List[JournalEntry]:
        """Récupère les problèmes signalés"""
        return self.get_entries_by_type(session, "ISSUE")

    def get_solutions(self, session: Session) -> List[JournalEntry]:
        """Récupère les solutions documentées"""
        return self.get_entries_by_type(session, "SOLUTION")

    def search_entries(self, session: Session, search_term: str) -> List[JournalEntry]:
        """Recherche dans les entrées du journal"""
        search = f"%{search_term}%"
        return session.query(JournalEntry).filter(
            (JournalEntry.title.ilike(search)) |
            (JournalEntry.content.ilike(search))
        ).order_by(JournalEntry.date.desc()).all()

    def get_journal_stats(self, session: Session) -> Dict:
        """Génère des statistiques sur le journal"""
        all_entries = session.query(JournalEntry).all()
        total = len(all_entries)

        if total == 0:
            return {
                "total_entries": 0,
                "by_type": {},
                "entries_with_photos": 0,
                "total_photos": 0,
                "recent_days": 0
            }

        # Par type
        by_type = {}
        for entry in all_entries:
            entry_type = entry.entry_type or "NOTE"
            by_type[entry_type] = by_type.get(entry_type, 0) + 1

        # Photos
        entries_with_photos = len([e for e in all_entries if e.photos])
        total_photos = sum(
            len(json.loads(e.photos)) for e in all_entries if e.photos
        )

        # Activité récente
        recent = self.get_recent_entries(session, days=7)
        recent_days = len(set(e.date.date() for e in recent))

        # Première et dernière entrée
        dates = [e.date for e in all_entries]
        first_entry = min(dates) if dates else None
        last_entry = max(dates) if dates else None

        return {
            "total_entries": total,
            "by_type": by_type,
            "entries_with_photos": entries_with_photos,
            "total_photos": total_photos,
            "recent_entries_7days": len(recent),
            "active_days_last_7": recent_days,
            "first_entry_date": first_entry,
            "last_entry_date": last_entry
        }

    def display_entries(self, entries: List[JournalEntry], title: str = "Journal de Chantier", detailed: bool = False):
        """Affiche les entrées du journal"""
        if not entries:
            console.print("[yellow]Aucune entrée à afficher[/yellow]")
            return

        if detailed:
            # Affichage détaillé
            for entry in entries:
                self.display_entry_detail(entry)
                console.print()
        else:
            # Tableau compact
            table = Table(title=title, show_header=True, header_style="bold magenta")
            table.add_column("ID", style="cyan", width=6)
            table.add_column("Date", style="blue")
            table.add_column("Type", style="yellow")
            table.add_column("Titre", style="white")
            table.add_column("Météo")
            table.add_column("Photos", justify="center")

            for entry in entries:
                # Type avec couleur
                type_colors = {
                    "NOTE": "white",
                    "ISSUE": "red",
                    "SOLUTION": "green",
                    "PROGRESS": "blue"
                }
                type_color = type_colors.get(entry.entry_type, "white")
                type_display = f"[{type_color}]{entry.entry_type}[/{type_color}]"

                # Photos
                photo_count = 0
                if entry.photos:
                    photo_count = len(json.loads(entry.photos))
                photo_display = f"📷 {photo_count}" if photo_count > 0 else "-"

                table.add_row(
                    str(entry.id),
                    entry.date.strftime("%Y-%m-%d %H:%M"),
                    type_display,
                    entry.title,
                    entry.weather or "-",
                    photo_display
                )

            console.print(table)

    def display_entry_detail(self, entry: JournalEntry):
        """Affiche le détail d'une entrée"""
        # Type avec emoji
        type_emojis = {
            "NOTE": "📝",
            "ISSUE": "⚠️",
            "SOLUTION": "✅",
            "PROGRESS": "📊"
        }
        emoji = type_emojis.get(entry.entry_type, "📝")

        # Header
        header = f"{emoji} {entry.title}"

        # Contenu
        content_lines = [
            f"**Date:** {entry.date.strftime('%Y-%m-%d %H:%M')}",
            f"**Type:** {entry.entry_type}",
        ]

        if entry.weather:
            content_lines.append(f"**Météo:** {entry.weather}")

        if entry.people_present:
            people = json.loads(entry.people_present)
            content_lines.append(f"**Présents:** {', '.join(people)}")

        content_lines.append("")
        content_lines.append("**Notes:**")
        content_lines.append(entry.content)

        # Photos
        if entry.photos:
            photos = json.loads(entry.photos)
            content_lines.append("")
            content_lines.append(f"**Photos ({len(photos)}):**")
            for photo in photos:
                content_lines.append(f"  - {photo}")

        # Pièces jointes
        if entry.attachments:
            attachments = json.loads(entry.attachments)
            content_lines.append("")
            content_lines.append(f"**Pièces jointes ({len(attachments)}):**")
            for att in attachments:
                content_lines.append(f"  - {att}")

        content = "\n".join(content_lines)

        # Couleur du panel selon le type
        border_colors = {
            "NOTE": "blue",
            "ISSUE": "red",
            "SOLUTION": "green",
            "PROGRESS": "cyan"
        }
        border_color = border_colors.get(entry.entry_type, "white")

        console.print(Panel(Markdown(content), title=header, border_style=border_color))

    def display_stats(self, session: Session):
        """Affiche les statistiques du journal"""
        stats = self.get_journal_stats(session)

        if stats["total_entries"] == 0:
            console.print("[yellow]Le journal est vide[/yellow]")
            return

        stats_text = f"""
📚 Total d'entrées : {stats['total_entries']}
📷 Entrées avec photos : {stats['entries_with_photos']}
🖼️ Total de photos : {stats['total_photos']}

📅 Derniers 7 jours :
  - {stats['recent_entries_7days']} entrées
  - {stats['active_days_last_7']} jours actifs

⏰ Période couverte :
  - Première entrée : {stats['first_entry_date'].strftime('%Y-%m-%d') if stats['first_entry_date'] else 'N/A'}
  - Dernière entrée : {stats['last_entry_date'].strftime('%Y-%m-%d') if stats['last_entry_date'] else 'N/A'}
        """

        console.print(Panel(stats_text, title="Statistiques du Journal", border_style="green"))

        # Par type
        if stats["by_type"]:
            console.print("\n[bold]Entrées par Type:[/bold]")
            type_table = Table(show_header=True)
            type_table.add_column("Type", style="cyan")
            type_table.add_column("Nombre", justify="right", style="yellow")

            for entry_type, count in stats["by_type"].items():
                type_table.add_row(entry_type, str(count))

            console.print(type_table)

    def export_to_markdown(self, session: Session, output_file: str = None) -> str:
        """Exporte le journal au format Markdown"""
        if output_file is None:
            output_file = f"journal_chantier_{datetime.now().strftime('%Y%m%d')}.md"

        entries = self.get_entries(session)
        entries.reverse()  # Ordre chronologique

        lines = [
            "# Journal de Chantier - Studio d'Enregistrement",
            "",
            f"Généré le {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "---",
            ""
        ]

        current_date = None
        for entry in entries:
            entry_date = entry.date.date()

            # Nouveau jour
            if entry_date != current_date:
                current_date = entry_date
                lines.append("")
                lines.append(f"## {entry_date.strftime('%A %d %B %Y')}")
                lines.append("")

            # Type avec emoji
            type_emojis = {
                "NOTE": "📝",
                "ISSUE": "⚠️",
                "SOLUTION": "✅",
                "PROGRESS": "📊"
            }
            emoji = type_emojis.get(entry.entry_type, "📝")

            lines.append(f"### {emoji} {entry.title}")
            lines.append(f"*{entry.date.strftime('%H:%M')}*")

            if entry.weather:
                lines.append(f"**Météo:** {entry.weather}")

            if entry.people_present:
                people = json.loads(entry.people_present)
                lines.append(f"**Présents:** {', '.join(people)}")

            lines.append("")
            lines.append(entry.content)

            if entry.photos:
                photos = json.loads(entry.photos)
                lines.append("")
                lines.append(f"**Photos:** {len(photos)} photo(s)")

            lines.append("")
            lines.append("---")
            lines.append("")

        content = "\n".join(lines)

        # Écrire le fichier
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(content)

        return output_file
