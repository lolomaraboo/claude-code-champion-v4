#!/usr/bin/env python3
"""
Script de test pour la collaboration en temps réel
Simule plusieurs utilisateurs connectés simultanément
"""
import socketio
import time
from threading import Thread

# Créer des clients Socket.IO
def create_client(username, delay=0):
    """Créer un client et se connecter au serveur"""
    sio = socketio.Client()

    @sio.event
    def connect():
        print(f"✅ {username} connecté")

    @sio.event
    def disconnect():
        print(f"👋 {username} déconnecté")

    @sio.on('user_joined')
    def on_user_joined(data):
        print(f"   {username} voit: {data['user']['username']} a rejoint (Total: {data['total_users']})")

    @sio.on('user_left')
    def on_user_left(data):
        print(f"   {username} voit: {data['user']['username']} est parti (Total: {data['total_users']})")

    @sio.on('users_list')
    def on_users_list(data):
        print(f"   {username} voit {data['total']} utilisateur(s) en ligne")

    @sio.on('task_changed')
    def on_task_changed(data):
        print(f"   {username} voit: Tâche modifiée par {data['updated_by']}")

    @sio.on('budget_changed')
    def on_budget_changed(data):
        print(f"   {username} voit: Budget modifié par {data['updated_by']}")

    @sio.on('checklist_changed')
    def on_checklist_changed(data):
        print(f"   {username} voit: Checklist modifiée par {data['updated_by']}")

    time.sleep(delay)

    try:
        # Se connecter avec un username personnalisé
        sio.connect('http://localhost:5001', auth={'username': username})
        return sio
    except Exception as e:
        print(f"❌ Erreur connexion {username}: {e}")
        return None


def test_realtime_collaboration():
    """Test de collaboration temps réel avec 3 utilisateurs"""
    print("🧪 Test de collaboration en temps réel\n")
    print("=" * 60)

    # Créer 3 utilisateurs
    print("\n1️⃣ Connexion de 3 utilisateurs...")
    print("-" * 60)

    alice = create_client("Alice", delay=0)
    time.sleep(1)

    bob = create_client("Bob", delay=0)
    time.sleep(1)

    charlie = create_client("Charlie", delay=0)
    time.sleep(2)

    # Alice modifie une tâche
    print("\n2️⃣ Alice modifie une tâche...")
    print("-" * 60)
    if alice:
        alice.emit('task_updated', {
            'id': 1,
            'title': 'Nouvelle tâche',
            'status': 'IN_PROGRESS'
        })
        time.sleep(2)

    # Bob met à jour le budget
    print("\n3️⃣ Bob met à jour le budget...")
    print("-" * 60)
    if bob:
        bob.emit('budget_updated', {
            'id': 1,
            'category': 'Matériaux',
            'amount': 5000
        })
        time.sleep(2)

    # Charlie complète un item de checklist
    print("\n4️⃣ Charlie complète un item de checklist...")
    print("-" * 60)
    if charlie:
        charlie.emit('checklist_updated', {
            'id': 1,
            'title': 'Item complété',
            'is_completed': True
        })
        time.sleep(2)

    # Bob se déconnecte
    print("\n5️⃣ Bob se déconnecte...")
    print("-" * 60)
    if bob:
        bob.disconnect()
        time.sleep(2)

    # Alice demande une synchronisation
    print("\n6️⃣ Alice demande une synchronisation...")
    print("-" * 60)
    if alice:

        @alice.on('sync_data')
        def on_sync(data):
            print(f"   Alice reçoit sync: {len(data.get('tasks', []))} tâches")

        alice.emit('request_sync')
        time.sleep(2)

    # Déconnexion finale
    print("\n7️⃣ Déconnexion finale...")
    print("-" * 60)
    if alice:
        alice.disconnect()
    if charlie:
        charlie.disconnect()

    time.sleep(1)

    print("\n" + "=" * 60)
    print("✅ Test terminé !")
    print("\n💡 Vérifiez les logs du serveur pour voir les événements")


if __name__ == '__main__':
    test_realtime_collaboration()
