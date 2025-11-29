# Guide de Test - Intégration MCP Mem0

## ✅ Pré-requis Validés

- [x] Script MCP créé (`mem0_mcp_server.py`)
- [x] Configuration JSON valide
- [x] Python 3.10.19 installé via uv
- [x] Dépendances installées (mcp, requests, pydantic, etc.)
- [x] Syntaxe Python validée
- [x] Script wrapper exécutable

## 🧪 Instructions de Test

### Étape 1: Redémarrer Claude Code

**IMPORTANT:** Le serveur MCP ne sera chargé qu'après un redémarrage complet.

1. **Quitter Claude Code complètement:**
   - macOS: `Cmd + Q` (ou Menu > Quit)
   - Assure-toi que l'app est bien fermée (pas juste la fenêtre)

2. **Relancer Claude Code**
   - Ouvre une nouvelle session
   - Attends 5-10 secondes que les MCP servers démarrent

### Étape 2: Vérifier le Statut MCP

Après redémarrage, vérifie que le serveur mem0 est actif:

1. **Via les paramètres Claude:**
   - Ouvre les settings de Claude Code
   - Cherche la section "MCP" ou "Extensions"
   - Tu devrais voir "mem0" dans la liste des serveurs

2. **Via les tools disponibles:**
   - Les tools MCP commencent par `mcp__mem0__`
   - Tu devrais voir 10 nouveaux tools disponibles

### Étape 3: Tests Fonctionnels

Une fois redémarré, teste ces scénarios:

#### Test 1: Health Check
```
Demande: "Check the health of the Mem0 API"

Résultat attendu:
- Claude utilise automatiquement le tool mem0_health_check
- Retourne: "✅ Mem0 API is healthy"
- Affiche: LLM provider et vector store
```

#### Test 2: Recherche de Mémoires
```
Demande: "What decisions have we made about VPS deployment?"

Résultat attendu:
- Claude utilise mem0_search_memories
- Trouve les décisions sur le VPS (31.220.104.244)
- Affiche les résultats avec relevance scores
```

#### Test 3: Ajouter une Mémoire
```
Demande: "Remember that we completed MCP integration testing today"

Résultat attendu:
- Claude utilise mem0_add_memory
- Confirme l'ajout
- La mémoire est stockée dans Mem0
```

#### Test 4: Lister les Mémoires
```
Demande: "Show me all memories for this project"

Résultat attendu:
- Claude utilise mem0_list_memories
- Affiche les ~35 mémoires actuelles
- Groupées par type (decision, pattern, context, etc.)
```

#### Test 5: Vérification de Cohérence
```
Demande: "Before we switch from OpenAI to Claude, check for conflicts"

Résultat attendu:
- Claude utilise mem0_check_consistency
- Détecte le conflit (on a décidé d'utiliser OpenAI à cause du bug Anthropic)
- Affiche la décision conflictuelle
```

#### Test 6: Backup
```
Demande: "Create a backup of all memories with reason: MCP integration test"

Résultat attendu:
- Claude utilise mem0_create_backup
- Confirme la création du backup
- Affiche le chemin du fichier et le nombre de mémoires
```

### Étape 4: Validation des Commandes Shell

Vérifie que les commandes shell fonctionnent toujours:

```bash
# Health check
ccch

# Search
cccq "VPS deployment"

# List
cccl -l 5

# Add
ccca "Test memory from shell"

# List backups
cccb-list
```

## 🐛 Dépannage

### Le serveur MCP ne démarre pas

**Symptôme:** Pas de tools mem0 disponibles après redémarrage

**Solutions:**

1. Vérifier les logs Claude:
   ```bash
   tail -f ~/Library/Logs/Claude/*.log
   ```

2. Tester le script manuellement:
   ```bash
   /Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion/run_mem0_mcp.sh
   ```
   (Tu verras des erreurs si le serveur ne peut pas démarrer)

3. Vérifier la config:
   ```bash
   cat ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

4. Vérifier que le VPS est accessible:
   ```bash
   curl http://31.220.104.244:8081/health
   ```

### Erreur "Python version not found"

**Solution:** uv devrait avoir téléchargé Python 3.10 automatiquement, mais si ça échoue:
```bash
uv python install 3.10
```

### Erreur "MCP module not found"

**Solution:** Les dépendances devraient être installées automatiquement par uv, mais tu peux forcer:
```bash
cd /Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion
uv run --python 3.10 --with mcp --with requests python3 -c "import mcp; print('OK')"
```

### Tools MCP ne s'affichent pas

**Solutions:**
1. Redémarre Claude Code COMPLÈTEMENT (Cmd+Q, pas juste fermer la fenêre)
2. Attends 10-15 secondes après le lancement
3. Vérifie que le serveur Notion fonctionne (si oui, le système MCP est OK)
4. Vérifie les permissions du script:
   ```bash
   chmod +x /Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion/run_mem0_mcp.sh
   ```

## 📊 Résultats Attendus

Après tests réussis, tu devrais avoir:

- ✅ 10 tools MCP mem0 disponibles
- ✅ Health check retourne "healthy"
- ✅ Recherche trouve les mémoires existantes
- ✅ Ajout de mémoires fonctionne
- ✅ Liste affiche ~35 mémoires
- ✅ Consistency check détecte les conflits
- ✅ Backup crée un fichier JSON
- ✅ Commandes shell toujours fonctionnelles

## 🎯 Critères de Succès

L'intégration MCP est réussie si:

1. **Autonomie:** Claude utilise les tools MCP automatiquement sans que tu le demandes explicitement
2. **Transparence:** Les opérations de mémoire sont fluides et n'interrompent pas la conversation
3. **Fiabilité:** Aucune erreur lors des opérations basiques
4. **Performance:** Temps de réponse < 2 secondes pour les recherches

## 📝 Prochaines Étapes Après Tests

Si tous les tests passent:

1. Documenter les résultats dans ce fichier
2. Créer un backup final: `cccbackup "MCP integration tested and validated"`
3. Marquer Phase 2.3 comme complétée
4. Décider de la suite:
   - Phase 3: Analytics et visualisation?
   - Phase 4: Multi-projet support?
   - Production hardening?

## 🔄 Rollback en Cas de Problème

Si l'intégration MCP cause des problèmes:

1. Éditer la config:
   ```bash
   nano ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

2. Supprimer la section "mem0":
   ```json
   {
     "mcpServers": {
       "notion": { ... }
       // Supprimer toute la section "mem0"
     }
   }
   ```

3. Redémarrer Claude Code

4. Utiliser uniquement les commandes shell (toujours disponibles)

---

**Date du test:** 2025-11-11
**Version:** Phase 2.3 - MCP Integration
**Testeur:** À remplir après tests
**Statut:** En attente de redémarrage Claude Code
