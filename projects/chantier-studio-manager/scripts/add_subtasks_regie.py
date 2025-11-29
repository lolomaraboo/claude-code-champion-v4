"""
Script pour ajouter les sous-tâches pour le déplacement de la régie
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Ajouter le répertoire parent au path
sys.path.insert(0, str(Path(__file__).parent))

from database import get_db
from models import Task

def add_regie_subtasks():
    """Ajouter les sous-tâches pour le déplacement de la régie"""
    db = get_db()

    with next(db.get_session()) as session:
        # Trouver la tâche "Déplacer la régie"
        parent_task = session.query(Task).filter(
            Task.title.like('%Déplacer la régie%')
        ).first()

        if not parent_task:
            print("❌ Tâche 'Déplacer la régie' introuvable !")
            return

        print(f"✅ Tâche parent trouvée: {parent_task.title} (ID: {parent_task.id})")
        print(f"   🕐 {parent_task.start_date.strftime('%H:%M')} - {parent_task.end_date.strftime('%H:%M')}\n")

        # Date de demain
        tomorrow = datetime.now() + timedelta(days=1)
        start_time = tomorrow.replace(hour=11, minute=0, second=0, microsecond=0)

        # Sous-tâches détaillées (durée totale: 3h)
        subtasks = [
            {
                'title': 'Débrancher tous les câbles et repérer',
                'description': 'Étiqueter et débrancher tous les câbles audio, MIDI, alimentation',
                'start_date': start_time,
                'end_date': start_time.replace(hour=11, minute=30),
                'estimated_duration_days': 1,
                'priority': 1
            },
            {
                'title': 'Démonter les racks et étagères',
                'description': 'Démonter les racks 19" et les étagères de stockage matériel',
                'start_date': start_time.replace(hour=11, minute=30),
                'end_date': start_time.replace(hour=12, minute=0),
                'estimated_duration_days': 1,
                'priority': 2
            },
            {
                'title': 'Déplacer le mobilier et équipement',
                'description': 'Déplacer le bureau, les écrans, les enceintes de monitoring',
                'start_date': start_time.replace(hour=12, minute=0),
                'end_date': start_time.replace(hour=12, minute=45),
                'estimated_duration_days': 1,
                'priority': 1
            },
            {
                'title': 'Installer dans le nouvel emplacement',
                'description': 'Repositionner les meubles et racks selon le nouveau plan',
                'start_date': start_time.replace(hour=12, minute=45),
                'end_date': start_time.replace(hour=13, minute=15),
                'estimated_duration_days': 1,
                'priority': 2
            },
            {
                'title': 'Rebrancher et vérifier le câblage',
                'description': 'Rebrancher tous les câbles selon les étiquettes et vérifier',
                'start_date': start_time.replace(hour=13, minute=15),
                'end_date': start_time.replace(hour=13, minute=45),
                'estimated_duration_days': 1,
                'priority': 1
            },
            {
                'title': 'Tester le matériel et le signal audio',
                'description': 'Tester chaque équipement, vérifier le routage audio et MIDI',
                'start_date': start_time.replace(hour=13, minute=45),
                'end_date': start_time.replace(hour=14, minute=0),
                'estimated_duration_days': 1,
                'priority': 1
            }
        ]

        print(f"📋 Ajout de {len(subtasks)} sous-tâches:\n")

        for idx, subtask_data in enumerate(subtasks, 1):
            task = Task(
                title=subtask_data['title'],
                description=subtask_data['description'],
                phase=parent_task.phase,
                status='TODO',
                priority=subtask_data['priority'],
                start_date=subtask_data['start_date'],
                end_date=subtask_data['end_date'],
                estimated_duration_days=subtask_data['estimated_duration_days'],
                parent_task_id=parent_task.id,
                display_order=idx
            )
            session.add(task)

            priority_icon = "🔴" if subtask_data['priority'] == 1 else "🟡"
            print(f"{idx}. {priority_icon} {subtask_data['title']}")
            print(f"   🕐 {subtask_data['start_date'].strftime('%H:%M')} - {subtask_data['end_date'].strftime('%H:%M')}")
            print(f"   📝 {subtask_data['description']}")
            print()

        session.commit()

    print("🎉 Toutes les sous-tâches ont été ajoutées !")
    print("\n💡 Astuce: Dans le Planning > Liste, vous verrez les sous-tâches indentées sous la tâche parent")
    print("💡 Dans le Calendrier, toutes les sous-tâches seront visibles individuellement")

if __name__ == '__main__':
    add_regie_subtasks()
