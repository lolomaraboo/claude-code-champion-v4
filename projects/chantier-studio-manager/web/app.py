"""
Application Web Flask pour Chantier Studio Manager
Interface graphique pour la gestion de chantier avec collaboration en temps réel
"""
from flask import Flask, render_template, jsonify, request, redirect, url_for, flash, session, send_file
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from functools import wraps
from pathlib import Path
import sys
from datetime import datetime

# Ajouter le répertoire parent au path pour importer les modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_db
from models import Task, BudgetItem, Material, ChecklistItem, JournalEntry, ProjectConfig, User
from modules import ProjectPlanner, BudgetManager, MaterialsDatabase, Checklist, Journal
from exports.excel_generator import ExcelExporter
from exports.pdf_generator import PDFExporter
from flask_mail import Mail
from notifications.email_service import EmailService
from notifications.alert_manager import AlertManager
from analytics.analytics_service import AnalyticsService

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production-2025'
app.config['SESSION_TYPE'] = 'filesystem'

# Configuration Flask-Mail (mode console pour dev, configurer SMTP pour prod)
app.config['MAIL_SERVER'] = 'localhost'
app.config['MAIL_PORT'] = 8025  # Port pour serveur de test
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = None
app.config['MAIL_PASSWORD'] = None
app.config['MAIL_DEFAULT_SENDER'] = 'noreply@chantier-studio.fr'
app.config['MAIL_DEBUG'] = True  # Mode debug: affiche les emails dans la console
app.config['MAIL_SUPPRESS_SEND'] = False  # Set True to suppress actual sending

# Initialiser SocketIO pour le temps réel
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Initialiser Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'

# Initialiser la DB
db = get_db()

# Initialiser Flask-Mail et les services de notification
mail = Mail(app)
email_service = EmailService(app, mail)
alert_manager = AlertManager(email_service)

# Initialiser le service d'analytics
analytics_service = AnalyticsService()

# Suivi des utilisateurs connectés
connected_users = {}


# ========== Middleware pour désactiver le cache en développement ==========

@app.after_request
def add_header(response):
    """Ajouter des headers pour désactiver le cache du navigateur en développement"""
    if app.debug:
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '-1'
    return response


# ========== Flask-Login Configuration ==========

@login_manager.user_loader
def load_user(user_id):
    """Charger un utilisateur depuis la base de données"""
    try:
        with next(db.get_session()) as session:
            user = session.query(User).get(int(user_id))
            if user:
                # Forcer le chargement de tous les attributs avant de fermer la session
                _ = user.id, user.email, user.name, user.role, user.is_active
                session.expunge(user)  # Détacher APRÈS avoir chargé les attributs
            return user
    except:
        return None


def permission_required(permission):
    """Décorateur pour vérifier les permissions"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Vous devez être connecté pour accéder à cette page.', 'warning')
                return redirect(url_for('login'))
            if not current_user.has_permission(permission):
                flash('Vous n\'avez pas la permission d\'effectuer cette action.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# ========== Routes d'Authentification ==========

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Page de connexion"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = request.form.get('remember', False) == 'on'

        with next(db.get_session()) as session:
            user = session.query(User).filter_by(email=email).first()

            if user and user.check_password(password) and user.is_active:
                # Mise à jour du dernier login
                user.last_login = datetime.now()
                session.commit()

                # Forcer le chargement de tous les attributs nécessaires
                user_id = user.id
                user_name = user.name
                _ = user.email, user.role, user.is_active

                # Détacher APRÈS avoir chargé tous les attributs
                session.expunge(user)

                # Connexion
                login_user(user, remember=remember)
                flash(f'Bienvenue {user_name} !', 'success')

                # Rediriger vers la page demandée ou l'accueil
                next_page = request.args.get('next')
                return redirect(next_page if next_page else url_for('index'))
            else:
                flash('Email ou mot de passe incorrect.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """Déconnexion"""
    logout_user()
    flash('Vous avez été déconnecté.', 'info')
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Page d'inscription (désactivée par défaut - admin uniquement)"""
    # Par sécurité, la création de comptes est réservée aux admins
    flash('La création de compte est désactivée. Contactez un administrateur.', 'warning')
    return redirect(url_for('login'))


# ========== Routes Pages ==========

