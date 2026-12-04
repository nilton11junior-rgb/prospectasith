// Prospecta: status, atualização automática e inicialização (carrega por último). Scripts clássicos: compartilham o escopo global, a ordem importa.
// ═════════════ status + atualização automática ═════════════
async function status(){
  try{ const s=await api("/api/status");
    $("#runtimeMode").hidden=!s.automacoes_pausadas;
    $("#dot").className="dot "+(s.motor?"ok":"off");
    $("#motorTxt").textContent = s.motor?"Motor ligado":"Motor desligado";
    $("#motorSub").textContent = s.motor?"Roda no seu computador":"Reabra a Prospecta SITH.IA";
  }catch{ $("#dot").className="dot off"; $("#motorTxt").textContent="Painel desconectado"; $("#motorSub").textContent="Reabra a Prospecta SITH.IA"; }
}
async function tick(){
  if(document.hidden) return;
  const concluiu = await carregaBuscas();
  if(concluiu){ await carregaLeads(); toast("Busca concluída! Leads novos na base."); }
  renderNav();
  if(leadAberto) return; // não mexe na tela com a ficha aberta
  const {v, arg} = rota();
  const ativa = S.buscas.some(b=>b.estado==="rodando"||b.estado==="na_fila");
  if(v==="buscas" && (ativa || concluiu)) VIEWS.buscas(arg);
  else if(v==="inicio" && (ativa || concluiu)) VIEWS.inicio();
  else if(concluiu && (v==="leads" || v==="funil")) render();
}
(async () => {
  try{ const a = await (await fetch("/api/auth/estado")).json(); if(!a.logado) return mostraLogin(); }catch{}
  await Promise.all([carregaBuscas(), carregaLeads(), carregaLixeira(), status(), api("/api/config").then(c=>S.config=c).catch(()=>{})]);
  render();
  setInterval(tick, 3000);
  setInterval(status, 15000);
})();
