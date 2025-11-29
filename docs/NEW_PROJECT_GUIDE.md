# Guide : Démarrer un Nouveau Projet

**Procédure complète pour créer un nouveau projet dans l'écosystème ClaudeCodeChampion**

---

## 🎯 Objectif

Créer un nouveau projet avec :
- ✅ Isolation complète des mémoires
- ✅ Structure cohérente
- ✅ Documentation appropriée
- ✅ Validation automatique

---

## 📋 Avant de Commencer

### Questions à se poser

1. **Quel est le nom du projet ?**
   - Doit être unique, lowercase, sans espaces
   - Exemples: `my_app`, `data_pipeline`, `api_server`

2. **Quelle est la description ?**
   - Une phrase claire sur le rôle du projet
   - Exemples: "REST API server for X", "Data processing pipeline"

3. **Est-ce un projet autonome ou lié à ClaudeCodeChampion ?**
   - **Autonome:** Comme `organisator` (outil séparé)
   - **Lié:** Comme `memory_guard` (composant du système)

4. **Combien de mémoires prévues ?**
   - Si < 5 : peut-être intégrer dans ClaudeCodeChampion
   - Si > 5 : projet séparé justifié

---

## 🔧 Procédure Étape par Étape

### Étape 1 : Planification

**À faire :**
- [ ] Définir le nom du projet
- [ ] Rédiger la description (1 phrase)
- [ ] Identifier le type (autonome/lié)
- [ ] Estimer le nombre de mémoires

**Exemple :**
```
Nom: api_dashboard
Description: REST API dashboard with metrics and monitoring
Type: Autonome
Mémoires estimées: ~20
```

---

### Étape 2 : Enregistrement du Projet

**Script automatique :**

```bash
python3 mem0_bridge.py projects add \
  --name "api_dashboard" \
  --description "REST API dashboard with metrics and monitoring"
```

**OU Manuelle** (éditer `.mem0/projects.json`) :

```json
{
  "api_dashboard": {
    "name": "api_dashboard",
    "description": "REST API dashboard with metrics and monitoring",
    "created_at": "2025-11-13T15:30:00.000000",
    "memory_count": 0
  }
}
```

**Vérification :**
```bash
python3 mem0_bridge.py projects list
```

---

### Étape 3 : Création de la Structure

**Créer les dossiers :**

```bash
# Dossier principal du projet
mkdir -p .mem0/projects/api_dashboard

# Structure complète
mkdir -p .mem0/projects/api_dashboard/backups

# Fichiers de base
touch .mem0/projects/api_dashboard/tags.json
touch .mem0/projects/api_dashboard/config.json
touch .mem0/projects/api_dashboard/sync_metadata.json
```

**Initialiser `tags.json` :**
```bash
echo '{}' > .mem0/projects/api_dashboard/tags.json
```

**Initialiser `config.json` (optionnel) :**
```json
{
  "auto_export_to_claude_md": false,
  "memory_types": ["decision", "pattern", "context", "issue", "general"],
  "isolation": "strict"
}
```

---

### Étape 4 : Première Mémoire

**Créer la mémoire initiale du projet :**

```bash
python3 mem0_bridge.py add \
  --content "Project api_dashboard initialized. REST API dashboard with metrics and monitoring. Starting Phase 1: Core API implementation." \
  --type decision \
  --tags "api_dashboard,init,phase-1,milestone" \
  --project api_dashboard
```

---

### Étape 5 : Mémoire Résumé dans ClaudeCodeChampion

**Pointer vers le nouveau projet :**

```bash
python3 mem0_bridge.py add \
  --content "New project created: api_dashboard. REST API dashboard with metrics and monitoring. Isolated in .mem0/projects/api_dashboard/. Phase 1 starting." \
  --type context \
  --tags "api_dashboard,new-project,architecture,cross-project" \
  --project ClaudeCodeChampion
```

**Pourquoi ?**
- Garde une trace dans le projet principal
- Documente l'architecture multi-project
- Permet de retrouver tous les projets depuis ClaudeCodeChampion

---

### Étape 6 : Validation

**Exécuter la validation :**

