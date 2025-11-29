"""
Script pour ajouter les tâches de demain
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Ajouter le répertoire parent au path
sys.path.insert(0, str(Path(__file__).parent))

from database import get_db
from models import Task

def add_tomorrow_tasks():
    """Ajouter les tâches pour demain"""
    db = get_db()

    # Date de demain
    tomorrow = datetime.now() + timedelta(days=1)
    tomorrow_start = tomorrow.replace(hour=9, minute=0, second=0, microsecond=0)

    # Liste des tâches à ajouter
    tasks_to_add = [
        {
            'title': 'Ranger petite cabine',
            'description': 'Organisation et rangement de la petite cabine d\'enregistrement',
            'phase': 'Aménagement',
            'priority': 2,
            'start_date': tomorrow_start,
            'end_date': tomorrow_start.replace(hour=11, minute=0),
            'estimated_duration_days': 1
        },
        {
            'title': 'Déplacer la régie',
            'description': 'Déplacement et réorganisation de la régie',
            'phase': 'Aménagement',
            'priority': 1,  # Haute priorité
            'start_date': tomorrow_start.replace(hour=11, minute=0),
            'end_date': tomorrow_start.replace(hour=14, minute=0),
            'estimated_duration_days': 1
        },
        {
            'title': 'Descendre le bois de la mezzanine',
            'description': 'Descente du bois stocké sur la mezzanine',
            'phase': 'Aménagement',
            'priority': 2,
            'start_date': tomorrow_start.replace(hour=14, minute=0),
            'end_date': tomorrow_start.replace(hour=16, minute=0),
            'estimated_duration_days': 1
        }
    ]

    print(f"📅 Ajout de {len(tasks_to_add)} tâches pour demain ({tomorrow.strftime('%d/%m/%Y')})\n")

    with next(db.get_session()) as session:
        for task_data in tasks_to_add:
            task = Task(**task_data)
            session.add(task)
            print(f"✅ Ajoutée: {task_data['title']}")
            print(f"   🕐 {task_data['start_date'].strftime('%H:%M')} - {task_data['end_date'].strftime('%H:%M')}")
            print(f"   📍 Phase: {task_data['phase']}")
            print()

        session.commit()

    print("🎉 Toutes les tâches ont été ajoutées !")
    print("\n💡 Conseil: Connectez-vous à http://localhost:5001 pour voir les tâches dans le Planning")

if __name__ == '__main__':
    add_tomorrow_tasks()
