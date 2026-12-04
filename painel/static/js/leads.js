// Prospecta: tabela de leads, ficha do lead e funil. Scripts clássicos: compartilham o escopo global, a ordem importa.
// ═════════════ LEADS (tabela reutilizável) ═════════════
const FL = ls.get("fl", {texto:"", wa:false, email:false, semsite:false, nota4:false, status:"", cidade:"", categoria:"", ocultarFechados:true, ocultarDescartados:false});
const TB = {ordem:{c:"nota",d:-1}, pag:0, sel:new Set()};
const POR_PAG = 50;

function botaoExcluirLead(id){
  return `<button class="btn danger sm busca-excluir" type="button" data-excluir-lead="${esc(id)}">${ic("trash")}Excluir lead</button>`;
}

function confirmarExclusaoLead(id){
  const lead = leadAberto?.id === id ? leadAberto : S.map[id];
  if(!lead || $("dialog[open]")) return;

  const dialog = document.createElement("dialog");
  dialog.className = "exclusao-dialog";
  dialog.setAttribute("aria-labelledby", "excluirLeadTitulo");
  dialog.innerHTML = `<form method="dialog">
    <div class="exclusao-body">
      <h2 id="excluirLeadTitulo">Excluir lead?</h2>
      <p><strong>${esc(lead.nome)}</strong> será removido da base, do funil e dos resultados das buscas, junto das conversas e reservas vinculadas no CRM.</p>
      <p class="muted sm">O CRM cria um backup local antes de apagar.</p>
      <p class="exclusao-erro" role="alert"></p>
    </div>
    <div class="exclusao-rodape">
      <button class="btn" autofocus>Cancelar</button>
      <button class="btn danger" type="button" id="confirmarExcluirLead">Excluir lead</button>
    </div>
  </form>`;
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();

  const confirmar = $("#confirmarExcluirLead", dialog);
  const cancelar = $("button[autofocus]", dialog);
  dialog.addEventListener("cancel", e => {
    if(cancelar.disabled) e.preventDefault();
  });
  confirmar.onclick = async () => {
    confirmar.disabled = cancelar.disabled = true;
    confirmar.textContent = "Excluindo…";
    try{
      await api(`/api/leads/${encodeURIComponent(id)}`, {method:"DELETE"});
    }catch(e){
      $(".exclusao-erro", dialog).textContent = e.message;
      confirmar.disabled = cancelar.disabled = false;
      confirmar.textContent = "Excluir lead";
      return;
    }
    delete S.map[id];
    S.leads = S.leads.filter(item => item.id !== id);
    TB.sel.delete(id);
    await Promise.all([carregaBuscas(), carregaConversas(), carregaLixeira()]);
    if(leadAberto?.id === id) fechaLead();
    dialog.close();
    render();
    toast("Lead excluído");
  };
}

document.addEventListener("click", e => {
  const botao = e.target.closest("[data-excluir-lead]");
  if(botao) confirmarExclusaoLead(botao.dataset.excluirLead);
});