```bash
python3 validate_project.py --fix
```

**Vérifier :**
```bash
# Le projet actif devrait être ClaudeCodeChampion
cat .mem0/active_project

# Lister tous les projets
python3 mem0_bridge.py projects list

# Vérifier les mémoires du nouveau projet
python3 mem0_bridge.py list --project api_dashboard --limit 5
```

---

### Étape 7 : Documentation

**Mettre à jour `docs/PROJECT_OVERVIEW.md` :**

Ajouter dans la section "Projets" :

```markdown
### 5. api_dashboard

**Type:** Projet autonome
**Mémoires:** 1 (initial)
**Tags principaux:** `api_dashboard`, `phase-1`, `api`, `monitoring`

**Rôle:**
- REST API dashboard
- Metrics and monitoring
- [Description détaillée]

**Tags structure:**
```
.mem0/projects/api_dashboard/
├── tags.json
├── backups/
└── config.json
```
```

**Créer un README pour le projet (optionnel) :**

```bash
# Si c'est un module Python
touch api_dashboard/README.md

# Si c'est juste un concept
# Documenter dans PROJECT_OVERVIEW.md
```

---

## ✅ Checklist Finale

Avant de commencer à travailler :

- [ ] Projet enregistré dans `.mem0/projects.json`
- [ ] Dossier `.mem0/projects/{project}/` créé
- [ ] Fichiers de base créés (tags.json, config.json, etc.)
- [ ] Première mémoire créée dans le projet
- [ ] Mémoire résumé créée dans ClaudeCodeChampion
- [ ] Validation exécutée avec succès
- [ ] `PROJECT_OVERVIEW.md` mis à jour
- [ ] Projet actif vérifié (`cat .mem0/active_project`)

---

## 🎨 Templates

### Template pour Projet Autonome

**Exemple: Outil CLI**

```bash
# 1. Enregistrer
python3 mem0_bridge.py projects add \
  --name "my_tool" \
  --description "CLI tool for doing X"

# 2. Structure
mkdir -p .mem0/projects/my_tool/backups
echo '{}' > .mem0/projects/my_tool/tags.json

# 3. Première mémoire
python3 mem0_bridge.py add \
  --content "Project my_tool initialized. CLI tool for doing X. Phase 1: Core functionality." \
  --type decision \
  --tags "my_tool,init,cli,phase-1" \
  --project my_tool

# 4. Résumé dans CCC
python3 mem0_bridge.py add \
  --content "New CLI tool project: my_tool. Isolated memory space." \
  --type context \
  --tags "my_tool,new-project,cross-project" \
  --project ClaudeCodeChampion
```

### Template pour Composant du Système

**Exemple: Module de logging**

```bash
# 1. Enregistrer
python3 mem0_bridge.py projects add \
  --name "logging_system" \
  --description "Advanced logging and monitoring system for ClaudeCodeChampion"

# 2. Structure
mkdir -p .mem0/projects/logging_system/backups
echo '{}' > .mem0/projects/logging_system/tags.json

# 3. Première mémoire
python3 mem0_bridge.py add \
  --content "Logging system module initialized. Advanced logging and monitoring for ClaudeCodeChampion. Integrates with existing architecture." \
  --type decision \
  --tags "logging_system,init,component,system,phase-1" \
  --project logging_system

# 4. Résumé dans CCC
python3 mem0_bridge.py add \
  --content "New component: logging_system. Advanced logging and monitoring. Extends ClaudeCodeChampion capabilities." \
  --type decision \
  --tags "logging_system,component,architecture,system" \
  --project ClaudeCodeChampion
```

---

## 🛡️ Bonnes Pratiques

### Nommage

**DO :**
- ✅ `my_project` (lowercase, underscores)
- ✅ `api_server` (descriptif)
- ✅ `data_pipeline` (clair)

**DON'T :**
- ❌ `MyProject` (camelCase)
- ❌ `project-1` (pas descriptif)
- ❌ `temp` (trop vague)

### Tags

**Structure recommandée :**
```
{project_name}     # Nom du projet
phase-1, phase-2   # Phase de développement
{feature}          # Feature spécifique
{type}             # Type de mémoire
milestone          # Jalons importants
```

