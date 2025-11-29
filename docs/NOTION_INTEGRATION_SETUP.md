# Notion MCP Integration - Setup Guide

## 🎯 Objectif

Intégrer Notion avec ClaudeCodeChampion pour:
- Sync bidirectionnel Mem0 ↔ Notion
- Dashboard visuel dans Notion
- Export automatique des mémoires
- Backup Notion → Mem0
- Documentation auto-publiée

---

## 📋 Prérequis

### 1. Compte Notion
- Compte Notion (gratuit ou payant)
- Accès à l'API Notion

### 2. MCP Tools Disponibles (16 outils)

✅ **User Management:**
- `mcp__notion__API-get-user` - Récupérer un utilisateur
- `mcp__notion__API-get-users` - Lister tous les utilisateurs
- `mcp__notion__API-get-self` - Récupérer le bot user

✅ **Database Operations:**
- `mcp__notion__API-post-database-query` - Query une database
- `mcp__notion__API-create-a-database` - Créer une database
- `mcp__notion__API-update-a-database` - Modifier une database
- `mcp__notion__API-retrieve-a-database` - Récupérer une database

✅ **Page Operations:**
- `mcp__notion__API-retrieve-a-page` - Récupérer une page
- `mcp__notion__API-patch-page` - Modifier propriétés page
- `mcp__notion__API-post-page` - Créer une page

✅ **Block Operations:**
- `mcp__notion__API-get-block-children` - Récupérer enfants de bloc
- `mcp__notion__API-patch-block-children` - Ajouter des blocs
- `mcp__notion__API-retrieve-a-block` - Récupérer un bloc
- `mcp__notion__API-update-a-block` - Modifier un bloc
- `mcp__notion__API-delete-a-block` - Supprimer un bloc

✅ **Other:**
- `mcp__notion__API-post-search` - Recherche par titre
- `mcp__notion__API-retrieve-a-page-property` - Récupérer propriété
- `mcp__notion__API-retrieve-a-comment` - Récupérer commentaires
- `mcp__notion__API-create-a-comment` - Créer un commentaire

---

## 🔧 Configuration Requise

### Étape 1: Obtenir un Token Notion API

1. **Aller sur Notion Integrations:**
   - URL: https://www.notion.so/my-integrations
   - Se connecter avec ton compte Notion

2. **Créer une nouvelle integration:**
   - Cliquer sur "+ New integration"
   - Nom: "ClaudeCodeChampion"
   - Associated workspace: [Ton workspace]
   - Type: Internal integration

3. **Configurer les capabilities:**
   - ✅ Read content
   - ✅ Update content
   - ✅ Insert content
   - ✅ Read comments
   - ✅ Insert comments

4. **Copier le token:**
   - Après création, copier le "Internal Integration Token"
   - Format: `secret_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx`

### Étape 2: Configurer le MCP Server Notion

Le MCP server Notion est probablement configuré dans un fichier de configuration Claude Code.

**Locations possibles:**
- `~/.config/claude-code/mcp.json`
- `~/Library/Application Support/Claude Code/mcp.json`
- `.claude/mcp.json` (dans le projet)

**Configuration typique:**
```json
{
  "mcpServers": {
    "notion": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-notion"],
      "env": {
        "NOTION_API_KEY": "secret_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
      }
    }
  }
}
```

### Étape 3: Créer une Database Notion pour Mem0

1. **Créer une nouvelle database dans Notion:**
   - Nom: "Mem0 Memories"
   - Type: Database (table view)

2. **Propriétés de la database:**
   ```
   - Title (text) - Nom de la mémoire
   - Content (text) - Contenu de la mémoire
   - Type (select) - Type (context, decision, code, etc.)
   - Tags (multi-select) - Tags
   - Project (select) - Projet associé
   - Created (date) - Date de création
   - Updated (date) - Dernière modification
   - Memory ID (text) - ID unique Mem0
   - Hash (text) - Hash SHA256 pour déduplication
   - Score (number) - Score de pertinence (si recherche)
   ```

3. **Partager la database avec l'integration:**
   - Dans Notion, ouvrir la database
   - Cliquer sur "..." (menu)
   - "Add connections" → Chercher "ClaudeCodeChampion"
   - Cliquer pour connecter

4. **Copier l'ID de la database:**
   - URL format: `https://www.notion.so/workspace/DATABASE_ID?v=...`
   - Copier le `DATABASE_ID` (32 caractères hexadécimaux)

