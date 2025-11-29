# NotebookLM Integrator

Import and analyze NotebookLM transcriptions to automatically generate ideas and tool suggestions for CCC.

## Features

- 📥 **Import NotebookLM Exports**: Parse HTML exports from NotebookLM
- 🔍 **Content Analysis**: Extract insights, tools, and ideas from transcriptions
- 💡 **Auto-Idea Generation**: Automatically create ideas in CCC based on content
- 🏷️ **Smart Tagging**: Categorize and tag ideas intelligently
- 📊 **Analytics**: Track imports and analyze patterns

## Installation

```bash
# Install dependencies
pip3 install -r requirements.txt
```

## Usage

### 1. Export from NotebookLM

Since NotebookLM doesn't have a public API, you need to manually export your notes:

**Method 1: DevTools (Recommended)**

1. Open your NotebookLM notebook
2. Press F12 to open DevTools
3. Find the `<div>` element with class `elements-container`
4. Right-click → Copy → Copy element
5. Paste into a file (e.g., `notebooklm_export.html`)

**Method 2: Google Takeout**

1. Go to Google Takeout
2. Select NotebookLM data
3. Download the export

### 2. Import into CCC

```bash
# Import and auto-analyze
./ccc notebooklm import notebooklm_export.html

# Import without analysis
./ccc notebooklm import notebooklm_export.html --no-analyze

# List all imports
./ccc notebooklm list

# Show import details
./ccc notebooklm show 20251114_123456

# Analyze an existing import
./ccc notebooklm analyze 20251114_123456

# Show statistics
./ccc notebooklm stats
```

## How It Works

1. **Parse HTML**: Extracts structured notes from NotebookLM HTML
2. **Analyze Content**: Uses pattern matching to identify:
   - Tool integration opportunities
   - Feature ideas
   - Key insights
   - Main topics
3. **Create Ideas**: Automatically creates ideas in CCC's idea system
4. **Track History**: Maintains import history and analysis results

## Analysis Features

The analyzer detects:

- **Tools**: pytest, docker, notion, llm integrations, monitoring, caching, etc.
- **Features**: dashboards, automation, integrations, search, export/import
- **Enhancements**: performance optimizations, bug fixes
- **Insights**: key takeaways, best practices, recommendations

## Configuration

Edit `config.yaml` to customize:

- Auto-idea creation settings
- Confidence thresholds
- Priority levels
- Event emission
- Default tags

## File Structure

```
.mem0/notebooklm/
├── imports.json          # Import history
└── notes/
    └── 20251114_123456/  # Import ID
        ├── notes.json    # Structured notes
        ├── analysis.json # Analysis results
        └── markdown/     # Markdown exports
            ├── 001_note1.md
            └── 002_note2.md
```

## Event Integration

Emits events to CCC Event Bus:
- `notebooklm.imported`: When new content is imported
- `notebooklm.analyzed`: When analysis completes
- `notebooklm.idea_created`: When ideas are created

## Examples

### Import a transcript

```bash
./ccc notebooklm import ~/Downloads/podcast_transcript.html
```

Output:
```
📥 Importing NotebookLM export from: /Users/you/Downloads/podcast_transcript.html
✅ Parsed 3 notes

✅ Exported to:
  • JSON: .mem0/notebooklm/notes/20251114_143022/notes.json
  • Markdown: .mem0/notebooklm/notes/20251114_143022/markdown (3 files)

🔍 Analyzing import 20251114_143022...

✨ Analysis Complete!

🔧 Tool Integration Suggestions:
┌────────────────────┬──────────────────────────────────┬──────────┐
│ Tool               │ Reason                           │ Priority │
├────────────────────┼──────────────────────────────────┼──────────┤
│ notion-api         │ Note-taking system mentioned     │ high     │
│ llm-integration    │ AI/LLM capabilities mentioned    │ high     │
│ monitoring-system  │ Monitoring/metrics mentioned     │ medium   │
└────────────────────┴──────────────────────────────────┴──────────┘

💡 Generated 5 Idea Suggestions

✅ Created 8 ideas in CCC:
  • Idea #42
  • Idea #43
  • Idea #44
  ...
```

## Future Enhancements

- [ ] LLM-based analysis (more accurate insights)
- [ ] Notion integration (direct sync)
- [ ] Automatic duplicate detection
- [ ] Sentiment analysis
- [ ] Topic clustering
- [ ] Trend detection over time
- [ ] Export to other formats (PDF, DOCX)

## Contributing

This module follows CCC's modular architecture. See main CCC documentation for development guidelines.
