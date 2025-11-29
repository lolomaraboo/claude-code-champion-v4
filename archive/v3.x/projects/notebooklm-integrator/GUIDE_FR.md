# Guide NotebookLM Integrator 🇫🇷

Guide complet pour importer et analyser vos transcriptions NotebookLM dans CCC.

## 📋 Table des matières

1. [Pourquoi utiliser NotebookLM Integrator ?](#pourquoi)
2. [Export depuis NotebookLM](#export)
3. [Import dans CCC](#import)
4. [Analyse et génération d'idées](#analyse)
5. [Exemples d'utilisation](#exemples)
6. [Troubleshooting](#troubleshooting)

---

## 🎯 Pourquoi utiliser NotebookLM Integrator ? {#pourquoi}

NotebookLM Integrator vous permet de :

- ✅ **Importer automatiquement** vos transcriptions NotebookLM
- 🔍 **Analyser le contenu** pour extraire des insights
- 💡 **Générer des idées** automatiquement dans CCC
- 🏷️ **Détecter des outils** mentionnés dans vos notes
- 📊 **Suivre l'historique** de vos imports

**Cas d'usage :**
- Vous écoutez des podcasts techniques et les transcrivez dans NotebookLM
- Vous voulez que CCC analyse ces transcriptions
- Vous voulez générer des idées d'outils à intégrer ou de features à développer
- Vous voulez centraliser toutes vos connaissances dans CCC

---

## 📤 Export depuis NotebookLM {#export}

### Méthode 1 : DevTools (Recommandée)

C'est la méthode la plus simple et la plus fiable.

**Étapes détaillées :**

1. **Ouvrir votre notebook dans NotebookLM**
   - Allez sur https://notebooklm.google.com/
   - Ouvrez le notebook contenant vos transcriptions

2. **Ouvrir les DevTools**
   - Appuyez sur `F12` (ou `Cmd+Option+I` sur Mac)
   - Les DevTools s'ouvrent sur le côté ou en bas de page

3. **Trouver le conteneur des notes**
   - Dans l'onglet "Elements" des DevTools
   - Utilisez `Cmd+F` (ou `Ctrl+F`) pour rechercher : `elements-container`
   - Vous devriez trouver une `<div class="elements-container">` ou similaire

4. **Copier le HTML**
   - Faites un clic droit sur l'élément `<div class="elements-container">`
   - Sélectionnez **"Copy" → "Copy element"**

5. **Sauvegarder dans un fichier**
   - Ouvrez un éditeur de texte
   - Collez le contenu (`Cmd+V` ou `Ctrl+V`)
   - Sauvegardez en tant que fichier `.html`
   - Exemple : `notebooklm_export_2025-11-14.html`

**💡 Astuce :** Si vous ne trouvez pas `elements-container`, cherchez d'autres patterns comme :
- `notes-container`
- `content-container`
- Ou n'importe quelle `<div>` qui contient visiblement toutes vos notes

### Méthode 2 : Google Takeout

Cette méthode exporte TOUTES vos données NotebookLM.

**Étapes :**

1. Allez sur [Google Takeout](https://takeout.google.com/)
2. Désélectionnez tous les produits
3. Sélectionnez uniquement **NotebookLM**
4. Cliquez sur **"Suivant"**
5. Choisissez le format et la fréquence
6. Cliquez sur **"Créer l'export"**
7. Attendez l'email de Google (peut prendre plusieurs heures)
8. Téléchargez l'archive ZIP
9. Décompressez et trouvez les fichiers HTML

**⚠️ Note :** Cette méthode exporte tout dans un seul fichier, ce qui peut être moins organisé.

---

## 📥 Import dans CCC {#import}

Une fois que vous avez votre fichier HTML, l'import est simple :

### Import basique

```bash
./ccc notebooklm import /chemin/vers/notebooklm_export.html
```

Cette commande va :
1. ✅ Parser le HTML
2. ✅ Extraire les notes structurées
3. ✅ Sauvegarder en JSON et Markdown
4. ✅ Analyser automatiquement le contenu
5. ✅ Créer des idées dans CCC

### Import sans analyse automatique

Si vous voulez importer sans analyser immédiatement :

```bash
./ccc notebooklm import /chemin/vers/notebooklm_export.html --no-analyze
```

Vous pourrez analyser plus tard avec :

```bash
./ccc notebooklm analyze <IMPORT_ID>
```

### Voir tous vos imports

```bash
./ccc notebooklm list
```

Affiche :
- ID de l'import
- Date d'import
- Nombre de notes
- Statut d'analyse

### Voir les détails d'un import

```bash
./ccc notebooklm show <IMPORT_ID>
```

Exemple :
```bash
./ccc notebooklm show 20251114_143022
```

---

## 🔍 Analyse et génération d'idées {#analyse}

### Comment fonctionne l'analyse ?

L'analyseur de CCC scanne votre contenu pour détecter :

#### 🔧 **Outils potentiels**

Le système détecte automatiquement les mentions de :
- **Testing** : pytest, unittest, testing framework
- **Containerization** : Docker, Kubernetes
- **CI/CD** : GitHub Actions, GitLab CI
- **Note-taking** : Notion, Roam, Obsidian
- **AI/LLM** : Claude, GPT, OpenAI, Anthropic
- **MCP** : Model Context Protocol
- **Communication** : Slack, Discord, webhooks
- **Monitoring** : Prometheus, Grafana, metrics
- **Caching** : Redis, Memcached
- **VCS** : Git, version control

#### 💡 **Idées de features**

Le système détecte les patterns suivants :
- "need a dashboard" → Suggestion de dashboard
- "automate this" → Suggestion d'automation
- "integrate with X" → Suggestion d'intégration
- "export/import data" → Suggestion d'import/export
- "search for X" → Suggestion d'amélioration de recherche
- "performance issue" → Suggestion d'optimisation
- "bug/error/problem" → Suggestion de bug fix

#### 📊 **Insights clés**

Extraction automatique de :
- Phrases contenant "key", "important", "crucial"
- Recommandations et best practices
- Conclusions et takeaways

#### 🏷️ **Topics principaux**

- Analyse de fréquence des mots
- Extraction des 15-30 topics les plus mentionnés

### Analyse manuelle

Pour analyser un import spécifique :

```bash
./ccc notebooklm analyze 20251114_143022
```

### Voir les statistiques

```bash
./ccc notebooklm stats
```

---

## 💼 Exemples d'utilisation {#exemples}

### Exemple 1 : Transcript de podcast technique

**Scénario :** Vous écoutez un podcast sur l'architecture microservices et vous le transcrivez dans NotebookLM.

```bash
# 1. Exporter le HTML depuis NotebookLM (via DevTools)
# 2. Importer dans CCC
./ccc notebooklm import ~/Downloads/podcast_microservices.html

# 3. Vérifier les idées générées
./ccc ideas list
```

**Résultat attendu :**
- Idées sur Docker/Kubernetes si mentionné
- Idées sur patterns d'architecture
- Idées sur monitoring/observabilité
- Tags automatiques : "notebooklm", "auto-generated", "microservices"

### Exemple 2 : Notes de conférence

**Scénario :** Vous avez assisté à une conférence tech et pris des notes dans NotebookLM.

```bash
# Import
./ccc notebooklm import ~/Documents/conference_notes.html

# Voir les détails
./ccc notebooklm list
./ccc notebooklm show 20251114_150000

# Voir les idées générées
./ccc ideas search "notebooklm"
```

### Exemple 3 : Multiple imports

**Scénario :** Vous voulez importer plusieurs notebooks.

```bash
# Import sans analyse automatique
./ccc notebooklm import notebook1.html --no-analyze
./ccc notebooklm import notebook2.html --no-analyze
./ccc notebooklm import notebook3.html --no-analyze

# Analyser tous en une fois
./ccc notebooklm list  # Noter les IDs
./ccc notebooklm analyze 20251114_150001
./ccc notebooklm analyze 20251114_150002
./ccc notebooklm analyze 20251114_150003

# Voir les stats globales
./ccc notebooklm stats
```

---

## 🔧 Troubleshooting {#troubleshooting}

### Problème : "Could not find notes container in HTML"

**Cause :** Le HTML exporté ne contient pas la structure attendue.

**Solutions :**
1. Vérifiez que vous avez copié le bon élément (avec toutes les notes)
2. Essayez de copier un élément parent plus haut dans l'arbre HTML
3. Ouvrez le fichier HTML dans un navigateur pour vérifier le contenu
4. Essayez la méthode Google Takeout à la place

### Problème : "No notes parsed"

**Cause :** Le parser n'a pas pu extraire de notes du HTML.

**Solutions :**
1. Vérifiez que le fichier HTML contient du texte
2. Ouvrez le fichier dans un éditeur et vérifiez le contenu
3. Contactez l'équipe CCC avec un exemple de fichier HTML

### Problème : "Ideas not created"

**Cause :** L'analyse n'a pas généré d'idées (confidence trop basse ou pas de patterns détectés).

**Solutions :**
1. Vérifiez que le contenu contient des mots-clés pertinents
2. Ajustez le seuil de confiance dans `config.yaml`
3. Créez manuellement des idées basées sur l'analyse :
   ```bash
   # Voir les suggestions d'analyse
   ./ccc notebooklm show <IMPORT_ID>

   # Créer une idée manuellement
   ./ccc ideas add "Intégrer Docker" --type enhancement --tags "notebooklm,docker"
   ```

### Problème : "Module not found" ou erreurs d'import Python

**Cause :** Dépendances manquantes.

**Solutions :**
```bash
# Installer les dépendances
pip3 install beautifulsoup4 lxml html5lib

# Vérifier l'installation
python3 -c "import bs4; print('OK')"
```

---

## 🎓 Workflow recommandé

Voici le workflow optimal pour utiliser NotebookLM Integrator :

1. **📝 Créer du contenu dans NotebookLM**
   - Transcrire des podcasts
   - Prendre des notes de conférences
   - Documenter des recherches

2. **📤 Export régulier (hebdomadaire ou mensuel)**
   - Utilisez DevTools pour exporter le HTML
   - Nommez les fichiers avec des dates : `notebooklm_2025-11-14.html`

3. **📥 Import dans CCC**
   - Import automatique avec analyse
   - Vérification des idées générées

4. **✅ Review et action**
   - Passez en revue les idées générées
   - Ajustez les priorités
   - Votez sur les idées pertinentes
   - Ajoutez des commentaires

5. **🚀 Implémentation**
   - Utilisez `./ccc ideas board` pour voir votre backlog
   - Passez les idées en "todo" puis "in-progress"
   - Implémentez les features !

---

## 📞 Support

- **Issues** : Ouvrez une issue sur GitHub
- **Documentation** : Voir `README.md`
- **Configuration** : Voir `config.yaml`

**Bon courage avec NotebookLM Integrator ! 🚀**