---

## 📊 Architecture Proposée

### Option A: Database Notion comme Dashboard

```
Mem0 (Local/VPS)
    ↓
    ├─ Export → Notion Database (Dashboard)
    ├─ Sync bidirectionnel
    └─ Backup ← Notion
```

**Avantages:**
- Dashboard visuel dans Notion
- Filtres et vues personnalisées
- Partage facile avec d'autres
- Interface familière

**Use cases:**
- Visualiser toutes les mémoires
- Filtrer par projet, type, tags
- Ajouter des commentaires/notes
- Exporter en CSV/PDF depuis Notion

---

### Option B: Pages Notion pour Documentation

```
Mem0 (Project memories)
    ↓
    └─ Export → Notion Pages (Documentation auto)
```

**Avantages:**
- Documentation auto-générée
- Formatage riche (headers, listes, code blocks)
- Hiérarchie de pages
- Search intégré Notion

**Use cases:**
- Générer README depuis mémoires tagged "documentation"
- Créer des guides depuis mémoires tagged "tutorial"
- Dashboard de projet avec stats

---

### Option C: Notion comme Source de Vérité

```
Notion Database (Manual entry)
    ↓
    └─ Import → Mem0 (Auto-sync)
```

**Avantages:**
- Édition facile dans Notion UI
- Collaboration équipe
- Version history Notion
- Templates Notion

**Use cases:**
- Équipe gère les connaissances dans Notion
- Mem0 sync automatiquement
- Claude Code utilise les mémoires à jour

---

## 🚀 Plan d'Implémentation

### Phase 1: Export One-Way (Mem0 → Notion)
**Durée:** 30-45 minutes

**Fonctionnalités:**
1. Créer database Notion si n'existe pas
2. Export toutes les mémoires locales → Notion
3. Déduplication par hash
4. Mapping des propriétés

**Commande:**
```bash
python3 mem0_bridge.py notion-export --database-id [ID]
```

---

### Phase 2: Sync Bidirectionnel
**Durée:** 45-60 minutes

**Fonctionnalités:**
1. Détection des changements (Mem0 vs Notion)
2. Résolution de conflits (timestamp-based)
3. Sync automatique périodique
4. Preview avant sync (comme Phase 1.5)

**Commande:**
```bash
python3 mem0_bridge.py notion-sync --strategy merge
```

---

### Phase 3: Dashboard Avancé
**Durée:** 30-45 minutes

**Fonctionnalités:**
1. Création de vues Notion prédéfinies
2. Graphiques et stats (via Notion formulas)
3. Liens entre pages
4. Templates de pages

**Résultat:**
- Vue "All Memories"
- Vue "By Project"
- Vue "By Type"
- Vue "Recent" (7 derniers jours)
- Vue "Frequent" (plus utilisées)

---

## 📝 Structure de Données

### Notion Database Schema

```json
{
  "Title": {
    "type": "title",
    "title": [{"text": {"content": "Memory content preview"}}]
  },
  "Content": {
    "type": "rich_text",
    "rich_text": [{"text": {"content": "Full memory content"}}]
  },
  "Type": {
    "type": "select",
    "select": {
      "name": "context|decision|code|insight|reference"
    }
  },
  "Tags": {
    "type": "multi_select",
    "multi_select": [
      {"name": "tag1"},
      {"name": "tag2"}
    ]
  },
  "Project": {
    "type": "select",
    "select": {"name": "ClaudeCodeChampion"}
  },
  "Created": {
    "type": "date",
    "date": {"start": "2025-11-13T00:00:00.000Z"}
  },
  "Updated": {
    "type": "date",
    "date": {"start": "2025-11-13T12:00:00.000Z"}
  },
  "Memory_ID": {
    "type": "rich_text",
    "rich_text": [{"text": {"content": "abc123-def456-..."}}]
  },
  "Hash": {
    "type": "rich_text",
    "rich_text": [{"text": {"content": "sha256:abc123..."}}]
  },
  "Score": {
    "type": "number",
    "number": 0.95
  }
}
```

---

## 🔍 Exemples d'Utilisation

### Export Initial
```bash
# Export toutes les mémoires vers Notion
python3 mem0_bridge.py notion-export \
  --database-id abc123def456 \
  --project ClaudeCodeChampion

Output:
🔄 Exporting to Notion...
📊 Local memories: 210
✅ Created 210 pages in Notion database
⏱️  Duration: 45s
```

