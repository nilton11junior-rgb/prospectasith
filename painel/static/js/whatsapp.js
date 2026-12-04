// Prospecta: login e WhatsApp interno. Scripts clássicos: compartilham o escopo global, a ordem importa.
// ═════════════ LOGIN ═════════════
let loginAberto = false;
async function mostraLogin(){
  if(loginAberto) return; loginAberto = true;
  let st = {configurado:true}; try{ st = await (await fetch("/api/auth/estado")).json(); }catch{}
  const criar = !st.configurado;
  $("#lgSub").textContent = criar ? "Crie a senha de acesso ao painel" : "Entre para continuar";
  $("#lgS2").style.display = criar ? "" : "none";
  $("#lgB").textContent = criar ? "Criar senha e entrar" : "Entrar";
  $("#lgH").textContent = criar ? "Mínimo de 6 caracteres. Ela protege seus leads e o WhatsApp, inclusive no acesso pelo celular." : "";
  $("#login").classList.add("on"); $("#lgS").focus();
  $("#lgF").onsubmit = async e => { e.preventDefault();
    const senha = $("#lgS").value;
    if(criar && senha !== $("#lgS2").value) return $("#lgH").textContent = "As senhas não são iguais.";
    const r = await fetch(criar?"/api/auth/criar":"/api/auth/entrar",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({senha})});
    const j = await r.json().catch(()=>({}));
    if(!r.ok) return $("#lgH").textContent = j.erro || "Não deu certo.";
    location.reload(); };
}
async function sair(){ await fetch("/api/auth/sair",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"}); location.reload(); }

// ═════════════ WHATSAPP ═════════════
// Os fios não aparecem mais no painel. O envio continua em /api/wa/enviar e o registro fica na ficha do lead.
const SEG_NOME = {reputacao:"Nota baixa no Google", sem_presenca:"Sem site e sem Instagram", so_instagram:"Só Instagram", site_sem_instagram:"Site sem Instagram", site_e_instagram:"Site e Instagram"};
async function carregaConversas(){ try{ S.conversas = await api("/api/conversas"); S.naoLidas = S.conversas.reduce((a,c)=>a+(c.nao_lidas||0),0); }catch{} }
VIEWS.whatsapp = () => { location.replace("#/funil"); };

