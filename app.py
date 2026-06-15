import random
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config['SECRET_KEY'] = 'game_secret_key_123'
socketio = SocketIO(app, cors_allowed_origins="*")

players = {}
player_roles = {}  # SID -> 'p1' ya 'p2'

game_state = {
    "secret_number": random.randint(1, 50),
    "p1_hp": 100,
    "p2_hp": 100
}

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    player_id = request.sid
    if len(players) < 2:
        players[player_id] = True
        role = 'p1' if len(players) == 1 else 'p2'
        player_roles[player_id] = role
        
        if len(players) == 2:
            game_state["p1_hp"] = 100
            game_state["p2_hp"] = 100
            game_state["secret_number"] = random.randint(1, 50)
            print(f"🎯 Secret Number Generated: {game_state['secret_number']}")
            
        emit('update_players', {'count': len(players)}, broadcast=True)
        emit('assign_role', {'your_role': role})
    else:
        emit('room_full', {'message': 'Room pehle se full hai!'}, room=player_id)

@socketio.on('disconnect')
def handle_disconnect():
    player_id = request.sid
    if player_id in players:
        del players[player_id]
        if player_id in player_roles:
            del player_roles[player_id]
        emit('update_players', {'count': len(players)}, broadcast=True)

@socketio.on('make_guess')
def handle_guess(data):
    player_id = request.sid
    if player_id not in player_roles:
        return
        
    role = player_roles[player_id]
    guess = int(data['number'])
    secret = game_state['secret_number']
    feedback = ""
    
    if game_state['p1_hp'] <= 0 or game_state['p2_hp'] <= 0:
        return

    # Hit Logic
    if guess == secret:
        if role == 'p1':
            game_state['p2_hp'] = max(0, game_state['p2_hp'] - 30)
            feedback = f"🎯 SAMIT ne PERFECT HIT kiya! Princess Madam ko -30 HP damage!"
        else:
            game_state['p1_hp'] = max(0, game_state['p1_hp'] - 30)
            feedback = f"🎯 PRINCESS MADAM ne PERFECT HIT kiya! Samit ko -30 HP damage!"
        game_state['secret_number'] = random.randint(1, 50)
        
    elif abs(guess - secret) <= 5:
        if role == 'p1':
            game_state['p2_hp'] = max(0, game_state['p2_hp'] - 10)
            feedback = "💥 Close Hit by Samit! Princess Madam takes -10 HP!"
        else:
            game_state['p1_hp'] = max(0, game_state['p1_hp'] - 10)
            feedback = "💥 Close Hit by Princess Madam! Samit takes -10 HP!"
            
    else:
        hint = "Too High" if guess > secret else "Too Low"
        if role == 'p1':
            game_state['p1_hp'] = max(0, game_state['p1_hp'] - 5)
            feedback = f"❌ Samit ka guess {hint}! Recoil damage se khud ko -5 HP!"
        else:
            game_state['p2_hp'] = max(0, game_state['p2_hp'] - 5)
            feedback = f"❌ Princess Madam ka guess {hint}! Recoil damage se unhe -5 HP!"

    emit('battle_update', {
        'p1_hp': game_state['p1_hp'],
        'p2_hp': game_state['p2_hp'],
        'feedback': feedback,
        'game_over': (game_state['p1_hp'] <= 0 or game_state['p2_hp'] <= 0)
    }, broadcast=True)

@socketio.on('request_restart')
def handle_restart():
    game_state["p1_hp"] = 100
    game_state["p2_hp"] = 100
    game_state["secret_number"] = random.randint(1, 50)
    emit('game_restarted', {
        'p1_hp': game_state['p1_hp'],
        'p2_hp': game_state['p2_hp'],
        'feedback': "🔄 Naya Match Shuru Ho Gaya Hai! Pehla vaar karein!"
    }, broadcast=True)

# 💬 NAYA CODE: Live Chat Route
@socketio.on('send_msg')
def handle_msg(data):
    player_id = request.sid
    sender_role = player_roles.get(player_id, 'Unknown')
    name = "Samit" if sender_role == 'p1' else "Princess"
    
    # Message ko sabhi connected players tak broadcast karna
    emit('receive_msg', {'name': name, 'msg': data['msg']}, broadcast=True)

# 🥰 NAYA CODE: Live Emoji Reaction Route
@socketio.on('send_emoji')
def handle_emoji(data):
    player_id = request.sid
    sender_role = player_roles.get(player_id, 'Unknown')
    name = "Samit" if sender_role == 'p1' else "Princess"
    
    # Emoji broadcast karna live pop-up ke liye
    emit('receive_emoji', {'name': name, 'emoji': data['emoji']}, broadcast=True)

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)