VIEWS.leads = () => {
  crumbs([["Prospecção","#/buscas"],["Leads"]]);
  $("#page").innerHTML = `<div class="ph fade"><div><h1>Leads</h1><p>Todas as empresas encontradas, sem repetição. Clique em uma para abrir a ficha.</p></div>
    <div class="acts"><a class="btn" href="#/funil">${ic("kanban")}Abrir quadro</a><button class="btn" id="bFiltroLote">Filtrar lote</button><button class="btn" id="bGerarPrevias">Gerar prévias</button><button class="btn" id="bCopia">${ic("copy")}Copiar WhatsApps</button><button class="btn" id="bExp">${ic("down")}Exportar para Excel</button></div></div>
    <div class="card fade" id="tbl"></div>`;
  tabelaLeads($("#tbl"), () => S.leads, "todos", true);
};
function filtra(rows){
  const q = semAc(FL.texto);
  return rows.filter(l => (!q || semAc(`${l.nome} ${l.categoria} ${l.bairro} ${l.cidade} ${l.obs} ${l.telefone}`).includes(q)) &&
    (!FL.wa||l.whatsapp) && (!FL.email||l.email) && (!FL.semsite||!l.site) && (!FL.nota4||l.nota>=4) &&
    (!FL.status||l.status===FL.status) && (!FL.cidade||l.cidade===FL.cidade) && (!FL.categoria||l.categoria===FL.categoria) &&
    (!FL.ocultarFechados||!l.fechado) && (!FL.ocultarDescartados||l.status!=="descartado"));
}
function ordena(rows){ const {c,d} = TB.ordem;
  return [...rows].sort((a,b)=>{ let x=a[c], y=b[c];
    if(c==="contato"){ x=(!!a.whatsapp)*2+(!!a.email); y=(!!b.whatsapp)*2+(!!b.email); }
    if(c==="status"){ x=STATUS.findIndex(s=>s[0]===a.status); y=STATUS.findIndex(s=>s[0]===b.status); }
    if(c==="nota"&&x===y){ x=a.avaliacoes; y=b.avaliacoes; }
    return d*(typeof x==="number"||typeof y==="number" ? (x||0)-(y||0) : String(x||"").localeCompare(String(y||""),"pt-BR")); }); }
