# 🔔 Guide de Test - Système de Notifications

## 📋 Configuration Actuelle

**Serveur:** http://localhost:5001
**Mode:** Développement (emails affichés dans la console/log)
**Comptes de test disponibles:**
- Admin: `admin@chantier.fr` / `admin`
- Chef: `chef@chantier.fr` / `chef123`
- Ouvrier: `ouvrier@chantier.fr` / `ouvrier123`

---

## 🧪 Tests à Effectuer

### Test 1: Email de Test 📧

**Objectif:** Vérifier que le système d'envoi d'emails fonctionne

**Étapes:**
1. Ouvrez votre navigateur: http://localhost:5001
2. Connectez-vous avec **admin@chantier.fr** / **admin**
3. Sur le Dashboard, localisez le panneau **"Notifications & Alertes"** (bandeau bleu)
4. Section "Test Email", cliquez sur **"Envoyer email de test"**
5. Attendez le message de confirmation (vert)

**Résultat attendu:**
```
✅ Message: "Email de test envoyé à admin@chantier.fr"
```

**Dans la console Flask** (`/tmp/flask_stock.log`):
- Vous devriez voir l'email formaté avec:
  - Subject: "🧪 Email de test - Chantier Studio Manager"
  - Destinataire: admin@chantier.fr
  - Corps HTML avec informations de configuration

---

### Test 2: Vérification des Alertes 🚨

**Objectif:** Déclencher la vérification automatique des 3 types d'alertes

**Étapes:**
1. Toujours connecté en tant qu'admin
2. Sur le Dashboard, panneau "Notifications & Alertes"
3. Section "Vérifier les alertes", cliquez sur **"Vérifier maintenant"**
4. Attendez le résumé (quelques secondes)

**Résultat attendu:**
```
✅ Vérification terminée :
- 1 rappel(s) de tâches envoyé(s)
- 1 alerte(s) de stock envoyée(s)
- 1 alerte(s) budgétaire(s) envoyée(s)
Total : 3 notification(s)
```

**Détails des notifications créées:**

#### a) Rappel de Tâche
- **Destinataire:** chef@chantier.fr (Jean Dupont)
- **Subject:** "⏰ Rappel: Tâche 'Tâche urgente - Test notification' à compléter"
- **Contenu:**
  - Titre de la tâche
  - Phase, Priorité, Date limite
  - Call to action

#### b) Alerte Stock Bas
- **Destinataire:** admin@chantier.fr
- **Subject:** "🚨 Alerte Stock Bas: Laine de roche - Test alerte stock"
- **Contenu:**
  - Nom du matériau
  - Stock actuel: 5 m² vs minimum: 20 m²
  - Info fournisseur

#### c) Alerte Budget
- **Destinataire:** admin@chantier.fr
- **Subject:** "⚠️ Alerte Budget: Dépassement Matériaux Test"
- **Contenu:**
  - Budget estimé: 8,000.00 €
  - Dépense réelle: 9,100.00 €
  - Dépassement: +1,100.00 € (+13.75%)

---

### Test 3: Visualiser les Emails (Mode Dev) 📬

**Méthode 1: Console Flask**
```bash
tail -f /tmp/flask_stock.log
```
Les emails s'affichent en texte dans la console.

**Méthode 2: Serveur SMTP de test (optionnel)**

Si vous voulez voir les emails dans une vraie interface:

1. Installez un serveur SMTP de test:
```bash
pip3 install aiosmtpd
```

2. Lancez-le dans un terminal séparé:
```bash
python3 -m aiosmtpd -n -l localhost:8025
```

3. Les emails apparaîtront dans ce terminal

**Méthode 3: MailHog (optionnel, le plus visuel)**
```bash
# Installer MailHog (macOS avec Homebrew)
brew install mailhog

# Lancer MailHog
mailhog

# Interface web: http://localhost:8025
```

---

## 🔍 Vérification des Données de Test

### Voir la tâche urgente:
1. Menu: **Planning**
2. Cherchez: "Tâche urgente - Test notification"
3. Phase: "Tests"
4. Date limite: Dans 2 jours
5. Assignée à: Jean Dupont

### Voir le matériau en stock bas:
1. Menu: **Matériaux**
2. Cherchez: "Laine de roche - Test alerte stock"
3. Badge rouge: Stock actuel (5) < Stock min (20)

### Voir le dépassement budget:
1. Menu: **Budget**
2. Catégorie: "Matériaux Test"
3. Somme: estimé 8,000 € vs réel 9,100 €

---

## 🎨 Design des Emails

Tous les emails ont un design professionnel avec:
- **Header:** Fond bleu (#2E86AB) avec logo
- **Body:** Contenu structuré avec info-box colorée
- **Footer:** Informations de génération

**Couleurs par type:**
- Rappel tâche: 🟠 Orange (warning)
- Stock bas: 🔴 Rouge (danger)
- Budget: 🟡 Jaune (alert)
- Test: 🔵 Bleu (info)

---

## ⚙️ Configuration pour Production

Pour envoyer de vrais emails en production:

1. **Éditer `web/app.py`:**
```python
# Exemple avec Gmail
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'votre.email@gmail.com'
app.config['MAIL_PASSWORD'] = 'votre-mot-de-passe-app'
app.config['MAIL_SUPPRESS_SEND'] = False
```

2. **Ou utiliser un service tiers:**
- SendGrid
- Mailgun
- Amazon SES
- Postmark

---

## 📊 Automatisation (Futur)

Pour automatiser les vérifications:

**Option 1: Cron Job**
```bash
# Vérifier les alertes tous les jours à 9h
0 9 * * * curl -X POST http://localhost:5001/notifications/check
```

**Option 2: Celery (Tâches périodiques)**
```python
from celery import Celery
from celery.schedules import crontab

@celery.task
def check_daily_alerts():
    with app.app_context():
        alert_manager.run_all_checks(session)
```

---

## ✅ Checklist de Test

- [ ] Email de test envoyé avec succès
- [ ] Vérification des alertes déclenchée
- [ ] 3 notifications détectées (tâche + stock + budget)
- [ ] Emails visibles dans la console/log
- [ ] Design HTML correct des emails
- [ ] Panneau notifications visible (admin uniquement)
- [ ] Boutons fonctionnels avec feedback

---

## 🐛 Dépannage

### Problème: "Erreur lors de l'envoi"
- Vérifier que Flask-Mail est installé: `pip3 list | grep Flask-Mail`
- Vérifier les logs: `tail -f /tmp/flask_stock.log`

### Problème: "Aucune notification envoyée"
- Vérifier les données de test: `python3 test_notifications.py`
- Vérifier que les emails des utilisateurs sont renseignés
- Vérifier les seuils (2 jours pour tâches, 10% pour budget)

### Problème: "Panneau non visible"
- Vérifier que vous êtes connecté en tant qu'admin
- Le panneau n'apparaît que sur le Dashboard

---

## 📞 Support

Pour toute question, vérifiez:
1. Console Flask: `/tmp/flask_stock.log`
2. Console navigateur (F12)
3. Base de données: `sqlite3 .studio_chantier.db`

Bon test ! 🚀
