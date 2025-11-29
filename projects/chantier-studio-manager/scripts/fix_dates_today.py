"""
Script pour corriger les dates des tâches - mettre aujourd'hui au lieu de demain
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Ajouter le répertoire parent au path
sys.path.insert(0, str(Path(__file__).parent))

from database import get_db
from models import Task

def fix_tasks_to_today():
    """Corriger les dates pour aujourd'hui"""
    db = get_db()

    # Date d'aujourd'hui
    today = datetime.now()
    tomorrow = today + timedelta(days=1)

    with next(db.get_session()) as session:
        # Trouver toutes les tâches de demain (25 novembre)
        tasks = session.query(Task).filter(
            Task.start_date >= tomorrow.replace(hour=0, minute=0, second=0),
            Task.start_date < tomorrow.replace(hour=23, minute=59, second=59)
        ).all()

        if not tasks:
            print("❌ Aucune tâche trouvée pour demain")
            return

        print(f"📅 Correction de {len(tasks)} tâches du 25/11 → 24/11\n")

        for task in tasks:
            old_start = task.start_date
            old_end = task.end_date

            # Décaler d'un jour en arrière
            task.start_date = old_start - timedelta(days=1)
            if old_end:
                task.end_date = old_end - timedelta(days=1)

            print(f"✅ {task.title}")
            print(f"   Avant: {old_start.strftime('%d/%m/%Y %H:%M')} - {old_end.strftime('%H:%M')}")
            print(f"   Après: {task.start_date.strftime('%d/%m/%Y %H:%M')} - {task.end_date.strftime('%H:%M')}")
            print()

        session.commit()

    print(f"🎉 Toutes les tâches ont été déplacées au 24/11 (aujourd'hui) !")
    print("\n💡 Rafraîchissez la page du Planning pour voir les changements")

if __name__ == '__main__':
    fix_tasks_to_today()
