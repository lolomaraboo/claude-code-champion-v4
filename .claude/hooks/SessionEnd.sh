#!/bin/bash
# SessionEnd Hook - Proposition de fermeture propre
# ClaudeCodeChampion V2 - Hybride Solution
# Auto-exécuté à la fin de session Claude Code

# ============================================================================
# WORKING DIRECTORY VALIDATION (P0-1 Fix)
# ============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

# Change to ClaudeCodeChampion root directory
if ! cd "$SCRIPT_DIR" 2>/dev/null; then
    echo "❌ ERROR: Cannot cd to ClaudeCodeChampion directory: $SCRIPT_DIR"
    exit 1
fi

# Verify we're in the right directory (check for marker files)
if [ ! -f "mem0_bridge.py" ] || [ ! -d ".mem0" ]; then
    echo "❌ ERROR: Not in ClaudeCodeChampion directory"
    echo "   Current directory: $(pwd)"
    echo "   Expected marker files: mem0_bridge.py, .mem0/"
    exit 1
fi
# ============================================================================

# Couleurs
BLUE='\033[0;34m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}🏁 Fin de Session Claude Code${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Vérifier s'il y a des changements Git non commités
if git diff --quiet && git diff --cached --quiet 2>/dev/null; then
    echo -e "${GREEN}✅ Aucun changement non commité${NC}"
    echo ""
    echo -e "${YELLOW}💡 Session propre - aucune action nécessaire${NC}"
    exit 0
fi

# Il y a des changements
echo -e "${YELLOW}⚠️  Changements détectés non commités:${NC}"
echo ""
git status --short 2>/dev/null | head -10
echo ""

# Vérifier projet actif
if [ -f ".mem0/active_project" ]; then
    ACTIVE_PROJECT=$(cat .mem0/active_project)
    echo -e "${BLUE}📦 Projet actif: ${GREEN}${ACTIVE_PROJECT}${NC}"
    echo ""
fi

# Proposition d'utiliser session-manager
echo -e "${BLUE}💡 Voulez-vous fermer proprement avec ${GREEN}@session-manager${BLUE} ?${NC}"
echo ""
echo -e "   ${GREEN}@session-manager --summary${NC}   Résumé structuré uniquement"
echo -e "   ${GREEN}@session-manager --close${NC}     Commit + push (sans résumé détaillé)"
echo -e "   ${GREEN}@session-manager --full${NC}      Résumé + commit + mem0 backup (recommandé)"
echo ""
echo -e "${YELLOW}Ou utilisez les commandes git manuellement:${NC}"
echo -e "   ${GREEN}git add .${NC}"
echo -e "   ${GREEN}git commit -m \"votre message\"${NC}"
echo -e "   ${GREEN}git push${NC}"
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Notification vocale (si notification_system disponible)
if command -v say &> /dev/null; then
    say -v Thomas "Fin de session. Changements non commités détectés. Utilisez session manager ou git manuel." &
fi

exit 0
