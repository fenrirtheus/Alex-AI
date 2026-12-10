const $ = (id) => document.getElementById(id);
let providers = {};
let selectedCharacter = localStorage.getItem("alex-character") || "male";
let conversation = [];
const defaults = {openai:"gpt-4o-mini",gemini:"gemini-2.5-flash",anthropic:"claude-sonnet-4-5"};

function setCharacter(which){
  selectedCharacter = which;
  localStorage.setItem("alex-character", which);
  const male = which === "male";
  const src = male ? "/static/assets/alex-male.png" : "/static/assets/alex-female.png";
  $("home-character").src = src;
  $("side-character").src = src;
  $("chat-avatar").textContent = male ? "A" : "♡";
  $("companion-name").textContent = male ? "Alex" : "Aria";
  $("companion-description").textContent = male ? "Thoughtful · Curious · Loyal" : "Warm · Perceptive · Creative";
}
function openView(name){
  document.querySelectorAll(".view").forEach(v=>v.classList.toggle("active",v.id===`${name}-view`));
  document.querySelectorAll(".nav").forEach(b=>b.classList.toggle("active",b.dataset.view===name));
  $("page-name").textContent = name.charAt(0).toUpperCase()+name.slice(1);
  if(name==="library") loadHistory();
}
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>openView(b.dataset.view)));
document.querySelectorAll("[data-open]").forEach(b=>b.addEventListener("click",()=>openView(b.dataset.open)));
document.querySelectorAll(".choose-character").forEach(b=>b.addEventListener("click",()=>{setCharacter(b.dataset.character);openView("chat")}));
setCharacter(selectedCharacter);

function addMessage(role, content){
  const wrap=document.createElement("div");
  wrap.className=`message ${role}`;
  const name=document.createElement("div"); name.className="message-name"; name.textContent=role==="assistant"?(selectedCharacter==="male"?"Alex":"Aria"):"You";
  const bubble=document.createElement("div"); bubble.className="bubble"; bubble.textContent=content;
  wrap.append(name,bubble); $("messages").appendChild(wrap); $("messages").scrollTop=$("messages").scrollHeight;
}
function currentProvider(){return $("provider").value}
function currentModel(){const p=currentProvider();return providers[p]?.model || defaults[p]}
function updateProviderStatus(){
  const p=currentProvider(), info=providers[p];
  $("provider-status").textContent=info?.ready?`${p.toUpperCase()} connected · ${info.model}`:`${p.toUpperCase()} key not configured · Add it in .env`;
  $("provider-status").style.color=info?.ready?"#a8e2c9":"#e6c18f";
}
$("provider").addEventListener("change",updateProviderStatus);

async function loadConfig(){
  try{
    const r=await fetch("/api/config"); const data=await r.json(); providers=data.providers||{};
    const list=$("connection-list"); list.innerHTML="";
    for(const [key,label] of [["openai","OpenAI · GPT"],["gemini","Google · Gemini"],["anthropic","Anthropic · Claude"]]){
      const row=document.createElement("div");row.className="connection";
      const left=document.createElement("span");left.textContent=label;
      const right=document.createElement("span");right.textContent=providers[key]?.ready?"Connected":"Key needed";if(!providers[key]?.ready)right.className="missing";
      row.append(left,right);list.append(row);
    }
    const first=Object.keys(providers).find(k=>providers[k].ready);
    if(first)$("provider").value=first;
    updateProviderStatus();
  }catch(e){$("provider-status").textContent="Can't reach local server."}
}
async function sendChat(text){
  const clean=text.trim(); if(!clean)return;
  addMessage("user",clean); conversation.push({role:"user",content:clean});
  $("typing").hidden=false;$("send-button").disabled=true;
  try{
    const response=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({provider:currentProvider(),model:currentModel(),messages:conversation.slice(-30)})});
    const data=await response.json();
    if(!response.ok)throw new Error(data.detail||"The AI request failed.");
    addMessage("assistant",data.reply);conversation.push({role:"assistant",content:data.reply});
  }catch(err){addMessage("assistant",`I couldn't reach the AI model: ${err.message}\n\nCheck your API key, model name and internet connection, then try again.`)}
  finally{$("typing").hidden=true;$("send-button").disabled=false;$("message-input").focus()}
}
$("chat-form").addEventListener("submit",e=>{e.preventDefault();const input=$("message-input");const value=input.value;input.value="";sendChat(value)});
$("message-input").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("chat-form").requestSubmit()}});
$("send-idea").addEventListener("click",()=>{const idea=$("idea-prompt").value.trim();if(!idea)return;openView("chat");$("message-input").value=`Help me develop this ${$("idea-type").value.toLowerCase()} idea:\n\n${idea}`;$("chat-form").requestSubmit()});
$("clear-idea").addEventListener("click",()=>$("idea-prompt").value="");

function applyTheme(theme){
  document.body.dataset.theme=theme;localStorage.setItem("alex-theme",theme);
  document.querySelectorAll(".theme-choice").forEach(b=>b.classList.toggle("selected",b.dataset.theme===theme));
}
document.querySelectorAll(".theme-choice").forEach(b=>b.addEventListener("click",()=>applyTheme(b.dataset.theme)));
$("theme-toggle").addEventListener("click",()=>applyTheme(document.body.dataset.theme==="night"?"moon":"night"));
applyTheme(localStorage.getItem("alex-theme")||"moon");

async function loadHistory(){
  const target=$("history-list");target.innerHTML="<p class='subtle-note'>Loading…</p>";
  try{
    const r=await fetch("/api/history");const data=await r.json();target.innerHTML="";
    if(!data.messages.length){target.innerHTML="<p class='subtle-note'>No saved conversation yet. Start chatting and your messages will appear here.</p>";return}
    data.messages.slice(-40).reverse().forEach(m=>{
      const row=document.createElement("div");row.className="history-item";
      const title=document.createElement("b");title.textContent=`${m.role==="assistant"?"Alex":"You"} · ${m.provider.toUpperCase()}`;
      const p=document.createElement("p");p.textContent=m.content;
      row.append(title,p);target.append(row);
    });
  }catch(e){target.textContent="Couldn't load local history."}
}
async function restoreConversation(){
  try{
    const r=await fetch("/api/history"); const data=await r.json();
    conversation=(data.messages||[]).map(m=>({role:m.role,content:m.content}));
    const saved=conversation.slice(-24);
    if(saved.length){
      $("messages").innerHTML="";
      saved.forEach(m=>addMessage(m.role,m.content));
    }
  }catch(e){ /* Chat still works for a fresh session. */ }
}
loadConfig();
restoreConversation();