function tabelaLeads(el, fonte, chave, comAcoesTopo){
  if(TB.chave!==chave){ TB.chave=chave; TB.pag=0; TB.sel.clear(); }
  const opts = campo => [...new Set(fonte().map(l=>l[campo]).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"pt-BR"));
  const draw = () => {
    const todos = fonte(), rows = ordena(filtra(todos)), pags = Math.max(1,Math.ceil(rows.length/POR_PAG));
    if(TB.pag>=pags) TB.pag = pags-1;
    const vis = rows.slice(TB.pag*POR_PAG, TB.pag*POR_PAG+POR_PAG);
    const th = (c,t) => `<th data-o="${c}">${t}${TB.ordem.c===c?(TB.ordem.d>0?" ↑":" ↓"):""}</th>`;
    const todosSel = vis.length && vis.every(l=>TB.sel.has(l.id));
    el.innerHTML = `
      <div class="tbar">
        <input class="in" type="search" id="fq" placeholder="Filtrar por nome, bairro, telefone…" value="${esc(FL.texto)}">
        <select class="in" id="fst"><option value="">Todos os status</option>${STATUS.map(([v,n])=>`<option value="${v}" ${FL.status===v?"selected":""}>${n}</option>`).join("")}</select>
        <select class="in" id="fcid"><option value="">Todas as cidades</option>${opts("cidade").map(c=>`<option ${FL.cidade===c?"selected":""}>${esc(c)}</option>`).join("")}</select>
        <select class="in" id="fcat"><option value="">Todas as categorias</option>${opts("categoria").map(c=>`<option ${FL.categoria===c?"selected":""}>${esc(c)}</option>`).join("")}</select>
        <span class="chip ${FL.wa?"on":""}" data-f="wa">${ic("wa")}WhatsApp</span>
        <span class="chip ${FL.email?"on":""}" data-f="email">${ic("mail")}E-mail</span>
        <span class="chip ${FL.semsite?"on":""}" data-f="semsite" title="Ótimo para quem vende site, tráfego ou marketing">Sem site</span>
        <span class="chip ${FL.nota4?"on":""}" data-f="nota4">★ 4+</span>
        <span class="chip ${FL.ocultarDescartados?"on":""}" data-f="ocultarDescartados">Ocultar descartados</span>
      </div>
      ${TB.sel.size?`<div class="bulk">${fN(TB.sel.size)} selecionado${TB.sel.size>1?"s":""}
        <select class="in" id="bulkSt" style="padding:5px 26px 5px 10px"><option value="">Mudar status para…</option>${STATUS.map(([v,n])=>`<option value="${v}">${n}</option>`).join("")}</select>
        <button class="btn sm" id="bulkExp">${ic("down")}Exportar seleção</button><button class="btn sm ghost" id="bulkClr">Limpar seleção</button></div>`:""}
      <div class="twrap"><table class="t"><thead><tr><th class="chk"><input type="checkbox" id="selAll" ${todosSel?"checked":""}></th>
        ${th("nome","Empresa")}${th("bairro","Local")}${th("telefone","Telefone")}${th("contato","Canais")}${th("nota","Nota")}${th("status","Status")}${th("atualizado_em","Atualizado")}</tr></thead>
      <tbody>${vis.map(l=>`<tr data-id="${esc(l.id)}" class="${TB.sel.has(l.id)?"sel":""}">
        <td class="chk"><input type="checkbox" data-sel="${esc(l.id)}" ${TB.sel.has(l.id)?"checked":""}></td>
        <td><div class="lead-n">${esc(l.nome)}</div><div class="lead-c">${esc(l.categoria)}${l.fechado?' · <b style="color:var(--err)">fechado</b>':""}</div>${botaoAuditarLead(l.id)} ${botaoExcluirLead(l.id)}</td>
        <td><div class="sm">${esc(l.bairro||"—")}</div><div class="lead-c">${esc([l.cidade,l.uf].filter(Boolean).join(" - "))}</div></td>
        <td class="num sm" style="white-space:nowrap">${esc(l.telefone||"—")}</td>
        <td><div class="ok-ico"><span class="wa ${l.whatsapp?"on":""}" title="WhatsApp">${ic("wa")}</span><span class="em ${l.email?"on":""}" title="E-mail">${ic("mail")}</span><span class="ws ${l.site?"on":""}" title="Site">${ic("globe")}</span><span class="ig ${l.instagram?"on":""}" title="Instagram">${ic("ig")}</span></div></td>
        <td class="num" style="white-space:nowrap">${l.nota?`<span class="stars">★</span> ${fNota(l.nota)} <span class="muted xs">(${fN(l.avaliacoes)})</span>`:'<span class="muted">—</span>'}</td>
        <td>${pillSt(l.status)}</td>
        <td class="muted xs" style="white-space:nowrap">${fRel(l.atualizado_em)}</td></tr>`).join("")}</tbody></table>
      ${!rows.length?`<div class="empty"><div class="ic">${ic("search")}</div><b>${todos.length?"Nenhum lead com esses filtros":"Nenhum lead ainda"}</b>${todos.length?"Tente tirar algum filtro.":`<a href="#/nova">Faça uma busca</a> para começar.`}</div>`:""}</div>
      ${rows.length?`<div class="pag"><span>${fN(TB.pag*POR_PAG+1)}–${fN(TB.pag*POR_PAG+vis.length)} de ${fN(rows.length)} leads${rows.length!==todos.length?` (filtrados de ${fN(todos.length)})`:""}</span>
        ${pags>1?`<span class="row"><button class="btn sm" id="pA" ${TB.pag?"":"disabled"}>← Anterior</button><span>Página ${TB.pag+1} de ${pags}</span><button class="btn sm" id="pP" ${TB.pag<pags-1?"":"disabled"}>Próxima →</button></span>`:""}</div>`:""}`;
    const salva = () => { ls.set("fl",FL); TB.pag=0; draw(); };
    $("#fq",el).oninput = e => { FL.texto=e.target.value; ls.set("fl",FL); TB.pag=0; clearTimeout(draw.t); draw.t=setTimeout(()=>{ const pos=e.target.selectionStart; draw(); const f=$("#fq",el); f.focus(); f.setSelectionRange(pos,pos); },200); };
    $("#fst",el).onchange = e => { FL.status=e.target.value; salva(); };
    $("#fcid",el).onchange = e => { FL.cidade=e.target.value; salva(); };
    $("#fcat",el).onchange = e => { FL.categoria=e.target.value; salva(); };
    $$("[data-f]",el).forEach(c => c.onclick = () => { FL[c.dataset.f]=!FL[c.dataset.f]; salva(); });
    $$("th[data-o]",el).forEach(t => t.onclick = () => { const c=t.dataset.o; TB.ordem = {c, d: TB.ordem.c===c ? -TB.ordem.d : (["nota","atualizado_em","contato"].includes(c)?-1:1)}; draw(); });
    $("#selAll",el).onchange = e => { vis.forEach(l=> e.target.checked ? TB.sel.add(l.id) : TB.sel.delete(l.id)); draw(); };
    $$("tbody tr",el).forEach(tr => tr.onclick = e => {
      if(e.target.matches("input[type=checkbox]")){ const id=e.target.dataset.sel; e.target.checked?TB.sel.add(id):TB.sel.delete(id); draw(); return; }
      if(e.target.closest(".chk, [data-excluir-lead], [data-auditar-lead]")) return;
      abreLead(tr.dataset.id); });
    $("#pA",el) && ($("#pA",el).onclick = () => { TB.pag--; draw(); });
    $("#pP",el) && ($("#pP",el).onclick = () => { TB.pag++; draw(); });
    $("#bulkClr",el) && ($("#bulkClr",el).onclick = () => { TB.sel.clear(); draw(); });
    $("#bulkExp",el) && ($("#bulkExp",el).onclick = () => exportaCsv(ordena(fonte()).filter(l=>TB.sel.has(l.id)), "selecao"));
    $("#bulkSt",el) && ($("#bulkSt",el).onchange = async e => { const st=e.target.value; if(!st) return;
      const r = await api("/api/leads/lote",{method:"POST",body:{ids:[...TB.sel],status:st}}); await carregaLeads(); TB.sel.clear(); toast(`${fN(r.alterados)} leads → ${NOME_ST[st]}`); draw(); });
    if(comAcoesTopo){
      $("#bExp").onclick = () => exportaCsv(rows, "leads");
      $("#bCopia").onclick = () => copiaWhats(rows);
    }
  };
  el._draw = draw; draw();
}

