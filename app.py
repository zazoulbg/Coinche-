import os, random, string
from flask import Flask, render_template, request
from flask_socketio import SocketIO, join_room, emit

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-me-for-production")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# State is kept in memory: suitable for a first hosted version, not multi-instance hosting.
rooms = {}
SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["7", "8", "9", "10", "Valet", "Dame", "Roi", "As"]
CARD_POINTS = {
    "7": 0, "8": 0, "9": 0, "10": 10,
    "Valet": 2, "Dame": 3, "Roi": 4, "As": 11
}
TRUMP_POINTS = {"7": 0, "8": 0, "9": 14, "10": 10, "Valet": 20,
                "Dame": 3, "Roi": 4, "As": 11}

def new_deck():
    deck = [{"suit": s, "rank": r, "id": f"{r}-{s}"} for s in SUITS for r in RANKS]
    random.shuffle(deck)
    return deck

def room_public(code):
    room = rooms[code]
    return {
        "code": code,
        "players": [{"seat": i, "name": p["name"] if p else None,
                     "connected": bool(p and p.get("sid"))} for i, p in enumerate(room["players"])],
        "phase": room["phase"],
        "dealer": room["dealer"],
        "turn": room["turn"],
        "trump": room.get("trump"),
        "contract": room.get("contract"),
        "bidder": room.get("bidder"),
        "team_scores": room["team_scores"],
        "trick": room["trick"],
        "trick_no": room["trick_no"],
        "message": room.get("message", "")
    }

def send_state(code):
    room = rooms[code]
    emit("state", room_public(code), to=code)
    for i, p in enumerate(room["players"]):
        if p and p.get("sid"):
            emit("hand", {"cards": p["hand"]}, to=p["sid"])

def make_room(name, sid):
    code = ''.join(random.choices(string.digits, k=4))
    while code in rooms:
        code = ''.join(random.choices(string.digits, k=4))
    rooms[code] = {
        "players": [{"name": name[:18], "sid": sid, "hand": []}, None, None, None],
        "phase": "waiting", "dealer": 0, "turn": 0, "trump": None,
        "contract": None, "bidder": None, "team_scores": [0, 0],
        "trick": [], "trick_no": 0, "bids": [], "message": "En attente des joueurs."
    }
    return code

@app.route("/")
def index():
    return render_template("index.html")

@socketio.on("create_room")
def create_room(data):
    code = make_room(data.get("name", "Joueur"), request.sid)
    join_room(code)
    emit("joined", {"code": code, "seat": 0})
    send_state(code)

@socketio.on("join_room")
def join_game(data):
    code = str(data.get("code", "")).strip()
    name = str(data.get("name", "Joueur")).strip() or "Joueur"
    room = rooms.get(code)
    if not room:
        emit("error_msg", {"message": "Code de partie introuvable."})
        return
    seat = next((i for i, p in enumerate(room["players"]) if p is None), None)
    if seat is None:
        # Reconnect by same name if possible
        seat = next((i for i, p in enumerate(room["players"]) if p and p["name"] == name and not p.get("sid")), None)
    if seat is None:
        emit("error_msg", {"message": "Cette partie est déjà complète."})
        return
    if room["players"][seat] is None:
        room["players"][seat] = {"name": name[:18], "sid": request.sid, "hand": []}
    else:
        room["players"][seat]["sid"] = request.sid
    join_room(code)
    emit("joined", {"code": code, "seat": seat})
    send_state(code)
    if all(room["players"]):
        room["message"] = "Les 4 joueurs sont là. Le donneur peut distribuer."
        send_state(code)

@socketio.on("disconnect")
def disconnect():
    for code, room in rooms.items():
        for p in room["players"]:
            if p and p.get("sid") == request.sid:
                p["sid"] = None
                room["message"] = f"{p['name']} s'est déconnecté."
                send_state(code)
                return

@socketio.on("start_game")
def start_game(data):
    code = data.get("code")
    room = rooms.get(code)
    if not room or not all(room["players"]):
        emit("error_msg", {"message": "Il faut 4 joueurs pour commencer."})
        return
    if room["players"][0]["sid"] != request.sid:
        emit("error_msg", {"message": "Seul le créateur peut lancer la partie."})
        return
    deck = new_deck()
    for i in range(4):
        room["players"][i]["hand"] = sorted(deck[i*8:(i+1)*8], key=lambda c: (SUITS.index(c["suit"]), RANKS.index(c["rank"])))
    room["phase"] = "bidding"
    room["dealer"] = 0
    room["turn"] = 1
    room["bids"] = []
    room["trick"] = []
    room["trick_no"] = 0
    room["contract"] = None
    room["bidder"] = None
    room["trump"] = None
    room["team_scores"] = [0, 0]
    room["message"] = "À vous les enchères !"
    send_state(code)

