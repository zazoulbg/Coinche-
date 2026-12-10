const socket=io();let code=null,seat=null,hand=[],state=null;
const $=id=>document.getElementById(id);
function showError(s){$("error").textContent=s}
$("create").onclick=()=>socket.emit("create_room",{name:$("name").value||"Joueur"});
$("join").onclick=()=>socket.emit("join_room",{name:$("name").value||"Joueur",code:$("code").value});
socket.on("joined",d=>{code=d.code;seat=d.seat;$("lobby").classList.add("hidden");$("game").classList.remove("hidden");$("roomTag").textContent="Partie "+code;});
socket.on("error_msg",d=>showError(d.message));
socket.on("hand",d=>{hand=d.cards;renderHand()});
socket.on("state",d=>{state=d;render()});
function render(){
 if(!state)return;
 $("phase").textContent=({waiting:"Salon",bidding:"Enchères",trump:"Choix de l'atout",playing:"Jeu des plis",finished:"Manche terminée"})[state.phase];
 $("scores").textContent=`Équipe A ${state.team_scores[0]} — ${state.team_scores[1]} Équipe B`;
 $("status").textContent=state.message;
 $("contract").textContent=state.contract?`Contrat : ${state.contract} points ${state.trump||""}`:"";
 const ids=["p0","p1","p2","p3"];
 ids.forEach((id,i)=>{const p=state.players[i];$(id).textContent=(i===seat?"Vous":(p.name||["Sud","Ouest","Nord","Est"][i]))+(p.connected?"":" · hors ligne")+(state.turn===i?" ◀":"");});
 $("trick").innerHTML=state.trick.map(x=>`<div class="played ${["♥","♦"].includes(x.card.suit)?"red":""}">${x.card.rank}<br>${x.card.suit}</div>`).join("");
 renderControls();
}
function renderControls(){
 const c=$("controls");c.innerHTML="";
 const btn=(txt,fn)=>{let b=document.createElement("button");b.textContent=txt;b.onclick=fn;c.appendChild(b)};
 if(state.phase==="waiting"&&seat===0){btn("Distribuer et commencer",()=>socket.emit("start_game",{code}))}
 if(state.phase==="bidding"&&state.turn===seat){
  [80,90,100,110,120,130,140,150,160,170,180,190,200].forEach(v=>btn(String(v),()=>socket.emit("bid",{code,value:v})));
  btn("Passer",()=>socket.emit("bid",{code,value:"pass"}));
 }
 if(state.phase==="trump"&&state.turn===seat)["♠","♥","♦","♣"].forEach(s=>btn("Atout "+s,()=>socket.emit("choose_trump",{code,suit:s})));
 if(state.phase==="finished"&&seat===0)btn("Nouvelle manche",()=>socket.emit("start_game",{code}));
}
function renderHand(){
 $("hand").innerHTML="";
 hand.forEach(card=>{
  const b=document.createElement("button");b.className="card "+(["♥","♦"].includes(card.suit)?"red":"");
  b.innerHTML=`<span>${card.rank}</span><small>${card.suit}</small>`;
  b.onclick=()=>{if(state&&state.phase==="playing"&&state.turn===seat)socket.emit("play_card",{code,card_id:card.id})};
  $("hand").appendChild(b);
 });
}
