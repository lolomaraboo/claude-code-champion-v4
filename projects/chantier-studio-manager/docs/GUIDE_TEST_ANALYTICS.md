# 📊 Guide de Test - Système d'Analytics Phase 5

## 📋 Configuration

**Serveur:** http://localhost:5001
**Comptes de test:**
- Admin: `admin@chantier.fr` / `admin`
- Chef: `chef@chantier.fr` / `chef123`
- Ouvrier: `ouvrier@chantier.fr` / `ouvrier123`

---

## 🎯 Fonctionnalités Phase 5

### ✅ Ce qui a été implémenté

1. **Bibliothèque Chart.js** intégrée dans base.html
2. **Module Analytics** avec service de calcul de KPIs
3. **Graphiques sur Dashboard** (3 graphiques)
4. **Page Analytics dédiée** avec statistiques avancées
5. **Export de graphiques** (PNG + impression PDF)
6. **Lien Analytics** dans le menu de navigation

---

## 🧪 Tests à Effectuer

### Test 1: Graphiques sur le Dashboard 📈

**Objectif:** Vérifier les 3 graphiques principaux

**Étapes:**
1. Ouvrez http://localhost:5001
2. Connectez-vous avec **admin@chantier.fr** / **admin**
3. Sur le Dashboard, scrollez après les stats et les notifications
4. Vous devriez voir 3 cartes de graphiques :
   - **Tâches par Statut** (Donut chart) - bleu
   - **Tâches par Priorité** (Bar chart) - orange
   - **Budget par Catégorie** (Grouped bars) - vert

**Résultat attendu:**
```
✅ 3 graphiques visibles et interactifs
✅ Légendes affichées
✅ Hover montre les valeurs détaillées
✅ Couleurs cohérentes avec le design
```

---

### Test 2: Page Analytics Complète 📊

**Objectif:** Explorer la page analytics avec tous les KPIs

**Étapes:**
1. Cliquez sur **Analytics** dans le menu latéral (icône graph-up)
2. Observez les différentes sections

**Résultat attendu:**

#### Section 1: KPIs Principaux (4 cartes)
- **Taux de complétion** : % avec progress bar
- **Variance Budget** : % avec icône flèche (rouge si dépassement, vert si économie)
- **Santé Stock** : % avec nombre de matériaux en stock bas
- **Activité (7j)** : Nombre d'actions récentes

#### Section 2: Santé du Planning
- 4 colonnes : À temps, En retard, Dépassées, À risque
- Score de santé global avec progress bar colorée

#### Section 3: Graphiques Analytiques (2 graphiques)
- **Progression dans le Temps** (30 jours) - Line chart
- **Productivité de l'Équipe** - Horizontal bar chart

#### Section 4: État des Stocks
- Graphique comparant stock actuel vs minimum
- Barres rouges pour stocks critiques, vertes pour stocks OK

#### Section 5: Tableau Efficacité des Coûts
- Liste de toutes les catégories budget
- Colonnes : Estimé, Réel, Variance, Variance %, Statut
- Ligne TOTAL en bas avec calculs globaux
- Badges colorés : Dépassement (rouge), Sous-estimé (vert), Conforme (bleu)

#### Section 6: Activité Récente
- 4 cartes avec compteurs :
  - Tâches complétées
  - Nouvelles tâches
  - Modifications budget
  - Entrées journal

---

### Test 3: Export des Graphiques 💾

**Objectif:** Tester les fonctionnalités d'export

**Méthode 1: Export PNG**

**Étapes:**
1. Sur la page Analytics
2. Cliquez sur **"Exporter les graphiques"** (bouton bleu en haut à droite)
3. Attendez la confirmation

**Résultat attendu:**
```
✅ Message : "Graphiques exportés avec succès!"
✅ 3 fichiers PNG téléchargés :
   - timeline_progress_YYYY-MM-DD.png
   - team_productivity_YYYY-MM-DD.png
   - materials_stock_YYYY-MM-DD.png
```

**Méthode 2: Export PDF (Impression)**

**Étapes:**
1. Sur la page Analytics
2. Cliquez sur **"Imprimer / PDF"** (bouton rouge)
3. La boîte de dialogue d'impression s'ouvre
4. Sélectionnez "Enregistrer en PDF" comme destination

**Résultat attendu:**
```
✅ Vue d'impression optimisée (sans sidebar, sans boutons)
✅ Tous les graphiques visibles
✅ Mise en page adaptée pour impression
✅ Marges correctes (1.5cm)
```

---

## 🔍 Vérifications Techniques

### Vérifier Chart.js chargé
Ouvrez la console navigateur (F12) et tapez :
```javascript
typeof Chart
```
Doit retourner : `"function"`

