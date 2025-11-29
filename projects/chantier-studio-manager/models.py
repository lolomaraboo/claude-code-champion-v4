"""
Modèles de base de données pour le Chantier Studio Manager
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, Enum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from werkzeug.security import generate_password_hash, check_password_hash
import enum

Base = declarative_base()


# ========== Module 1: Project Planner ==========

class TaskStatus(enum.Enum):
    """Statut des tâches"""
    TODO = "À faire"
    IN_PROGRESS = "En cours"
    BLOCKED = "Bloqué"
    COMPLETED = "Terminé"
    CANCELLED = "Annulé"


class Task(Base):
    """Tâche du planning"""
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True)
    phase = Column(String(100), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    status = Column(String(20), default="TODO")
    priority = Column(Integer, default=3)  # 1=haute, 5=basse
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    estimated_duration_days = Column(Integer)
    actual_duration_days = Column(Integer)
    dependencies = Column(Text)  # IDs des tâches dont celle-ci dépend (JSON)
    assigned_to = Column(String(100))
    parent_task_id = Column(Integer, nullable=True)  # Pour les sous-tâches
    display_order = Column(Integer, default=0)  # Pour le drag & drop
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    completed_at = Column(DateTime)

    # Relations
    budget_items = relationship("BudgetItem", back_populates="task")
    notes = relationship("JournalEntry", back_populates="task")


# ========== Module 2: Budget Manager ==========

class BudgetCategory(enum.Enum):
    """Catégories de budget"""
    MATERIALS = "Matériaux"
    LABOR = "Main d'œuvre"
    EQUIPMENT = "Équipement"
    PERMITS = "Permis et autorisations"
    CONTINGENCY = "Imprévus"
    OTHER = "Autre"


class BudgetItem(Base):
    """Ligne de budget"""
    __tablename__ = "budget_items"

    id = Column(Integer, primary_key=True)
    category = Column(String(50), nullable=False)
    subcategory = Column(String(100))
    description = Column(String(200), nullable=False)
    estimated_cost = Column(Float, nullable=False)
    actual_cost = Column(Float, default=0.0)
    paid = Column(Boolean, default=False)
    payment_date = Column(DateTime)
    supplier = Column(String(100))
    invoice_number = Column(String(50))
    notes = Column(Text)
    task_id = Column(Integer, ForeignKey("tasks.id"))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Relations
    task = relationship("Task", back_populates="budget_items")


# ========== Module 3: Materials Database ==========

class Material(Base):
    """Matériau ou équipement"""
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True)
    category = Column(String(100), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    brand = Column(String(100))
    model = Column(String(100))
    quantity_needed = Column(Float, nullable=False)
    unit = Column(String(20))  # m², unité, kg, etc.
    quantity_ordered = Column(Float, default=0.0)
    quantity_received = Column(Float, default=0.0)
    quantity_used = Column(Float, default=0.0)  # Quantité utilisée
    stock_current = Column(Float, default=0.0)  # Stock actuel
    stock_minimum = Column(Float, default=0.0)  # Stock minimum (alerte)
    unit_price = Column(Float)
    total_cost = Column(Float)
    supplier = Column(String(100))
    supplier_contact = Column(String(200))
    supplier_website = Column(String(200))
    order_date = Column(DateTime)
    delivery_date = Column(DateTime)
    delivered = Column(Boolean, default=False)
    specifications = Column(Text)  # Specs techniques (JSON)
    documentation_url = Column(String(300))
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# ========== Module 4: Checklist ==========

class ChecklistCategory(enum.Enum):
    """Catégories de checklist"""
    PERMITS = "Permis et autorisations"
    SAFETY = "Sécurité"
    ACOUSTIC = "Acoustique"
    ELECTRICAL = "Électricité"
    VENTILATION = "Ventilation"
    QUALITY = "Contrôle qualité"
    OTHER = "Autre"


class ChecklistItem(Base):
    """Item de checklist"""
    __tablename__ = "checklist_items"

    id = Column(Integer, primary_key=True)
    category = Column(String(50), nullable=False)
    phase = Column(String(100))
    title = Column(String(200), nullable=False)
    description = Column(Text)
    is_mandatory = Column(Boolean, default=True)
    is_completed = Column(Boolean, default=False)
    completed_date = Column(DateTime)
    completed_by = Column(String(100))
    verification_required = Column(Boolean, default=False)
    verified = Column(Boolean, default=False)
    verified_date = Column(DateTime)
    verified_by = Column(String(100))
    notes = Column(Text)
    documentation_path = Column(String(300))  # Chemin vers docs/certificats
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# ========== Module 5: Journal de Chantier ==========

class JournalEntry(Base):
    """Entrée dans le journal de chantier"""
    __tablename__ = "journal_entries"

    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False, default=datetime.now)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    entry_type = Column(String(50), default="NOTE")  # NOTE, ISSUE, SOLUTION, PROGRESS
    weather = Column(String(50))  # Conditions météo
    people_present = Column(Text)  # Liste des personnes présentes
    task_id = Column(Integer, ForeignKey("tasks.id"))
    photos = Column(Text)  # Liste des chemins de photos (JSON)
    attachments = Column(Text)  # Liste des pièces jointes (JSON)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Relations
    task = relationship("Task", back_populates="notes")


# ========== Configuration Globale ==========

class ProjectConfig(Base):
    """Configuration du projet de chantier"""
    __tablename__ = "project_config"

    id = Column(Integer, primary_key=True)
    project_name = Column(String(200), nullable=False)
    project_description = Column(Text)
    start_date = Column(DateTime)
    target_end_date = Column(DateTime)
    actual_end_date = Column(DateTime)
    location = Column(String(300))
    total_budget = Column(Float)
    project_manager = Column(String(100))
    architect = Column(String(100))
    contractor = Column(String(100))
    status = Column(String(50), default="PLANNING")  # PLANNING, IN_PROGRESS, COMPLETED
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# ========== Gestion des Utilisateurs et Authentification ==========

class UserRole(enum.Enum):
    """Rôles des utilisateurs"""
    ADMIN = "Administrateur"
    CHEF = "Chef de chantier"
    OUVRIER = "Ouvrier"
    FOURNISSEUR = "Fournisseur"


class User(Base):
    """Utilisateur du système (compatible Flask-Login)"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(100), nullable=False)
    phone = Column(String(20))
    role = Column(String(20), default="OUVRIER")  # ADMIN, CHEF, OUVRIER, FOURNISSEUR
    is_active = Column(Boolean, default=True)
    avatar_url = Column(String(300))  # URL de la photo de profil
    last_login = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def set_password(self, password: str):
        """Hash et stocke le mot de passe"""
        # Utiliser pbkdf2:sha256 pour compatibilité avec toutes les versions Python
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password: str) -> bool:
        """Vérifie si le mot de passe est correct"""
        return check_password_hash(self.password_hash, password)

    def has_permission(self, action: str) -> bool:
        """Vérifie si l'utilisateur a la permission pour une action"""
        permissions = {
            "ADMIN": ["read", "write", "delete", "manage_users", "manage_config"],
            "CHEF": ["read", "write", "delete"],
            "OUVRIER": ["read", "write"],
            "FOURNISSEUR": ["read"]
        }
        return action in permissions.get(self.role, [])

    # Flask-Login interface methods
    @property
    def is_authenticated(self) -> bool:
        """Toujours True pour les utilisateurs authentifiés"""
        return True

    @property
    def is_anonymous(self) -> bool:
        """Toujours False pour les utilisateurs réels"""
        return False

    def get_id(self) -> str:
        """Retourne l'ID utilisateur comme string (requis par Flask-Login)"""
        return str(self.id)
