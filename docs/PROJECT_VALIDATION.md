# Project Validation System

**Protection automatique contre les erreurs de projet actif**

## 🎯 Problème Résolu

Lorsqu'on travaille dans ClaudeCodeChampion, il arrive que le projet actif (`.mem0/active_project`) soit incorrectement défini, causant :
- ✘ Création de mémoires dans le mauvais projet
- ✘ Confusion sur le projet en cours
- ✘ Perte de mémoires importantes

## ✅ Solution : Validation Automatique

Un système de validation automatique vérifie et corrige le projet actif à chaque démarrage de session.

### Composants

#### 1. `validate_project.py` (Script de Validation)

Script autonome qui:
- ✅ Vérifie que `.mem0/active_project` est correct
- ✅ Compare le projet actif avec le projet attendu (basé sur le nom du dossier)
- ✅ Vérifie que le projet actif est enregistré dans `projects.json`
- ✅ Corrige automatiquement les erreurs avec `--fix`

**Usage:**
```bash
# Vérification simple
python3 validate_project.py

# Vérification + correction automatique
python3 validate_project.py --fix

# Mode silencieux (pour hooks)
python3 validate_project.py --fix --quiet

# Output JSON
python3 validate_project.py --json
```

**Exemple de sortie:**
```
======================================================================
🔍 PROJECT VALIDATION REPORT
======================================================================

⚠️  Warnings (1):
   • Active project 'memory_guard' differs from expected 'ClaudeCodeChampion'

🔧 Fixes applied (1):
   • Corrected active project: memory_guard → ClaudeCodeChampion

📊 Current State:
   Active project:   ClaudeCodeChampion
   Expected project: ClaudeCodeChampion
   Registered:       ['ClaudeCodeChampion', 'TestProject', 'organisator', 'memory_guard']
======================================================================
```

#### 2. `.claude/hooks/SessionStart.sh` (Hook de Démarrage)

Hook exécuté automatiquement au démarrage de chaque session Claude Code.

**Vérifications:**
1. Configuration symlink `~/.mem0`
2. Machine enregistrée (`.mem0/machine_id`)
3. **NOUVEAU:** Validation automatique du projet actif
4. Affichage des TODOs actifs

**Code ajouté:**
```bash
# Valider le projet actif
echo -e "\033[0;34m🎯 Validation du projet actif...\033[0m"
if [ -f "$PROJECT_ROOT/validate_project.py" ]; then
    # Exécuter la validation avec auto-fix
    python3 "$PROJECT_ROOT/validate_project.py" --fix --quiet
    if [ $? -eq 0 ]; then
        ACTIVE_PROJECT=$(cat "$PROJECT_ROOT/.mem0/active_project" 2>/dev/null || echo "unknown")
        echo -e "\033[0;32m✅ Projet actif: $ACTIVE_PROJECT\033[0m"
    else
        echo -e "\033[0;31m❌ Problème détecté avec le projet actif\033[0m"
        echo -e "\033[0;33m   Exécutez: python3 validate_project.py pour détails\033[0m"
    fi
fi
```

### Règles de Validation

#### Projet Attendu

Le projet attendu est déterminé par :
- Si le dossier s'appelle `ClaudeCodeChampion` → projet actif doit être `ClaudeCodeChampion`
- Sinon → projet actif = nom du dossier

#### Vérifications

1. **Fichier `.mem0/active_project` existe**
   - Sinon : création automatique avec le projet attendu

2. **Projet actif est enregistré dans `projects.json`**
   - Sinon : erreur signalée

3. **Projet actif correspond au projet attendu**
   - Sinon : correction automatique (si `--fix`)

### Cas d'Usage

#### Cas 1 : Démarrage Normal
```
✅ Projet actif: ClaudeCodeChampion
```
→ Tout est OK, aucune action nécessaire

#### Cas 2 : Projet Incorrect
```
⚠️  Warnings (1):
   • Active project 'memory_guard' differs from expected 'ClaudeCodeChampion'

🔧 Fixes applied (1):
   • Corrected active project: memory_guard → ClaudeCodeChampion
```
→ Corrigé automatiquement

#### Cas 3 : Projet Non Enregistré
```
❌ Issues found (1):
   • Active project 'unknown_project' is not registered
```
→ Nécessite intervention manuelle

### Tests

#### Test 1 : Validation Normale
```bash
python3 validate_project.py
# Expected: ✅ All checks passed!
```

#### Test 2 : Correction Automatique
```bash
# Simuler une erreur
echo "wrong_project" > .mem0/active_project

# Lancer la validation
python3 validate_project.py --fix

# Vérifier
cat .mem0/active_project
# Expected: ClaudeCodeChampion
```

#### Test 3 : Hook de Démarrage
```bash
PROJECT_ROOT=$(pwd) ./.claude/hooks/SessionStart.sh

# Expected:
# 🔍 Vérification de synchronisation...
# ✅ Configuration symlink OK
# ✅ Machine enregistrée
# 🎯 Validation du projet actif...
# ✅ Projet actif: ClaudeCodeChampion
# ✅ Tout est synchronisé !
```

## 🛡️ Prévention Future

### Pour éviter ce problème à l'avenir:

1. **Hook automatique** : S'active à chaque démarrage de session
2. **Validation régulière** : Lancer `python3 validate_project.py` périodiquement
3. **Vérification manuelle** : `cat .mem0/active_project` avant de créer des mémoires
4. **Logs** : Les corrections sont visibles dans le hook de démarrage

### Configuration Recommandée

**Dans `~/.bashrc` ou `~/.zshrc` :**
```bash
# Fonction de validation rapide
alias check-project="python3 $PROJECT_ROOT/validate_project.py"

# Fonction de correction
alias fix-project="python3 $PROJECT_ROOT/validate_project.py --fix"
```

## 📊 Architecture

```
ClaudeCodeChampion/
├── .mem0/
│   ├── active_project          ← Fichier surveillé
│   └── projects.json           ← Liste des projets valides
├── .claude/
│   └── hooks/
│       └── SessionStart.sh     ← Hook avec validation
└── validate_project.py         ← Script de validation
```

## 🔧 Maintenance

### Ajouter un Nouveau Projet

1. Créer le projet dans `projects.json`
2. Modifier `validate_project.py` si règles spéciales nécessaires
3. Tester : `python3 validate_project.py`

### Désactiver la Validation

Supprimer ou commenter la section validation dans `.claude/hooks/SessionStart.sh`

## 📝 Historique

- **2025-11-13** : Création du système de validation
  - Identifié le problème : mémoires créées dans `memory_guard` au lieu de `ClaudeCodeChampion`
  - Implémenté `validate_project.py`
  - Intégré dans `SessionStart.sh`
  - Tests réussis

## ✅ Statut

**PRODUCTION** - Système actif et fonctionnel

---

**Auteur**: ClaudeCodeChampion Team
**Date**: 2025-11-13
**Version**: 1.0.0
