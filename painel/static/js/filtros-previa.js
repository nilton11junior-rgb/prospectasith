// Filtro de lote e prévia de site. Só gera arquivo; nunca dispara WhatsApp.
async function filtrarLote(ids, extra){
  const corpo = Object.assign({ids}, extra||{});
  const r = await api("/api/leads/filtrar", {method:"POST", body:corpo});
  await carregaLeads();
  const ok = (r.aprovados||[]).length, cut = (r.cortados||[]).length;
  toast(`${ok} no filtro de qualidade, ${cut} cortados (motivo gravado na ficha). Nada foi enviado.`);
  return r;
}
async function gerarPrevias(ids){
  if(!ids.length) return toast("Selecione leads aprovados no filtro.");
  const r = await api("/api/leads/previas", {method:"POST", body:{ids}});
  await carregaLeads();
  toast(`${(r.gerados||[]).length} prévias geradas. Nenhuma mensagem foi enviada.`);
  return r;
}
document.addEventListener("click", async e => {
  const f = e.target.closest("#bFiltroLote");
  if(f){
    const ids = TB.sel.size ? [...TB.sel] : (typeof filtra==="function" ? filtra(S.leads) : S.leads).map(l=>l.id);
    const cidade = FL && FL.cidade || "";
    const nicho = FL && FL.categoria || "";
    try{ await filtrarLote(ids, {cidade, nicho}); if($("#tbl")&&$("#tbl")._draw) $("#tbl")._draw(); }catch(err){ toast(err.message); }
  }
  const g = e.target.closest("#bGerarPrevias");
  if(g){
    const ids = TB.sel.size ? [...TB.sel] : (S.leads||[]).filter(l=>l.filtro_lote&&l.filtro_lote.passou).map(l=>l.id);
    try{ await gerarPrevias(ids); if($("#tbl")&&$("#tbl")._draw) $("#tbl")._draw(); }catch(err){ toast(err.message); }
  }
  const p = e.target.closest("#bPreviaLead");
  if(p){
    const id = p.dataset.id; if(!id) return;
    try{
      await api(`/api/leads/${encodeURIComponent(id)}/previa`, {method:"POST", body:{}});
      toast("Prévia gerada. Não foi enviada no WhatsApp.");
      if(typeof abreLead==="function") abreLead(id);
    }catch(err){ toast(err.message); }
  }
});
const _desenhaLeadFiltro = typeof desenhaLead==="function" ? desenhaLead : null;
if(_desenhaLeadFiltro){
  desenhaLead = function(){
    _desenhaLeadFiltro();
    const l = leadAberto, box = $("#drOportunidade");
    if(!l || !box) return;
    const bl = document.createElement("div");
    bl.className = "note info";
    bl.style.margin = "0 0 14px";
    const cortes = (l.filtro_lote && l.filtro_lote.cortes) || [];
    const passou = l.filtro_lote && l.filtro_lote.passou;
    const previa = l.previa;
    bl.innerHTML = `<div class="sec-t" style="margin:0 0 8px">Filtro de lote e prévia</div>
      <div class="sm">${l.filtro_lote ? (passou ? "Passou no filtro de qualidade." : "Cortado: "+esc(cortes.join("; "))) : "Ainda não passou pelo filtro de qualidade."}</div>
      <div class="row" style="gap:8px;margin-top:8px;flex-wrap:wrap">
        <button class="btn sm" id="bPreviaLead" data-id="${esc(l.id)}">Gerar prévia (não envia)</button>
        ${previa&&previa.png?`<a class="btn sm" target="_blank" rel="noopener" href="/api/leads/${encodeURIComponent(l.id)}/previa/arquivo?tipo=png">Ver print</a>`:""}
        ${previa&&previa.html?`<a class="btn sm" target="_blank" rel="noopener" href="/api/leads/${encodeURIComponent(l.id)}/previa/arquivo?tipo=html">Ver página</a>`:""}
      </div>
      ${previa&&previa.gancho?`<div class="hint" style="margin-top:8px">${esc(previa.gancho)}</div>`:""}`;
    box.before(bl);
  };
}