// ═════════════ FICHA DO LEAD (gaveta lateral) ═════════════
let leadAberto = null;
async function abreLead(id){
  let l; try{ l = await api(`/api/leads/${encodeURIComponent(id)}`); }catch{ return toast("Lead não encontrado"); }
  leadAberto = l; desenhaLead(); $("#drawer").classList.add("on"); $("#ov").classList.add("on");
}
VIEWS.lead = id => { history.replaceState(null, "", "#/leads"); render(); abreLead(decodeURIComponent(id)); };
function fechaLead(){ $("#drawer").classList.remove("on"); $("#ov").classList.remove("on"); leadAberto=null;
  const t=$("#tbl"); if(t&&t._draw) t._draw(); if(rota().v==="funil"&&VIEWS.funil._draw) VIEWS.funil._draw(); }
$("#ov").onclick = fechaLead;
document.addEventListener("keydown", e => { if(e.key==="Escape" && leadAberto && !$("dialog[open]")) fechaLead(); });
function desenhaLead(){
  const l = leadAberto, tpls = S.config?.templates||[], tplSel = ls.get("tplSel", S.config?.padrao);
  const icEv = {whatsapp:"wa",status:"flag",nota:"note",ligacao:"phone",email:"mail",criado:"spark"};
  const origemWa = {site:"encontrado no site da empresa", maps:"informado no Google Maps", telefone:"o telefone é celular"}[l.whatsapp_origem]||"";
  const num = l.whatsapp || (l.tel_tipo==="fixo" ? l.tel_digitos : "");
  $("#drawer").innerHTML = `
    <button class="btn ghost sm dr-x" id="drX" aria-label="Fechar">${ic("x")}</button>
    <div class="dr-h">
      <div class="row" style="margin-bottom:8px">${pillSt(l.status)}${l.fechado?'<span class="pill s-descartado nodot">Fechado permanentemente</span>':""}</div>
      <h2>${esc(l.nome)}</h2>
      <div class="muted sm" style="margin-top:4px">${esc(l.categoria)}${l.nota?` · <span class="stars">★</span> ${fNota(l.nota)} (${fN(l.avaliacoes)} avaliações)`:""}</div>
      ${botaoAuditarLead(l.id)} ${botaoExcluirLead(l.id)}
    </div>
    <div class="dr-b">
      <div id="drOportunidade"></div>
      ${num?`<div class="row" style="gap:8px;margin-bottom:6px">
          ${tpls.length?`<select class="in" id="tplSel" style="flex:1;min-width:0">${tpls.map(t=>`<option value="${esc(t.id)}" ${t.id===tplSel?"selected":""}>${esc(t.nome)}</option>`).join("")}</select>`:""}
          <a class="btn wa" id="drWa" href="#" target="_blank" rel="noopener">${ic("wa")}${l.whatsapp?"Chamar no WhatsApp":"Tentar WhatsApp"}</a></div>
        <div class="hint" style="margin:0 0 14px">${l.whatsapp?`${fTel(l.whatsapp)} · ${origemWa}`:"Telefone fixo: muitas empresas usam WhatsApp Business no fixo."}</div>
        <div class="row" style="gap:8px;margin-bottom:14px">
          <a class="btn sm" href="#/funil">${ic("kanban")}Ver no quadro</a>
          <a class="btn sm" href="#/agente/${encodeURIComponent(l.id)}">${ic("spark")}Atender com IA</a>
          <a class="btn sm" href="#/agenda">${ic("cal")}Agendar</a></div>
        ${l.optout?`<div class="note err" style="margin-bottom:14px">${ic("flag")}<span>Pediu para não receber mensagens.</span></div>`:""}
        ${l.reuniao?`<div class="note info" style="margin-bottom:14px">${ic("cal")}<span>Chamada marcada: ${esc(l.reuniao.split(" ").reverse().join(" · "))}</span></div>`:""}`:""}
      <div class="acts-grid">
        ${l.tel_digitos?`<a class="btn" href="tel:+${esc(l.tel_digitos)}" data-ev="ligacao">${ic("phone")}Ligar</a>`:`<button class="btn" disabled>${ic("phone")}Ligar</button>`}
        ${l.email?`<a class="btn" href="mailto:${esc(l.email.split(",")[0].trim())}" data-ev="email">${ic("mail")}E-mail</a>`:`<button class="btn" disabled>${ic("mail")}E-mail</button>`}
        ${urlSegura(l.maps)?`<a class="btn" href="${esc(urlSegura(l.maps))}" target="_blank" rel="noopener">${ic("pin")}Maps</a>`:`<button class="btn" disabled>${ic("pin")}Maps</button>`}
      </div>
      <div class="sec-t">Etapa do funil</div>
      <div class="stsel" id="stsel">${STATUS.map(([v,n])=>`<button data-st="${v}" class="${l.status===v?"on s-"+v:""}">${n}</button>`).join("")}</div>
      <div class="sec-t">Dados</div>
      <dl class="info">
        <dt>Telefone</dt><dd class="num">${esc(l.telefone||"—")} ${l.tel_tipo?`<span class="pill nodot">${l.tel_tipo}</span>`:""}</dd>
        ${l.whatsapp&&l.whatsapp!==l.tel_digitos?`<dt>WhatsApp</dt><dd class="num">${fTel(l.whatsapp)}</dd>`:""}
        <dt>E-mail</dt><dd>${l.email?esc(l.email):'<span class="muted">não encontrado</span>'}</dd>
        <dt>Site</dt><dd>${l.site?`<a href="${esc(urlSegura(l.site))}" target="_blank" rel="noopener">${esc(dominio(l.site))}</a>`:'<span style="color:var(--warn);font-weight:600">Não tem site</span>'}</dd>
        ${l.instagram?`<dt>Instagram</dt><dd><a href="${esc(urlSegura(l.instagram))}" target="_blank" rel="noopener">${esc(l.instagram.replace(/^https?:\/\/(www\.)?instagram\.com\//,"@").replace(/\/$/,""))}</a></dd>`:""}
        ${l.facebook?`<dt>Facebook</dt><dd><a href="${esc(urlSegura(l.facebook))}" target="_blank" rel="noopener">${esc(l.facebook.replace(/^https?:\/\/(www\.|m\.)?facebook\.com\//,""))}</a></dd>`:""}
        ${l.linkedin?`<dt>LinkedIn</dt><dd><a href="${esc(urlSegura(l.linkedin))}" target="_blank" rel="noopener">abrir perfil</a></dd>`:""}
        <dt>Endereço</dt><dd>${esc(l.endereco||"—")}</dd>
        <dt>Bairro</dt><dd>${esc(l.bairro||"—")}</dd>
        <dt>Cidade</dt><dd>${esc([l.cidade,l.uf].filter(Boolean).join(" - ")||"—")}${l.cep?` · CEP ${esc(l.cep)}`:""}</dd>
        ${l.segmento?`<dt>Segmento</dt><dd><a href="#/campanhas">${esc(SEG_NOME[l.segmento]||l.segmento)}</a></dd>`:""}
        <dt>Origem</dt><dd>${(l.buscas||[]).map(bid=>{ const b=S.buscas.find(x=>x.id===bid); return b?`<a href="#/buscas/${bid}">${esc(b.parametros.nichos.join(", "))}</a>`:""; }).filter(Boolean).join(", ")||esc(l.nicho||"—")}</dd>
      </dl>
      <div class="sec-t">Abordagem (entra nas mensagens)</div>
      <input class="in" id="lPessoa" maxlength="60" placeholder="Primeiro nome de quem decide (ex.: Lucas)" value="${esc(l.pessoa||"")}">
      <textarea class="in" id="lObs" rows="2" maxlength="300" style="margin-top:6px" placeholder="Observação verificável (ex.: o último post do Instagram é de agosto)">${esc(l.observacao||"")}</textarea>
      ${l.tem_chatbot?`<p style="margin:6px 0 0;color:var(--muted)">Chatbot detectado nesta conversa: peça o atendente ou o responsável, sem oferta.</p>`:""}
      <div class="row" style="justify-content:flex-end;margin-top:8px"><button class="btn sm" id="bAbord">Salvar abordagem</button></div>
      <div class="sec-t">Observações</div>
      ${blocoObs(l)}
      <label class="lbl" for="lObsLivre">Acompanhamento</label>
      <textarea class="in" id="lObsLivre" rows="3" maxlength="2000" placeholder="Ex.: recusou: já tem equipe de vídeo">${esc(l.obs||"")}</textarea>
      <div class="row" style="justify-content:flex-end;margin-top:8px"><button class="btn sm" id="bObs">Salvar observações</button></div>
      <div class="sec-t">Anotações e histórico</div>
      <textarea class="in" id="nota" rows="2" placeholder="Ex.: falei com a recepcionista, retornar na segunda…"></textarea>
      <div class="row" style="justify-content:flex-end;margin-top:8px"><button class="btn sm pri" id="bNota">${ic("note")}Adicionar anotação</button></div>
      <div class="tl" style="margin-top:14px">${[...(l.historico||[])].reverse().map(e=>`<div class="tl-i"><div class="tl-d">${ic(icEv[e.tipo]||"note")}</div><div><div class="tl-t">${esc(textoHist(e))}</div><div class="tl-m">${esc(NOME_TIPO[e.tipo]||e.tipo||"")} · ${fData(e.t)}</div></div></div>`).join("") || `<p class="muted sm">Nenhum registro ainda.</p>`}</div>
    </div>`;
  $("#drX").onclick = fechaLead;
  Oportunidades.mostrarFicha(l.id, $("#drOportunidade"));
  const wa = $("#drWa");
  if(wa){
    const atual = () => tpls.find(t=>t.id===($("#tplSel")?.value||tplSel)) || tpls[0];
    const href = () => `https://wa.me/${num}?text=${encodeURIComponent(preencheTpl(atual()?.texto||"", l))}`;
    wa.href = href();
    $("#tplSel") && ($("#tplSel").onchange = e => { ls.set("tplSel", e.target.value); wa.href = href(); });
    wa.onclick = () => { wa.href = href(); registraEv("whatsapp"); };
  }
  $$("[data-ev]", $("#drawer")).forEach(a => a.addEventListener("click", () => registraEv(a.dataset.ev)));
  $("#stsel").onclick = async e => { const st=e.target.dataset.st; if(!st||st===l.status) return;
    leadAberto = await api(`/api/leads/${encodeURIComponent(l.id)}`,{method:"PATCH",body:{status:st}}); upsertLead(leadAberto); desenhaLead(); toast(`→ ${NOME_ST[st]}`); };
  $("#bAbord").onclick = async () => {
    leadAberto = await api(`/api/leads/${encodeURIComponent(l.id)}`,{method:"PATCH",body:{pessoa:$("#lPessoa").value,observacao:$("#lObs").value}});
    upsertLead(leadAberto); desenhaLead(); toast("Abordagem salva"); };
  $("#bObs").onclick = async () => {
    leadAberto = await api(`/api/leads/${encodeURIComponent(l.id)}`,{method:"PATCH",body:{obs:$("#lObsLivre").value}});
    upsertLead(leadAberto); desenhaLead(); toast("Observações salvas"); };
  $("#bNota").onclick = async () => { const t=$("#nota").value.trim(); if(!t) return;
    leadAberto = await api(`/api/leads/${encodeURIComponent(l.id)}/evento`,{method:"POST",body:{tipo:"nota",txt:t}}); upsertLead(leadAberto); desenhaLead(); toast("Anotação salva"); };
}
async function registraEv(tipo){
  const l = leadAberto; if(!l) return;
  try{ const novo = await api(`/api/leads/${encodeURIComponent(l.id)}/evento`,{method:"POST",body:{tipo}}); upsertLead(novo);
    if(leadAberto && leadAberto.id===novo.id){ leadAberto = novo; setTimeout(desenhaLead, 300); } }catch{}
}
const NOME_TIPO = {whatsapp:"WhatsApp", nota:"Nota", status:"Status", ligacao:"Ligação", email:"E-mail", resposta:"Resposta", criado:"Criado", agenda:"Agenda", ia:"IA"};
function textoHist(e){
  const txt = String(e.txt||"").trim();
  if(e.tipo==="status") return (txt||"Status").replace(/^Status:\s*/, "→ ");
  if(e.tipo==="criado") return txt || "Lead criado";
  return txt || NOME_TIPO[e.tipo] || e.tipo || "";
}
function blocoObs(l){
  const blocos = [];
  if(String(l.observacao||"").trim()) blocos.push(`<p><span class="pill nodot">Abordagem</span> ${esc(l.observacao)}</p>`);
  if(String(l.obs||"").trim()) blocos.push(`<p><span class="pill nodot">Acompanhamento</span> ${esc(l.obs)}</p>`);
  return blocos.length ? `<div class="obs-lead">${blocos.join("")}</div>` : `<p class="muted sm" style="margin-top:0">Nenhuma observação neste lead.</p>`;
}
function saudacaoAgora(){ const h = Number(new Intl.DateTimeFormat("pt-BR",{hour:"2-digit",hour12:false,timeZone:"America/Sao_Paulo"}).format(new Date())); return h<12?"Bom dia":h<18?"Boa tarde":"Boa noite"; }
function preencheTpl(t, l){ return String(t||"").replace(/\{pessoa\}/g, l.pessoa||("pessoal da "+(l.nome||""))).replace(/\{saudacao\}/g, saudacaoAgora()).replace(/\{nome\}/g, l.nome||"").replace(/\{cidade\}/g, l.cidade||"")
  .replace(/\{bairro\}/g, l.bairro||"").replace(/\{categoria\}/g, (l.categoria||"").toLowerCase()); }