@socketio.on("bid")
def bid(data):
    code = data.get("code"); room = rooms.get(code)
    if not room or room["phase"] != "bidding": return
    seat = next((i for i,p in enumerate(room["players"]) if p and p.get("sid")==request.sid), None)
    if seat != room["turn"]: return
    value = data.get("value")
    if value == "pass":
        room["bids"].append({"seat": seat, "value": "pass"})
    else:
        try: points = int(value)
        except: return
        if points < 80 or points >  cap_points() or points % 10: return
        previous = [int(b["value"]) for b in room["bids"] if b["value"] != "pass"]
        if previous and points <= max(previous): return
        room["bids"].append({"seat": seat, "value": points})
        room["contract"] = points
        room["bidder"] = seat
    if len(room["bids"]) >= 4 and all(b["value"] == "pass" for b in room["bids"]):
        room["bids"] = []
        room["turn"] = (room["dealer"] + 1) % 4
        room["message"] = "Tout le monde a passé : nouvelles enchères."
    elif room["contract"] and len(room["bids"]) >= 4 and all(b["value"] == "pass" for b in room["bids"][-3:]):
        room["phase"] = "trump"
        room["turn"] = room["bidder"]
        room["message"] = "Le preneur choisit l'atout."
    else:
        room["turn"] = (seat + 1) % 4
    send_state(code)

def cap_points():
    return 250

@socketio.on("choose_trump")
def choose_trump(data):
    code = data.get("code"); room = rooms.get(code)
    if not room or room["phase"] != "trump": return
    seat = next((i for i,p in enumerate(room["players"]) if p and p.get("sid")==request.sid), None)
    if seat != room["turn"]: return
    if data.get("suit") not in SUITS: return
    room["trump"] = data["suit"]
    room["phase"] = "playing"
    room["turn"] = (room["dealer"] + 1) % 4
    room["message"] = f"Atout : {room['trump']}. À jouer !"
    send_state(code)

def card_strength(card, trump, lead):
    if card["suit"] == trump:
        return 100 + ({"Valet":8,"9":7,"As":6,"10":5,"Roi":4,"Dame":3,"8":2,"7":1}[card["rank"]])
    if card["suit"] == lead:
        return 50 + ({"As":8,"10":7,"Roi":6,"Dame":5,"Valet":4,"9":3,"8":2,"7":1}[card["rank"]])
    return 0

def card_points(card, trump):
    return (TRUMP_POINTS if card["suit"] == trump else CARD_POINTS)[card["rank"]]

@socketio.on("play_card")
def play_card(data):
    code = data.get("code"); room = rooms.get(code)
    if not room or room["phase"] != "playing": return
    seat = next((i for i,p in enumerate(room["players"]) if p and p.get("sid")==request.sid), None)
    if seat != room["turn"]: return
    card_id = data.get("card_id")
    hand = room["players"][seat]["hand"]
    card = next((c for c in hand if c["id"] == card_id), None)
    if not card: return
    if room["trick"]:
        lead = room["trick"][0]["card"]["suit"]
        if any(c["suit"] == lead for c in hand) and card["suit"] != lead:
            emit("error_msg", {"message": "Vous devez fournir la couleur demandée."})
            return
    hand.remove(card)
    room["trick"].append({"seat": seat, "card": card})
    if len(room["trick"]) < 4:
        room["turn"] = (seat + 1) % 4
    else:
        lead = room["trick"][0]["card"]["suit"]
        winner = max(room["trick"], key=lambda x: card_strength(x["card"], room["trump"], lead))
        pts = sum(card_points(x["card"], room["trump"]) for x in room["trick"])
        room["team_scores"][winner["seat"] % 2] += pts
        room["turn"] = winner["seat"]
        room["message"] = f"{room['players'][winner['seat']]['name']} remporte le pli ({pts} points)."
        room["trick_no"] += 1
        room["trick"] = []
        if room["trick_no"] == 8:
            room["phase"] = "finished"
            room["message"] += " Fin de la manche."
    send_state(code)

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
