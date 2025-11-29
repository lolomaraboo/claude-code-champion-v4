#!/usr/bin/env python3
"""
NotebookLM Parser - Extract and structure transcriptions from NotebookLM exports
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from bs4 import BeautifulSoup
from datetime import datetime


@dataclass
class NotebookContent:
    """Structured representation of a NotebookLM note"""
    title: str
    content: str
    source_type: str  # 'transcript', 'note', 'audio_overview'
    created_at: Optional[str] = None
    tags: List[str] = None
    metadata: Dict = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.metadata is None:
            self.metadata = {}


class NotebookLMParser:
    """Parser for NotebookLM HTML exports"""

    def __init__(self):
        self.parsed_notes = []

    def parse_html_export(self, html_content: str) -> List[NotebookContent]:
        """
        Parse HTML content from NotebookLM export

        Args:
            html_content: Raw HTML string from DevTools extraction

        Returns:
            List of structured NotebookContent objects
        """
        soup = BeautifulSoup(html_content, 'html.parser')

        # Find the elements-container div
        container = soup.find('div', class_='elements-container')
        if not container:
            # Try alternative selectors
            container = soup.find('div', {'class': re.compile(r'.*notes.*|.*content.*', re.I)})

        if not container:
            raise ValueError("Could not find notes container in HTML. Please ensure you copied the correct element.")

        notes = self._extract_notes(container)
        self.parsed_notes = notes
        return notes

    def _extract_notes(self, container) -> List[NotebookContent]:
        """Extract individual notes from the container"""
        notes = []

        # Try to find individual note elements
        # NotebookLM structure may vary, we'll try multiple patterns
        note_elements = (
            container.find_all('div', class_=re.compile(r'.*note.*|.*item.*', re.I)) or
            container.find_all('article') or
            container.find_all('section')
        )

        if not note_elements:
            # Fallback: treat entire container as single note
            note_elements = [container]

        for element in note_elements:
            note = self._parse_note_element(element)
            if note:
                notes.append(note)

        return notes

    def _parse_note_element(self, element) -> Optional[NotebookContent]:
        """Parse a single note element"""
        # Extract title
        title_elem = (
            element.find('h1') or
            element.find('h2') or
            element.find('h3') or
            element.find(class_=re.compile(r'.*title.*|.*heading.*', re.I))
        )
        title = title_elem.get_text(strip=True) if title_elem else "Untitled Note"

        # Extract content (all text excluding title)
        if title_elem:
            title_elem.extract()

        content = element.get_text(separator='\n', strip=True)

        if not content:
            return None

        # Detect source type
        source_type = self._detect_source_type(content, title)

        # Extract tags (if any)
        tags = self._extract_tags(element)

        return NotebookContent(
            title=title,
            content=content,
            source_type=source_type,
            created_at=datetime.now().isoformat(),
            tags=tags,
            metadata={
                'word_count': len(content.split()),
                'char_count': len(content)
            }
        )

    def _detect_source_type(self, content: str, title: str) -> str:
        """Detect the type of content"""
        lower_content = content.lower()
        lower_title = title.lower()

        # Patterns for different types
        if any(keyword in lower_title or keyword in lower_content[:200]
               for keyword in ['transcript', 'transcription', 'audio overview']):
            return 'transcript'
        elif any(keyword in lower_title
                 for keyword in ['audio', 'podcast', 'overview']):
            return 'audio_overview'
        else:
            return 'note'

    def _extract_tags(self, element) -> List[str]:
        """Extract tags if present in the HTML"""
        tags = []

        # Look for tag elements
        tag_elements = element.find_all(class_=re.compile(r'.*tag.*|.*label.*', re.I))
        for tag_elem in tag_elements:
            tag_text = tag_elem.get_text(strip=True)
            if tag_text:
                tags.append(tag_text)

        return tags

    def parse_file(self, file_path: Path) -> List[NotebookContent]:
        """
        Parse a NotebookLM HTML export file

        Args:
            file_path: Path to the HTML file

        Returns:
            List of structured NotebookContent objects
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        return self.parse_html_export(html_content)

    def export_to_json(self, output_path: Path) -> None:
        """Export parsed notes to JSON"""
        if not self.parsed_notes:
            raise ValueError("No notes to export. Parse content first.")

        data = {
            'exported_at': datetime.now().isoformat(),
            'total_notes': len(self.parsed_notes),
            'notes': [asdict(note) for note in self.parsed_notes]
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def export_to_markdown(self, output_dir: Path) -> List[Path]:
        """
        Export parsed notes to individual Markdown files

        Returns:
            List of created file paths
        """
        if not self.parsed_notes:
            raise ValueError("No notes to export. Parse content first.")

        output_dir.mkdir(parents=True, exist_ok=True)
        created_files = []

        for i, note in enumerate(self.parsed_notes):
            # Create safe filename
            safe_title = re.sub(r'[^\w\s-]', '', note.title)[:50]
            filename = f"{i+1:03d}_{safe_title}.md"
            file_path = output_dir / filename

            # Create markdown content
            md_content = self._note_to_markdown(note)

            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(md_content)

            created_files.append(file_path)

        return created_files

    def _note_to_markdown(self, note: NotebookContent) -> str:
        """Convert a NotebookContent to Markdown format"""
        lines = [
            f"# {note.title}",
            "",
            f"**Type:** {note.source_type}",
            f"**Created:** {note.created_at}",
        ]

        if note.tags:
            lines.append(f"**Tags:** {', '.join(note.tags)}")

        lines.extend([
            "",
            "---",
            "",
            note.content,
            "",
            "---",
            "",
            "## Metadata",
            f"- Word count: {note.metadata.get('word_count', 'N/A')}",
            f"- Character count: {note.metadata.get('char_count', 'N/A')}",
        ])

        return '\n'.join(lines)


if __name__ == '__main__':
    # Example usage
    parser = NotebookLMParser()

    # Example: Parse from file
    # notes = parser.parse_file(Path('notebooklm_export.html'))
    # parser.export_to_json(Path('notes.json'))
    # parser.export_to_markdown(Path('notes_md/'))

    print("NotebookLM Parser ready. Use parse_file() or parse_html_export() to get started.")