**Exemples :**
- `api_dashboard,init,phase-1,milestone`
- `api_dashboard,authentication,security,phase-2`
- `api_dashboard,complete,milestone,v1.0`

### Organisation des Mémoires

**Par projet :**

| Projet | Contenu |
|--------|---------|
| `api_dashboard` | Tout ce qui concerne api_dashboard |
| `ClaudeCodeChampion` | Résumés + décisions cross-project |

**Ne PAS mélanger :**
- ❌ Mémoires d'api_dashboard dans ClaudeCodeChampion (sauf résumés)
- ❌ Mémoires globales dans api_dashboard

---

## 🔍 Dépannage

### Projet non trouvé

**Symptôme :**
```
Error: Project 'my_project' not found
```

**Solution :**
```bash
# Vérifier les projets enregistrés
python3 mem0_bridge.py projects list

# Vérifier projects.json
cat .mem0/projects.json | python3 -m json.tool

# Re-enregistrer si nécessaire
python3 mem0_bridge.py projects add --name "my_project" --description "..."
```

### Projet actif incorrect

**Symptôme :**
```
Active project: wrong_project
Expected: ClaudeCodeChampion
```

**Solution :**
```bash
# Auto-fix
python3 validate_project.py --fix

# Vérifier
cat .mem0/active_project
```

### Mémoires dans le mauvais projet

**Symptôme :**
Mémoires créées dans un projet alors qu'elles devraient être ailleurs

**Solution :**
1. Vérifier le projet actif avant de créer : `cat .mem0/active_project`
2. Utiliser l'option `--project` explicitement
3. Pas de migration automatique - créer une nouvelle mémoire au bon endroit

---

## 📊 Exemples Réels

### Exemple 1 : organisator

```bash
# Déjà créé, mais voici comment ça a été fait:

# 1. Enregistrement
projects.json: "organisator" ajouté

# 2. Structure
.mem0/projects/organisator/
├── tags.json (238 lignes)
└── backups/ (1 backup)

# 3. Mémoires
~30 mémoires avec tags: organisator, cli, analysis, etc.

# 4. Résumé dans CCC
Mémoire dans ClaudeCodeChampion pointant vers organisator
```

### Exemple 2 : memory_guard

```bash
# Projet créé pour isoler le système de vérification

# 1. Enregistrement
projects.json: "memory_guard" ajouté

# 2. Structure
.mem0/projects/memory_guard/
├── tags.json (vide)
├── backups/ (1 backup - 42K)
└── config.json

# 3. Mémoires
5 mémoires avec tags: memory-guard, phase-1 à phase-4

# 4. Résumé dans CCC
Architectural decision documentée dans ClaudeCodeChampion
```

---

## 🎯 Prêt à Commencer ?

**Checklist finale avant de créer votre projet :**

- [ ] J'ai choisi un nom clair et unique
- [ ] J'ai rédigé une description concise
- [ ] J'ai vérifié que le projet n'existe pas déjà
- [ ] J'ai lu ce guide en entier
- [ ] Je suis prêt à suivre les étapes 1-7
- [ ] J'ai validé que le projet actif est correct

**Commande de démarrage rapide :**

```bash
# Remplacer YOUR_PROJECT et "Your description"
PROJECT_NAME="your_project"
PROJECT_DESC="Your project description"

# Créer en une commande
python3 mem0_bridge.py projects add --name "$PROJECT_NAME" --description "$PROJECT_DESC" && \
mkdir -p .mem0/projects/$PROJECT_NAME/backups && \
echo '{}' > .mem0/projects/$PROJECT_NAME/tags.json && \
python3 mem0_bridge.py add \
  --content "Project $PROJECT_NAME initialized. $PROJECT_DESC" \
  --type decision \
  --tags "$PROJECT_NAME,init,phase-1,milestone" \
  --project $PROJECT_NAME && \
python3 validate_project.py --fix
```

---

**Dernière mise à jour:** 2025-11-13
**Auteur:** ClaudeCodeChampion Team
