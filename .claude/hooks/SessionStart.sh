#!/bin/bash
#
# SessionStart Hook - Exécuté au démarrage de chaque session Claude Code
# Vérifie la synchronisation, le projet actif et affiche les TODOs actifs
#

# ============================================================================
# WORKING DIRECTORY VALIDATION (P0-1 Fix)
# ============================================================================
# Ensure we're in ClaudeCodeChampion directory
if [ -z "$PROJECT_ROOT" ]; then
    echo -e "\033[0;31m❌ ERROR: \$PROJECT_ROOT is not set\033[0m"
    echo -e "\033[0;33m   This script must be run from ClaudeCodeChampion directory\033[0m"
    exit 1
fi

if ! cd "$PROJECT_ROOT" 2>/dev/null; then
    echo -e "\033[0;31m❌ ERROR: Cannot cd to \$PROJECT_ROOT: $PROJECT_ROOT\033[0m"
    echo -e "\033[0;33m   Directory may not exist or is not accessible\033[0m"
    exit 1
fi

# Verify we're in the right directory (check for marker files)
if [ ! -f "mem0_bridge.py" ] || [ ! -d ".mem0" ]; then
    echo -e "\033[0;31m❌ ERROR: Not in ClaudeCodeChampion directory\033[0m"
    echo -e "\033[0;33m   Current directory: $(pwd)\033[0m"
    echo -e "\033[0;33m   Expected marker files: mem0_bridge.py, .mem0/\033[0m"
    exit 1
fi
# ============================================================================

echo -e "\033[0;34m🔍 Vérification de synchronisation...\033[0m"
echo

# Vérifier que le symlink est OK
if [ -L "$HOME/.mem0" ] && [ -d "$HOME/.mem0" ]; then
    echo -e "\033[0;32m✅ Configuration symlink OK\033[0m"
else
    echo -e "\033[0;31m❌ Symlink ~/.mem0 manquant ou invalide\033[0m"
    echo -e "\033[0;33m   Exécutez: ln -s $PROJECT_ROOT/.mem0 ~/.mem0\033[0m"
fi

# Vérifier que la machine est enregistrée
if [ -f "$PROJECT_ROOT/.mem0/machine_id" ]; then
    echo -e "\033[0;32m✅ Machine enregistrée\033[0m"
else
    echo -e "\033[0;33m⚠️  Machine non enregistrée\033[0m"
    echo -e "\033[0;33m   Exécutez: python3 mem0_bridge.py init\033[0m"
fi

# NOUVEAU: Valider le projet actif
echo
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
else
    echo -e "\033[0;33m⚠️  Script de validation non trouvé\033[0m"
fi

# Afficher les TODOs actifs
echo
echo -e "\033[0;34m📋 Todos actifs:\033[0m"
if [ -f "$PROJECT_ROOT/TODO.md" ]; then
    grep "^- \[ \]" "$PROJECT_ROOT/TODO.md" | head -5 || echo -e "\033[0;32m   ✅ Aucun todo en attente\033[0m"
else
    echo -e "\033[1;33m  ⚠️  Fichier TODO.md non trouvé\033[0m"
fi

echo
echo -e "\033[0;32m✅ Tout est synchronisé !\033[0m"