@app.route('/')
@login_required
def index():
    """Page d'accueil - Dashboard"""
    with next(db.get_session()) as session:
        config = session.query(ProjectConfig).first()

        # Statistiques générales
        total_tasks = session.query(Task).count()
        completed_tasks = session.query(Task).filter(Task.status == 'COMPLETED').count()
        total_budget_items = session.query(BudgetItem).count()
        total_materials = session.query(Material).count()
        checklist_items = session.query(ChecklistItem).count()
        checklist_completed = session.query(ChecklistItem).filter(ChecklistItem.is_completed == True).count()

        stats = {
            'project_name': config.project_name if config else 'Projet non configuré',
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'progress': (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
            'total_budget_items': total_budget_items,
            'total_materials': total_materials,
            'checklist_items': checklist_items,
            'checklist_completed': checklist_completed,
            'checklist_progress': (checklist_completed / checklist_items * 100) if checklist_items > 0 else 0
        }

        # Données pour les graphiques
        chart_data = {
            'tasks_by_status': analytics_service.get_tasks_by_status(session),
            'tasks_by_priority': analytics_service.get_tasks_by_priority(session),
            'budget_by_category': analytics_service.get_budget_by_category(session)
        }

        return render_template('dashboard.html', stats=stats, config=config, chart_data=chart_data)


def load_subtasks_recursive(session, parent_id, depth=0):
    """Charge récursivement toutes les sous-tâches d'une tâche"""
    subtasks = session.query(Task).filter(
        Task.parent_task_id == parent_id
    ).order_by(Task.display_order).all()

    for subtask in subtasks:
        subtask.depth = depth
        subtask.subtasks = load_subtasks_recursive(session, subtask.id, depth + 1)

    return subtasks


@app.route('/tasks')
@login_required
def tasks():
    """Page de gestion des tâches"""
    with next(db.get_session()) as session:
        # Récupérer uniquement les tâches principales (sans parent), ordonnées
        main_tasks = session.query(Task).filter(Task.parent_task_id == None).order_by(Task.display_order, Task.priority, Task.id).all()

        # Grouper par phase avec toutes leurs sous-tâches (récursif)
        tasks_by_phase = {}
        for task in main_tasks:
            phase = task.phase or "Sans phase"
            if phase not in tasks_by_phase:
                tasks_by_phase[phase] = []

            # Charger récursivement toutes les sous-tâches
            task.depth = 0
            task.subtasks = load_subtasks_recursive(session, task.id, depth=1)

            tasks_by_phase[phase].append(task)

        # Récupérer tous les utilisateurs actifs pour l'assignation
        users = session.query(User).filter_by(is_active=True).order_by(User.name).all()

        return render_template('tasks.html', tasks_by_phase=tasks_by_phase, users=users, now=datetime.now())


@app.route('/budget')
@login_required
def budget():
    """Page de gestion du budget"""
    with next(db.get_session()) as session:
        config = session.query(ProjectConfig).first()
        items = session.query(BudgetItem).all()

        budget_manager = BudgetManager()
        summary = budget_manager.get_budget_summary(session)

        return render_template('budget.html', items=items, summary=summary, config=config)


@app.route('/materials')
@login_required
def materials():
    """Page de gestion des matériaux"""
    with next(db.get_session()) as session:
        all_materials = session.query(Material).order_by(Material.category, Material.id).all()

        return render_template('materials.html', materials=all_materials)


@app.route('/checklist')
@login_required
def checklist():
    """Page de la checklist"""
    with next(db.get_session()) as session:
        items = session.query(ChecklistItem).order_by(ChecklistItem.category, ChecklistItem.id).all()

        # Grouper par catégorie
        items_by_category = {}
        for item in items:
            cat = item.category or "Autre"
            if cat not in items_by_category:
                items_by_category[cat] = []
            items_by_category[cat].append(item)

        return render_template('checklist.html', items_by_category=items_by_category)


@app.route('/journal')
@login_required
def journal():
    """Page du journal de chantier"""
    with next(db.get_session()) as session:
        entries = session.query(JournalEntry).order_by(JournalEntry.date.desc()).all()

        return render_template('journal.html', entries=entries)


@app.route('/analytics')
@login_required
def analytics():
    """Page d'analytics avec KPIs et graphiques avancés"""
    with next(db.get_session()) as session:
        # KPIs globaux
        kpis = analytics_service.get_global_kpis(session)

        # Données pour graphiques
        chart_data = {
            'tasks_by_status': analytics_service.get_tasks_by_status(session),
            'tasks_by_priority': analytics_service.get_tasks_by_priority(session),
            'budget_by_category': analytics_service.get_budget_by_category(session),
            'materials_stock': analytics_service.get_materials_stock_status(session),
            'timeline_progress': analytics_service.get_timeline_progress(session),
            'team_productivity': analytics_service.get_team_productivity(session)
        }

        # Statistiques avancées
        cost_efficiency = analytics_service.get_cost_efficiency(session)
        schedule_health = analytics_service.get_schedule_health(session)
        activity_summary = analytics_service.get_activity_summary(session, days=7)

        return render_template('analytics.html',
                             kpis=kpis,
                             chart_data=chart_data,
                             cost_efficiency=cost_efficiency,
                             schedule_health=schedule_health,
                             activity_summary=activity_summary)


@app.route('/users')
@login_required
@permission_required('manage_users')
def users():
    """Page de gestion des utilisateurs (Admin uniquement)"""
    with next(db.get_session()) as session:
        all_users = session.query(User).order_by(User.created_at.desc()).all()
        return render_template('users.html', users=all_users)


# ========== API REST ==========

@app.route('/api/tasks', methods=['GET'])
def api_get_tasks():
    """API: Liste des tâches"""
    with next(db.get_session()) as session:
        tasks = session.query(Task).all()
        return jsonify([{
            'id': t.id,
            'phase': t.phase,
            'title': t.title,
            'status': t.status,
            'priority': t.priority
        } for t in tasks])


@app.route('/api/calendar/events', methods=['GET'])
@login_required
def api_calendar_events():
    """API: Événements du calendrier (format FullCalendar)"""
    with next(db.get_session()) as session:
        tasks = session.query(Task).filter(
            Task.start_date.isnot(None)
        ).all()

        # Couleurs par statut
        status_colors = {
            'TODO': '#6c757d',        # Gris
            'IN_PROGRESS': '#0dcaf0',  # Cyan
            'COMPLETED': '#198754',    # Vert
            'BLOCKED': '#dc3545',      # Rouge
            'CANCELLED': '#6c757d'     # Gris
        }

        events = []
        for task in tasks:
            event = {
                'id': task.id,
                'title': task.title,
                'start': task.start_date.isoformat() if task.start_date else None,
                'end': task.end_date.isoformat() if task.end_date else None,
                'backgroundColor': status_colors.get(task.status, '#6c757d'),
                'borderColor': status_colors.get(task.status, '#6c757d'),
                'extendedProps': {
                    'phase': task.phase,
                    'status': task.status,
                    'priority': task.priority,
                    'assigned_to': task.assigned_to,
                    'description': task.description
                }
            }
            events.append(event)

        return jsonify(events)


@app.route('/api/calendar/update-dates', methods=['POST'])
@login_required
def api_calendar_update_dates():
    """API: Mettre à jour les dates d'une tâche (drag & drop)"""
    data = request.get_json()
    task_id = data.get('id')
    new_start = data.get('start')
    new_end = data.get('end')

    if not task_id:
        return jsonify({'success': False, 'error': 'ID manquant'}), 400

    with next(db.get_session()) as session:
        task = session.query(Task).get(task_id)
        if not task:
            return jsonify({'success': False, 'error': 'Tâche introuvable'}), 404

        # Mettre à jour les dates
        if new_start:
            task.start_date = datetime.fromisoformat(new_start.replace('Z', '+00:00'))
        if new_end:
            task.end_date = datetime.fromisoformat(new_end.replace('Z', '+00:00'))

        task.updated_at = datetime.now()
        session.commit()

        # Notifier via WebSocket
        socketio.emit('task_changed', {
            'task_id': task_id,
            'updated_by': current_user.name
        })

        return jsonify({'success': True, 'message': 'Dates mises à jour'})


@app.route('/api/budget/summary', methods=['GET'])
def api_budget_summary():
    """API: Résumé du budget"""
    with next(db.get_session()) as session:
        budget_manager = BudgetManager()
        summary = budget_manager.get_budget_summary(session)
        return jsonify(summary)


@app.route('/api/stats', methods=['GET'])
def api_stats():
    """API: Statistiques générales"""
    with next(db.get_session()) as session:
        total_tasks = session.query(Task).count()
        completed_tasks = session.query(Task).filter(Task.status == 'COMPLETED').count()

        return jsonify({
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'progress': (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        })


# ========== CRUD API - Tasks ==========

@app.route('/api/tasks', methods=['POST'])
def api_create_task():
    """API: Créer une nouvelle tâche"""
    data = request.get_json()

    with next(db.get_session()) as session:
        # Parse dates if provided
        start_date = None
        end_date = None
        if data.get('start_date'):
            try:
                start_date = datetime.fromisoformat(data.get('start_date').replace('Z', '+00:00'))
            except:
                pass
        if data.get('end_date'):
            try:
                end_date = datetime.fromisoformat(data.get('end_date').replace('Z', '+00:00'))
            except:
                pass

        task = Task(
            phase=data.get('phase'),
            title=data.get('title'),
            description=data.get('description'),
            status=data.get('status', 'TODO'),
            priority=data.get('priority', 3),
            estimated_duration_days=data.get('estimated_days'),
            assigned_to=data.get('assigned_to'),
            start_date=start_date,
            end_date=end_date,
            parent_task_id=data.get('parent_task_id'),
            display_order=data.get('display_order', 0)
        )
        session.add(task)
        session.commit()

        # Broadcast via WebSocket
        socketio.emit('task_changed', {
            'action': 'created',
            'task': {
                'id': task.id,
                'phase': task.phase,
                'title': task.title,
                'status': task.status
            },
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True, 'id': task.id}), 201


@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def api_update_task(task_id):
    """API: Mettre à jour une tâche"""
    data = request.get_json()

    with next(db.get_session()) as session:
        task = session.query(Task).get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404

        # Mettre à jour les champs
        if 'phase' in data:
            task.phase = data['phase']
        if 'title' in data:
            task.title = data['title']
        if 'description' in data:
            task.description = data['description']
        if 'status' in data:
            task.status = data['status']
        if 'priority' in data:
            task.priority = data['priority']
        if 'assigned_to' in data:
            task.assigned_to = data['assigned_to']
        if 'estimated_days' in data:
            task.estimated_duration_days = data['estimated_days']
        if 'start_date' in data:
            try:
                task.start_date = datetime.fromisoformat(data['start_date'].replace('Z', '+00:00')) if data['start_date'] else None
            except:
                pass
        if 'end_date' in data:
            try:
                task.end_date = datetime.fromisoformat(data['end_date'].replace('Z', '+00:00')) if data['end_date'] else None
            except:
                pass
        if 'parent_task_id' in data:
            # Allow changing the parent (hierarchy reorganization)
            task.parent_task_id = data['parent_task_id']

        session.commit()

        # Broadcast via WebSocket
        socketio.emit('task_changed', {
            'action': 'updated',
            'task': {
                'id': task.id,
                'phase': task.phase,
                'title': task.title,
                'status': task.status
            },
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def api_delete_task(task_id):
    """API: Supprimer une tâche"""
    with next(db.get_session()) as session:
        task = session.query(Task).get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404

        session.delete(task)
        session.commit()

        # Broadcast via WebSocket
        socketio.emit('task_changed', {
            'action': 'deleted',
            'task': {'id': task_id},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


@app.route('/api/tasks/reorder', methods=['POST'])
def api_reorder_tasks():
    """API: Réorganiser les tâches (drag & drop)"""
    data = request.get_json()
    tasks = data.get('tasks', [])

    if not tasks:
        return jsonify({'error': 'No tasks provided'}), 400

    with next(db.get_session()) as session:
        # Mettre à jour l'ordre de chaque tâche
        for task_data in tasks:
            task_id = task_data.get('id')
            display_order = task_data.get('display_order')

            task = session.query(Task).get(task_id)
            if task:
                task.display_order = display_order

        session.commit()

        # Broadcast via WebSocket
        socketio.emit('tasks_reordered', {
            'tasks': tasks,
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


# ========== CRUD API - Budget ==========

@app.route('/api/budget', methods=['POST'])
def api_create_budget_item():
    """API: Créer un item budget"""
    data = request.get_json()

    with next(db.get_session()) as session:
        item = BudgetItem(
            category=data.get('category'),
            description=data.get('description'),
            estimated_cost=data.get('estimated_cost', 0),
            actual_cost=data.get('actual_cost'),
            paid=data.get('paid', False)
        )
        session.add(item)
        session.commit()

        socketio.emit('budget_changed', {
            'action': 'created',
            'budget': {'id': item.id, 'category': item.category},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True, 'id': item.id}), 201


@app.route('/api/budget/<int:item_id>', methods=['PUT'])
def api_update_budget_item(item_id):
    """API: Mettre à jour un item budget"""
    data = request.get_json()

    with next(db.get_session()) as session:
        item = session.query(BudgetItem).get(item_id)
        if not item:
            return jsonify({'error': 'Budget item not found'}), 404

        if 'category' in data:
            item.category = data['category']
        if 'description' in data:
            item.description = data['description']
        if 'estimated_cost' in data:
            item.estimated_cost = data['estimated_cost']
        if 'actual_cost' in data:
            item.actual_cost = data['actual_cost']
        if 'paid' in data:
            item.paid = data['paid']

        session.commit()

        socketio.emit('budget_changed', {
            'action': 'updated',
            'budget': {'id': item.id, 'category': item.category},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


@app.route('/api/budget/<int:item_id>', methods=['DELETE'])
def api_delete_budget_item(item_id):
    """API: Supprimer un item budget"""
    with next(db.get_session()) as session:
        item = session.query(BudgetItem).get(item_id)
        if not item:
            return jsonify({'error': 'Budget item not found'}), 404

        session.delete(item)
        session.commit()

        socketio.emit('budget_changed', {
            'action': 'deleted',
            'budget': {'id': item_id},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


# ========== CRUD API - Checklist ==========

@app.route('/api/checklist', methods=['POST'])
def api_create_checklist_item():
    """API: Créer un item de checklist"""
    data = request.get_json()

    with next(db.get_session()) as session:
        item = ChecklistItem(
            category=data.get('category'),
            title=data.get('title'),
            description=data.get('description'),
            is_completed=False
        )
        session.add(item)
        session.commit()

        socketio.emit('checklist_changed', {
            'action': 'created',
            'item': {'id': item.id, 'title': item.title, 'category': item.category},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True, 'id': item.id}), 201


@app.route('/api/checklist/<int:item_id>/toggle', methods=['POST'])
def api_toggle_checklist(item_id):
    """API: Toggle le statut d'un item checklist"""
    with next(db.get_session()) as session:
        item = session.query(ChecklistItem).get(item_id)
        if not item:
            return jsonify({'error': 'Checklist item not found'}), 404

        item.is_completed = not item.is_completed
        if item.is_completed:
            item.completed_date = datetime.now()
            item.completed_by = 'Web User'
        else:
            item.completed_date = None
            item.completed_by = None

        session.commit()

        socketio.emit('checklist_changed', {
            'action': 'toggled',
            'item': {
                'id': item.id,
                'title': item.title,
                'is_completed': item.is_completed
            },
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True, 'is_completed': item.is_completed})


@app.route('/api/checklist/<int:item_id>', methods=['DELETE'])
def api_delete_checklist_item(item_id):
    """API: Supprimer un item de checklist"""
    with next(db.get_session()) as session:
        item = session.query(ChecklistItem).get(item_id)
        if not item:
            return jsonify({'error': 'Checklist item not found'}), 404

        item_title = item.title
        session.delete(item)
        session.commit()

        socketio.emit('checklist_changed', {
            'action': 'deleted',
            'item': {'id': item_id, 'title': item_title},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


# ========== CRUD API - Materials ==========

@app.route('/api/materials', methods=['POST'])
def api_create_material():
    """API: Créer un matériau"""
    data = request.get_json()

    with next(db.get_session()) as session:
        material = Material(
            category=data.get('category'),
            name=data.get('name'),
            brand=data.get('brand'),
            quantity_needed=data.get('quantity_needed', 0),
            unit=data.get('unit', 'unité'),
            unit_price=data.get('unit_price', 0),
            quantity_ordered=data.get('quantity_ordered', 0),
            quantity_received=data.get('quantity_received', 0)
        )
        session.add(material)
        session.commit()

        socketio.emit('material_changed', {
            'action': 'created',
            'material': {'id': material.id, 'name': material.name},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True, 'id': material.id}), 201


@app.route('/api/materials/<int:material_id>', methods=['PUT'])
def api_update_material(material_id):
    """API: Mettre à jour un matériau"""
    data = request.get_json()

    with next(db.get_session()) as session:
        material = session.get(Material, material_id)
        if not material:
            return jsonify({'error': 'Material not found'}), 404

        if 'category' in data:
            material.category = data['category']
        if 'name' in data:
            material.name = data['name']
        if 'brand' in data:
            material.brand = data['brand']
        if 'quantity_ordered' in data:
            material.quantity_ordered = float(data['quantity_ordered'])
        if 'quantity_received' in data:
            material.quantity_received = float(data['quantity_received'])
        if 'quantity_used' in data:
            material.quantity_used = float(data['quantity_used'])
        if 'stock_current' in data:
            material.stock_current = float(data['stock_current'])
        if 'stock_minimum' in data:
            material.stock_minimum = float(data['stock_minimum'])
        if 'unit_price' in data:
            material.unit_price = float(data['unit_price'])

        session.commit()

        socketio.emit('material_changed', {
            'action': 'updated',
            'material': {'id': material.id, 'name': material.name},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


@app.route('/api/materials/<int:material_id>', methods=['DELETE'])
def api_delete_material(material_id):
    """API: Supprimer un matériau"""
    with next(db.get_session()) as session:
        material = session.get(Material, material_id)
        if not material:
            return jsonify({'error': 'Material not found'}), 404

        material_name = material.name
        session.delete(material)
        session.commit()

        socketio.emit('material_changed', {
            'action': 'deleted',
            'material': {'id': material_id, 'name': material_name},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


# ========== CRUD API - Journal ==========

@app.route('/api/journal', methods=['POST'])
def api_create_journal_entry():
    """API: Créer une entrée journal"""
    data = request.get_json()

    with next(db.get_session()) as session:
        entry = JournalEntry(
            title=data.get('title'),
            content=data.get('content'),
            entry_type=data.get('entry_type', 'NOTE'),
            people_present=data.get('author', 'Web User'),  # Utiliser people_present
            date=datetime.now()
        )
        session.add(entry)
        session.commit()

        socketio.emit('journal_new_entry', {
            'entry': {
                'id': entry.id,
                'title': entry.title,
                'entry_type': entry.entry_type
            },
            'added_by': entry.people_present or 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True, 'id': entry.id}), 201


@app.route('/api/journal/<int:entry_id>', methods=['DELETE'])
def api_delete_journal_entry(entry_id):
    """API: Supprimer une entrée journal"""
    with next(db.get_session()) as session:
        entry = session.get(JournalEntry, entry_id)
        if not entry:
            return jsonify({'error': 'Journal entry not found'}), 404

        entry_title = entry.title
        session.delete(entry)
        session.commit()

        socketio.emit('journal_changed', {
            'action': 'deleted',
            'entry': {'id': entry_id, 'title': entry_title},
            'updated_by': 'Web User',
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


# ========== CRUD API - Users (Admin only) ==========

@app.route('/api/users', methods=['POST'])
@login_required
@permission_required('manage_users')
def api_create_user():
    """API: Créer un nouvel utilisateur (Admin uniquement)"""
    data = request.get_json()

    with next(db.get_session()) as session:
        # Vérifier si l'email existe déjà
        existing = session.query(User).filter_by(email=data['email']).first()
        if existing:
            return jsonify({'success': False, 'error': 'Email déjà utilisé'}), 400

        new_user = User(
            email=data['email'],
            name=data['name'],
            phone=data.get('phone', ''),
            role=data.get('role', 'OUVRIER')
        )
        new_user.set_password(data['password'])

        session.add(new_user)
        session.commit()

        # Broadcast via WebSocket
        socketio.emit('user_changed', {
            'action': 'created',
            'user': {'id': new_user.id, 'name': new_user.name, 'email': new_user.email},
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True, 'id': new_user.id}), 201


@app.route('/api/users/<int:user_id>', methods=['PUT'])
@login_required
@permission_required('manage_users')
def api_update_user(user_id):
    """API: Mettre à jour un utilisateur (Admin uniquement)"""
    data = request.get_json()

    with next(db.get_session()) as session:
        user = session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # Mettre à jour les champs
        if 'name' in data:
            user.name = data['name']
        if 'email' in data:
            user.email = data['email']
        if 'phone' in data:
            user.phone = data['phone']
        if 'role' in data:
            user.role = data['role']
        if 'is_active' in data:
            user.is_active = data['is_active']
        if 'password' in data and data['password']:
            user.set_password(data['password'])

        session.commit()

        # Broadcast via WebSocket
        socketio.emit('user_changed', {
            'action': 'updated',
            'user': {'id': user.id, 'name': user.name},
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@login_required
@permission_required('manage_users')
def api_delete_user(user_id):
    """API: Supprimer un utilisateur (Admin uniquement)"""
    with next(db.get_session()) as session:
        user = session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # Ne pas permettre de supprimer le dernier admin
        if user.role == 'ADMIN':
            admin_count = session.query(User).filter_by(role='ADMIN').count()
            if admin_count <= 1:
                return jsonify({'success': False, 'error': 'Impossible de supprimer le dernier administrateur'}), 400

        session.delete(user)
        session.commit()

        # Broadcast via WebSocket
        socketio.emit('user_changed', {
            'action': 'deleted',
            'user_id': user_id,
            'timestamp': datetime.now().isoformat()
        }, room='project')

        return jsonify({'success': True})


# ========== WebSocket Events - Collaboration temps réel ==========

@socketio.on('connect')
def handle_connect():
    """Gestion de la connexion d'un utilisateur"""
    user_id = request.sid
    username = request.args.get('username', f'User-{user_id[:8]}')

    connected_users[user_id] = {
        'id': user_id,
        'username': username,
        'connected_at': datetime.now().isoformat()
    }

    # Rejoindre la room principale du projet
    join_room('project')

    # Notifier tous les utilisateurs
    emit('user_joined', {
        'user': connected_users[user_id],
        'total_users': len(connected_users)
    }, room='project')

    # Envoyer la liste des utilisateurs connectés au nouveau venu
    emit('users_list', {
        'users': list(connected_users.values()),
        'total': len(connected_users)
    })

    print(f"✅ {username} connecté (total: {len(connected_users)})")


@socketio.on('disconnect')
def handle_disconnect():
    """Gestion de la déconnexion d'un utilisateur"""
    user_id = request.sid

    if user_id in connected_users:
        user = connected_users.pop(user_id)

        # Notifier tous les utilisateurs
        emit('user_left', {
            'user': user,
            'total_users': len(connected_users)
        }, room='project')

        print(f"👋 {user['username']} déconnecté (reste: {len(connected_users)})")


@socketio.on('task_updated')
def handle_task_update(data):
    """Broadcast d'une mise à jour de tâche"""
    user_id = request.sid
    username = connected_users.get(user_id, {}).get('username', 'Unknown')

    emit('task_changed', {
        'task': data,
        'updated_by': username,
        'timestamp': datetime.now().isoformat()
    }, room='project', include_self=False)

    print(f"📝 Tâche #{data.get('id')} mise à jour par {username}")


@socketio.on('budget_updated')
def handle_budget_update(data):
    """Broadcast d'une mise à jour budget"""
    user_id = request.sid
    username = connected_users.get(user_id, {}).get('username', 'Unknown')

    emit('budget_changed', {
        'budget': data,
        'updated_by': username,
        'timestamp': datetime.now().isoformat()
    }, room='project', include_self=False)

    print(f"💰 Budget mis à jour par {username}")


@socketio.on('checklist_updated')
def handle_checklist_update(data):
    """Broadcast d'une mise à jour checklist"""
    user_id = request.sid
    username = connected_users.get(user_id, {}).get('username', 'Unknown')

    emit('checklist_changed', {
        'item': data,
        'updated_by': username,
        'timestamp': datetime.now().isoformat()
    }, room='project', include_self=False)

    print(f"✅ Checklist mise à jour par {username}")


@socketio.on('journal_entry_added')
def handle_journal_entry(data):
    """Broadcast d'une nouvelle entrée journal"""
    user_id = request.sid
    username = connected_users.get(user_id, {}).get('username', 'Unknown')

    emit('journal_new_entry', {
        'entry': data,
        'added_by': username,
        'timestamp': datetime.now().isoformat()
    }, room='project', include_self=False)

    print(f"📔 Nouvelle entrée journal par {username}")


@socketio.on('request_sync')
def handle_sync_request():
    """Synchronisation à la demande"""
    with next(db.get_session()) as session:
        # Récupérer toutes les données
        tasks = session.query(Task).all()
        budget_items = session.query(BudgetItem).all()
        checklist_items = session.query(ChecklistItem).all()
        journal_entries = session.query(JournalEntry).order_by(JournalEntry.date.desc()).limit(20).all()

        emit('sync_data', {
            'tasks': [{'id': t.id, 'phase': t.phase, 'title': t.title, 'status': t.status} for t in tasks],
            'budget': [{'id': b.id, 'category': b.category, 'description': b.description} for b in budget_items],
            'checklist': [{'id': c.id, 'title': c.title, 'is_completed': c.is_completed} for c in checklist_items],
            'journal': [{'id': j.id, 'title': j.title, 'date': j.date.isoformat()} for j in journal_entries]
        })


# ========== ROUTES D'EXPORT ==========

@app.route('/export/tasks/excel')
@login_required
def export_tasks_excel():
    """Exporte les tâches vers Excel"""
    with next(db.get_session()) as session:
        # Récupérer les tâches groupées par phase
        main_tasks = session.query(Task).filter(Task.parent_task_id == None).order_by(Task.display_order, Task.priority).all()

        tasks_by_phase = {}
        for task in main_tasks:
            phase = task.phase or "Sans phase"
            if phase not in tasks_by_phase:
                tasks_by_phase[phase] = []

            task.subtasks = load_subtasks_recursive(session, task.id, depth=1)
            tasks_by_phase[phase].append(task)

        # Générer le fichier Excel
        exporter = ExcelExporter()
        excel_file = exporter.export_tasks(tasks_by_phase, project_name="Chantier Studio")

        return send_file(
            excel_file,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'planning_taches_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        )


@app.route('/export/budget/excel')
@login_required
def export_budget_excel():
    """Exporte le budget vers Excel"""
    with next(db.get_session()) as session:
        budget_items = session.query(BudgetItem).order_by(BudgetItem.category, BudgetItem.id).all()

        # Générer le fichier Excel
        exporter = ExcelExporter()
        excel_file = exporter.export_budget(budget_items, project_name="Chantier Studio")

        return send_file(
            excel_file,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'budget_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        )


@app.route('/export/materials/excel')
@login_required
def export_materials_excel():
    """Exporte l'inventaire des matériaux vers Excel"""
    with next(db.get_session()) as session:
        materials = session.query(Material).order_by(Material.category, Material.name).all()

        # Générer le fichier Excel
        exporter = ExcelExporter()
        excel_file = exporter.export_materials(materials, project_name="Chantier Studio")

        return send_file(
            excel_file,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'materiaux_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        )


@app.route('/export/project/pdf')
@login_required
def export_project_pdf():
    """Génère un rapport PDF de synthèse du projet"""
    with next(db.get_session()) as session:
        # Récupérer la config du projet
        project_config = session.query(ProjectConfig).first()

        # Calculer les statistiques
        all_tasks = session.query(Task).all()
        tasks_stats = {
            'total': len(all_tasks),
            'completed': len([t for t in all_tasks if t.status == 'COMPLETED']),
            'in_progress': len([t for t in all_tasks if t.status == 'IN_PROGRESS']),
            'todo': len([t for t in all_tasks if t.status == 'TODO']),
            'blocked': len([t for t in all_tasks if t.status == 'BLOCKED']),
        }
        tasks_stats['completion_rate'] = (tasks_stats['completed'] / tasks_stats['total'] * 100) if tasks_stats['total'] > 0 else 0

        budget_items = session.query(BudgetItem).all()
        total_estimated = sum(b.estimated_cost for b in budget_items)
        total_actual = sum(b.actual_cost for b in budget_items)
        total_paid = sum(b.actual_cost for b in budget_items if b.paid)
        budget_stats = {
            'total_estimated': total_estimated,
            'total_actual': total_actual,
            'variance': total_actual - total_estimated,
            'total_paid': total_paid,
            'remaining': total_actual - total_paid,
            'utilization_rate': (total_actual / total_estimated * 100) if total_estimated > 0 else 0
        }

        materials = session.query(Material).all()
        materials_stats = {
            'total': len(materials),
            'delivered': len([m for m in materials if m.delivered]),
            'pending': len([m for m in materials if not m.delivered]),
            'low_stock': len([m for m in materials if m.stock_current < m.stock_minimum])
        }

        stats = {
            'tasks': tasks_stats,
            'budget': budget_stats,
            'materials': materials_stats
        }

        # Générer le PDF
        exporter = PDFExporter()
        pdf_file = exporter.export_project_summary(project_config, stats, project_name="Chantier Studio")

        return send_file(
            pdf_file,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'rapport_projet_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        )


# ========== ROUTES DE NOTIFICATION ==========

@app.route('/notifications/check', methods=['POST'])
@login_required
@permission_required('manage_users')  # Admin uniquement
def check_notifications():
    """Déclenche manuellement la vérification des alertes"""
    with next(db.get_session()) as session:
        summary = alert_manager.run_all_checks(session)

        return jsonify({
            'success': True,
            'summary': {
                'task_reminders': summary['task_reminders'],
                'stock_alerts': summary['stock_alerts'],
                'budget_alerts': summary['budget_alerts'],
                'total': summary['total']
            },
            'message': f"{summary['total']} notification(s) envoyée(s)",
            'timestamp': summary['timestamp'].isoformat()
        })


@app.route('/notifications/test-email', methods=['POST'])
@login_required
def test_email():
    """Envoie un email de test à l'utilisateur connecté"""
    try:
        from flask_mail import Message

        msg = Message(
            subject="🧪 Email de test - Chantier Studio Manager",
            sender=app.config['MAIL_DEFAULT_SENDER'],
            recipients=[current_user.email]
        )

        msg.html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <div style="background-color: #2E86AB; color: white; padding: 20px; text-align: center;">
                <h1>🏗️ Chantier Studio Manager</h1>
                <p>Email de test</p>
            </div>
            <div style="padding: 20px;">
                <p>Bonjour {current_user.name},</p>
                <p>Ceci est un email de test pour vérifier que le système de notification fonctionne correctement.</p>
                <p><strong>Configuration actuelle:</strong></p>
                <ul>
                    <li>Serveur: {app.config['MAIL_SERVER']}:{app.config['MAIL_PORT']}</li>
                    <li>Email expéditeur: {app.config['MAIL_DEFAULT_SENDER']}</li>
                    <li>Destinataire: {current_user.email}</li>
                </ul>
                <p>Si vous recevez cet email, le système de notification est configuré correctement !</p>
            </div>
            <div style="background-color: #f1f1f1; padding: 10px; text-align: center; font-size: 12px; color: #666;">
                <p>Email de test généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}</p>
            </div>
        </body>
        </html>
        """

        msg.body = f"""
        Chantier Studio Manager - Email de test

        Bonjour {current_user.name},

        Ceci est un email de test pour vérifier que le système de notification fonctionne correctement.

        Configuration actuelle:
        - Serveur: {app.config['MAIL_SERVER']}:{app.config['MAIL_PORT']}
        - Email expéditeur: {app.config['MAIL_DEFAULT_SENDER']}
        - Destinataire: {current_user.email}

        Si vous recevez cet email, le système de notification est configuré correctement !

        ---
        Email de test généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}
        """

        mail.send(msg)

        return jsonify({
            'success': True,
            'message': f'Email de test envoyé à {current_user.email}'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    print("🌐 Démarrage du serveur web avec collaboration temps réel...")
    print("📍 URL: http://localhost:5001")
    print("🔌 WebSocket activé (SocketIO)")
    socketio.run(app, debug=True, host='0.0.0.0', port=5001)