### Sync Bidirectionnel
```bash
# Sync avec Notion (Phase 1.5 style preview)
python3 mem0_bridge.py notion-sync \
  --database-id abc123def456 \
  --strategy merge

Output:
🔍 Running dry-run preview...

📋 SYNC PREVIEW
======================================================================
📊 Current State:
   Mem0 memories:     210
   Notion pages:      205

🔄 Changes to Apply:
   → Will push to Notion:     5 memories
   → Will pull from Notion:   0 pages
   → Already in sync:         205 items
======================================================================

❓ Proceed with sync? [Y/n/d]:
```

### Recherche et Export
```bash
# Exporter uniquement certaines mémoires
python3 mem0_bridge.py notion-export \
  --database-id abc123def456 \
  --query "Phase 1.5" \
  --tags implementation

Output:
🔍 Searching memories...
📊 Found 12 matching memories
✅ Exported 12 pages to Notion
```

---

## 🛡️ Sécurité et Limitations

### Sécurité
- ✅ Token stocké de manière sécurisée (pas dans le code)
- ✅ API Notion utilise HTTPS
- ✅ Rate limiting respecté
- ⚠️  Notion peut voir toutes les données exportées

### Limitations Notion API
- **Rate limits:** 3 requests/second
- **Page size:** 2000 blocks max par page
- **Database query:** 100 résultats max par query
- **Content length:** Pas de limite officielle mais ~100KB pratique

### Solutions aux Limitations
1. **Rate limiting:** Batch requests avec delays
2. **Page size:** Split en multiple pages si nécessaire
3. **Query limit:** Pagination automatique
4. **Content length:** Truncate ou link to full content

---

## 📚 Dépendances

### Notion MCP Server
- Déjà disponible (MCP tools détectés)
- Pas de dépendances Python additionnelles requises
- Communication via MCP protocol

### Configuration Requise
```json
{
  "notion": {
    "enabled": true,
    "token": "secret_...",  // Set via env var
    "database_id": "abc123def456",  // Your database ID
    "sync_enabled": true,
    "sync_interval_minutes": 240,  // Same as VPS (4h)
    "default_view": "all_memories"
  }
}
```

---

## ✅ Checklist de Setup

### Avant de Commencer
- [ ] Compte Notion créé
- [ ] Workspace Notion disponible
- [ ] Token API Notion obtenu
- [ ] Database Notion créée
- [ ] Database partagée avec integration
- [ ] Database ID copié

### Configuration
- [ ] MCP server Notion configuré avec token
- [ ] Token testé avec `mcp__notion__API-get-self`
- [ ] Database accessible via `mcp__notion__API-retrieve-a-database`
- [ ] Config Notion ajoutée à `.mem0/config.json`

### Test
- [ ] Export manuel réussi
- [ ] Vérification dans Notion UI
- [ ] Sync bidirectionnel testé
- [ ] Déduplication fonctionne

---

## 🆘 Troubleshooting

### "API token is invalid"
**Cause:** Token non configuré ou incorrect

**Solution:**
1. Vérifier le token dans la config MCP
2. Régénérer le token dans Notion integrations
3. Redémarrer Claude Code après update config

### "Database not found"
**Cause:** Database ID incorrect ou integration pas connectée

**Solution:**
1. Vérifier le database ID (32 caractères hex)
2. Partager la database avec l'integration
3. Vérifier les permissions de l'integration

### "Rate limit exceeded"
**Cause:** Trop de requests trop vite

**Solution:**
1. Réduire la fréquence de sync
2. Batch les exports par petits groupes
3. Ajouter des delays entre requests

---

## 📞 Next Steps

Une fois le token configuré:

1. **Tester la connexion:**
   ```bash
   # Vérifier que le MCP server fonctionne
   # Via Claude Code, essayer:
   mcp__notion__API-get-self
   ```

2. **Créer la database:**
   - Manuellement dans Notion UI, OU
   - Via MCP: `mcp__notion__API-create-a-database`

3. **Implémenter l'export:**
   - Créer `notion_integration.py`
   - Ajouter commande `notion-export` à mem0_bridge.py
   - Tester avec quelques mémoires

4. **Itérer:**
   - Export one-way d'abord
   - Puis sync bidirectionnel
   - Enfin dashboard avancé

---

**Status:** 📋 Waiting for Notion API Token

**Prochaine étape:** Configurer le token Notion dans le MCP server

**Documentation:** https://developers.notion.com/docs/getting-started