### Vérifier les données transmises
Console > Network > Rafraîchir /analytics
Vérifier que la réponse contient :
- `chart_data` avec toutes les clés
- `kpis` avec tasks, budget, materials, checklist
- `cost_efficiency` avec categories
- `schedule_health` avec on_time, late, overdue
- `activity_summary` avec les compteurs

---

## 📐 Design et UX

### Couleurs des Graphiques
- **Tâches (statuts)** : Gris (TODO), Cyan (IN_PROGRESS), Vert (COMPLETED), Rouge (BLOCKED)
- **Tâches (priorités)** : Rouge (Critique), Orange (Haute), Jaune (Moyenne), Teal (Basse), Gris (Optionnelle)
- **Budget** : Cyan (Estimé), Vert (Réel)
- **Stock** : Rouge (critique), Vert (OK), Gris (minimum)

### Responsive Design
- Graphiques adaptent leur taille à l'écran
- Textes lisibles sur mobile
- Tooltips affichent valeurs détaillées au survol

---

## 🧩 Architecture Technique

### Fichiers Créés

```
analytics/
├── __init__.py                    # Module init
└── analytics_service.py           # Service avec 9 méthodes de calcul KPI

web/
├── app.py                         # Route /analytics ajoutée
└── templates/
    ├── base.html                  # Chart.js CDN ajouté
    ├── dashboard.html             # 3 graphiques + JS
    └── analytics.html             # Page complète (NEW)
```

### Méthodes Analytics Service

**KPIs Globaux:**
- `get_global_kpis()` - Vue d'ensemble complète

**Données Graphiques:**
- `get_tasks_by_status()` - Distribution par statut
- `get_tasks_by_priority()` - Distribution par priorité
- `get_budget_by_category()` - Budget estimé vs réel
- `get_materials_stock_status()` - Top 10 matériaux
- `get_timeline_progress()` - Progression 30 derniers jours
- `get_team_productivity()` - Tâches par membre

**Statistiques Avancées:**
- `get_cost_efficiency()` - Analyse coûts par catégorie
- `get_schedule_health()` - Santé du planning
- `get_activity_summary()` - Activité récente (7j)

---

## 🎨 Graphiques Disponibles

### Dashboard (3 graphiques)
1. **Donut Chart** - Tâches par statut
2. **Bar Chart** - Tâches par priorité
3. **Grouped Bar Chart** - Budget par catégorie

### Page Analytics (3 graphiques)
1. **Line Chart** - Timeline progression
2. **Horizontal Bar** - Productivité équipe
3. **Grouped Bar** - État des stocks

**Total : 6 graphiques interactifs**

---

## ⚡ Performance

- Chart.js chargé via CDN (version 4.4.0)
- Graphiques rendus côté client (pas de latence serveur)
- Données calculées en SQLAlchemy (optimisé)
- Export PNG utilise canvas.toBase64Image() (instantané)

---

## 🐛 Dépannage

### Problème: Graphiques ne s'affichent pas
```bash
# Vérifier les logs
tail -f /tmp/flask_analytics.log

# Vérifier Chart.js chargé (console navigateur)
typeof Chart  # doit retourner "function"
```

### Problème: Données vides
```bash
# Créer des données de test
python3 test_notifications.py
```

### Problème: Erreur export PNG
- Vérifier que les graphiques sont bien chargés avant d'exporter
- Attendre 2-3 secondes après le chargement de la page
- Utiliser un navigateur moderne (Chrome, Firefox, Safari)

---

## 📊 Prochaines Améliorations (Suggestions)

**Phase 5.5 (optionnel) :**
- Filtres temporels (semaine, mois, année)
- Comparaison entre périodes
- Prédictions basées sur tendances
- Alertes visuelles sur graphiques
- Dashboard temps réel avec auto-refresh
- Exports Excel des données analytics

---

## ✅ Checklist de Test

- [ ] Dashboard affiche 3 graphiques
- [ ] Page Analytics accessible via menu
- [ ] 4 KPIs principaux affichés
- [ ] Santé du planning calculée
- [ ] 3 graphiques analytics fonctionnels
- [ ] Tableau efficacité coûts complet
- [ ] Activité récente affichée
- [ ] Export PNG fonctionne (3 fichiers)
- [ ] Impression PDF bien formatée
- [ ] Pas d'erreurs dans console
- [ ] Design cohérent avec le reste de l'app

---

## 🚀 Phase 5 Complétée !

**Récapitulatif :**
- ✅ Chart.js intégré
- ✅ Analytics service créé (9 méthodes)
- ✅ 6 graphiques implémentés
- ✅ Page Analytics dédiée
- ✅ Export PNG + PDF
- ✅ Menu Analytics ajouté
- ✅ Serveur démarré sans erreurs

**Fichiers modifiés :** 4
**Fichiers créés :** 3
**Lignes de code :** ~800+

Bon test ! 📊
