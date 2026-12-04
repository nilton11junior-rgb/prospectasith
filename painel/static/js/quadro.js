// Prospecta: quadro do funil. Leads, oportunidades, retornos e material de vídeo.
const FK = ls.get("fk", {busca:"", wa:false, texto:"", modo:"leads"});
if(!["leads","oportunidades","retornos","material"].includes(FK.modo)) FK.modo = "leads";

const MODOS = [["leads","Leads"],["oportunidades","Oportunidades"],["retornos","Retornos"],["material","Material de vídeo"]];
const TITULO = {
  leads: ["Funil de vendas", "Arraste os cartões entre as colunas para mudar a etapa. Clique para abrir a ficha."],
  oportunidades: ["Oportunidades", "Leads em aberto, pelo próximo passo. A evidência da auditoria continua na tela Oportunidades."],
  retornos: ["Retornos de clientes", "Quem já foi abordado: sem resposta, respondeu, retorno marcado, recusou ou virou cliente."],
  material: ["Material de vídeo", "Pitch e links para vender vídeo e reels. Fica só neste computador."],
};
const COLUNAS = {
  leads: STATUS,
  oportunidades: [["novo","Abordar"],["contatado","Acompanhar"],["respondeu","Retomar conversa"],["reuniao","Preparar reunião"]],
  retornos: [["contatado","Sem resposta"],["respondeu","Respondeu"],["reuniao","Retorno marcado"],["descartado","Recusou"],["fechado","Virou cliente"]],
};
const PROXIMO = {
  novo: l => (l.whatsapp || l.email || l.instagram) ? "Priorizar a abordagem" : "Qualificar o canal",
  contatado: () => "Acompanhar o contato",
  respondeu: () => "Retomar a conversa",
  reuniao: () => "Levar o material de vídeo para a chamada",
  fechado: () => "Virou cliente",
  descartado: () => "Recusou ou pediu para parar",
};
let rascunhoMat = null;

function entraNoModo(l){
  if(FK.modo==="oportunidades") return !(l.optout || l.fechado || l.status==="fechado" || l.status==="descartado");
  if(FK.modo==="retornos") return ["contatado","respondeu","reuniao","descartado","fechado"].includes(l.status);
  return true;
}
function resumoCard(l){
  const livre = String(l.obs||l.observacao||"").trim();
  const ult = String(l.ultima_nota||"").trim();
  const texto = livre && ult && ult !== livre ? `${livre} · ${ult}` : (livre || ult);
  return texto.slice(0, 140);
}
function materialAtual(){
  const m = S.config?.material_video || {};
  const links = Array.isArray(m.links) ? m.links.map(x => ({nome: x.nome||"", url: x.url||""})) : [];
  return {pitch: m.pitch||"", notas: m.notas||"", links};
}

VIEWS.funil = () => {
  if(FK.modo!=="material") rascunhoMat = null;
  crumbs([["Prospecção","#/buscas"],["Funil de vendas"]]);
  const [titulo, sub] = TITULO[FK.modo];
  $("#page").innerHTML = `<div class="ph fade"><div><h1 id="quadTitulo">${esc(titulo)}</h1><p id="quadSub">${esc(sub)}</p></div>
    ${FK.modo==="oportunidades"?`<div class="acts"><a class="btn" href="#/oportunidades">Ver evidências</a></div>`:""}</div>
    <div class="quad-modos fade" id="quadModos">${MODOS.map(([id,nome])=>`<span class="chip ${FK.modo===id?"on":""}" data-modo="${id}" role="button" tabindex="0">${esc(nome)}</span>`).join("")}</div>
    ${FK.modo==="material"?"":`<div class="row fade" id="quadFiltros" style="flex-wrap:wrap;margin-bottom:14px">
      <input class="in" type="search" id="kq" placeholder="Filtrar nome, bairro ou observação…" style="max-width:280px" value="${esc(FK.texto)}">
      <select class="in" id="kb"><option value="">Todas as buscas</option>${S.buscas.filter(b=>b.estado==="concluida").map(b=>`<option value="${b.id}" ${FK.busca===b.id?"selected":""}>${esc((b.parametros.nichos||[]).join(", "))} · ${esc(b.parametros.cidade||"")}</option>`).join("")}</select>
      <span class="chip ${FK.wa?"on":""}" id="kwa">${ic("wa")}Só com WhatsApp</span>
    </div>`}
    <div id="kbd"></div>`;
  const troca = id => { FK.modo = id; ls.set("fk", FK); VIEWS.funil(); };
  $$("#quadModos [data-modo]").forEach(el => {
    el.onclick = () => troca(el.dataset.modo);
    el.onkeydown = e => { if(e.key==="Enter" || e.key===" "){ e.preventDefault(); troca(el.dataset.modo); } };
  });
  const draw = () => {
    if(!$("#kbd") || rota().v!=="funil") return;
    if(FK.modo==="material"){ desenhaMaterial(); return; }
    const q = semAc(FK.texto);
    const rows = S.leads.filter(l => entraNoModo(l) && (!FK.busca || (l.buscas||[]).includes(FK.busca)) && (!FK.wa||l.whatsapp)
      && (!q || semAc(`${l.nome} ${l.bairro} ${l.categoria} ${l.obs} ${l.observacao} ${l.ultima_nota}`).includes(q)));
    $("#kbd").className = "kb fade";
    $("#kbd").innerHTML = (COLUNAS[FK.modo] || STATUS).map(([st,n]) => {
      const col = rows.filter(l=>l.status===st).sort((a,b)=> st==="novo"
        ? ((b.nota||0)*Math.log10((b.avaliacoes||0)+1))-((a.nota||0)*Math.log10((a.avaliacoes||0)+1))
        : (b.atualizado_em||0)-(a.atualizado_em||0));
      const lim = st==="novo"||st==="descartado" ? 40 : 200;
      return `<div class="kcol" data-st="${st}"><div class="kcol-h"><span class="dot" style="background:${COR_ST[st]||"var(--muted)"};box-shadow:none"></span>${esc(n)}<span class="c num">${fN(col.length)}</span></div>
        <div class="kcol-b">${col.slice(0,lim).map(cartaoQuadro).join("")}
          ${col.length>lim?`<div class="kmore">+ ${fN(col.length-lim)} — use os filtros ou a tela de Leads</div>`:""}
          ${!col.length?`<div class="kmore">Arraste para cá</div>`:""}</div></div>`;
    }).join("");
    let arrastando = null;
    $$(".kc", $("#kbd")).forEach(c => {
      c.ondragstart = e => { arrastando=c.dataset.id; c.classList.add("drag"); e.dataTransfer.effectAllowed="move"; };
      c.ondragend = () => c.classList.remove("drag");
      c.onclick = e => { if(!e.target.closest("[data-excluir-lead]")) abreLead(c.dataset.id); };
    });
    $$(".kcol", $("#kbd")).forEach(col => {
      col.ondragover = e => { e.preventDefault(); col.classList.add("drop"); };
      col.ondragleave = e => { if(!col.contains(e.relatedTarget)) col.classList.remove("drop"); };
      col.ondrop = async e => {
        e.preventDefault(); col.classList.remove("drop");
        const st = col.dataset.st, l = S.map[arrastando];
        if(!l || l.status===st) return;
        l.status = st; l.atualizado_em = Date.now()/1000; draw();
        try{
          upsertLead(await api(`/api/leads/${encodeURIComponent(l.id)}`,{method:"PATCH",body:{status:st}}));
          toast(`${l.nome} → ${NOME_ST[st]}`);
        }catch(err){ toast(err.message); await carregaLeads(); draw(); }
      };
    });
  };
  $("#kq") && ($("#kq").oninput = e => { FK.texto=e.target.value; ls.set("fk",FK); draw(); });
  $("#kb") && ($("#kb").onchange = e => { FK.busca=e.target.value; ls.set("fk",FK); draw(); });
  $("#kwa") && ($("#kwa").onclick = e => { FK.wa=!FK.wa; ls.set("fk",FK); e.currentTarget.classList.toggle("on", FK.wa); draw(); });
  VIEWS.funil._draw = draw;
  draw();
};

function cartaoQuadro(l){
  const nota = resumoCard(l);
  const passo = FK.modo==="leads" ? "" : (PROXIMO[l.status] ? PROXIMO[l.status](l) : "");
  return `<div class="kc" draggable="true" data-id="${esc(l.id)}"><div class="n">${esc(l.nome)}</div>
    <div class="m">${esc(l.categoria||"")}${l.bairro?" · "+esc(l.bairro):""}</div>
    ${passo?`<div class="m">${esc(passo)}</div>`:""}
    ${nota?`<div class="nota">${esc(nota)}</div>`:""}
    <div class="f"><div class="ok-ico"><span class="wa ${l.whatsapp?"on":""}">${ic("wa")}</span><span class="em ${l.email?"on":""}">${ic("mail")}</span><span class="ws ${l.site?"on":""}">${ic("globe")}</span></div>${l.nota?`<span class="xs" style="margin-left:auto"><span class="stars">★</span> ${fNota(l.nota)}</span>`:""}</div>
    ${botaoExcluirLead(l.id)}</div>`;
}

function desenhaMaterial(){
  if(!rascunhoMat) rascunhoMat = materialAtual();
  if(!rascunhoMat.links.length) rascunhoMat.links.push({nome:"", url:""});
  const box = $("#kbd");
  box.className = "fade";
  box.innerHTML = `<div class="grid g-main">
    <form class="card" id="matForm"><div class="card-b">
      <label class="lbl" style="margin-top:0" for="matPitch">Pitch da chamada</label>
      <textarea class="in" id="matPitch" rows="14">${esc(rascunhoMat.pitch)}</textarea>
      <label class="lbl" for="matNotas">Notas de uso</label>
      <textarea class="in" id="matNotas" rows="3" placeholder="Quando usar, o que não falar, objeção comum…">${esc(rascunhoMat.notas)}</textarea>
      <div class="sec-t">Links do material</div>
      <div class="mat-links" id="matLinks">${rascunhoMat.links.map(linhaLink).join("")}</div>
      <div class="row" style="margin-top:10px;justify-content:space-between;flex-wrap:wrap;gap:8px">
        <button type="button" class="btn sm" id="matAdd">${ic("plus")}Adicionar link</button>
        <span class="row" style="gap:8px"><button type="button" class="btn sm" id="matCopiar">${ic("copy")}Copiar pitch</button>
        <button type="button" class="btn sm pri" id="matSalvar">${ic("check")}Salvar material</button></span>
      </div>
    </div></form>
    <div class="card"><div class="card-h"><h3>Para usar na chamada</h3></div><div class="card-b" id="matUso"></div></div>
  </div>`;
  const ler = () => ({pitch:$("#matPitch").value, notas:$("#matNotas").value, links:coletaLinks()});
  const uso = () => {
    const atual = ler();
    const links = atual.links.filter(x=>x.nome||x.url).map(x => {
      const href = urlSegura(x.url);
      const nome = esc(x.nome || x.url || "Link");
      return href ? `<li><a href="${esc(href)}" target="_blank" rel="noopener">${nome}</a></li>` : `<li>${nome}</li>`;
    }).join("");
    $("#matUso").innerHTML = `<div class="obs-lead">${esc(atual.pitch)}</div>
      ${atual.notas.trim()?`<p class="sm" style="margin-top:12px"><b>Notas.</b> ${esc(atual.notas)}</p>`:""}
      ${links?`<ul class="mat-uso">${links}</ul>`:`<p class="muted sm">Cole um link para abrir o exemplo daqui.</p>`}`;
  };
  const guardar = () => { rascunhoMat = ler(); };
  $("#matForm").onsubmit = e => e.preventDefault();
  $("#matPitch").oninput = uso;
  $("#matNotas").oninput = uso;
  $("#matLinks").oninput = uso;
  $$("[data-rm]", box).forEach(b => b.onclick = () => {
    const linhas = coletaLinks(); linhas.splice(+b.dataset.rm, 1);
    rascunhoMat = {pitch:$("#matPitch").value, notas:$("#matNotas").value, links: linhas.length ? linhas : [{nome:"", url:""}]};
    desenhaMaterial();
  });
  $("#matAdd").onclick = () => {
    rascunhoMat = ler(); rascunhoMat.links.push({nome:"", url:""}); desenhaMaterial();
  };
  $("#matCopiar").onclick = async () => {
    try{ await navigator.clipboard.writeText($("#matPitch").value); toast("Pitch copiado"); }
    catch{ toast("Selecione o pitch e copie."); }
  };
  $("#matSalvar").onclick = async () => {
    guardar();
    const corpo = {...rascunhoMat, links: rascunhoMat.links.filter(x => x.nome || x.url)};
    try{
      const salvo = await api("/api/material-video", {method:"POST", body:corpo});
      S.config = S.config || {}; S.config.material_video = salvo; rascunhoMat = null;
      toast("Material salvo"); desenhaMaterial();
    }catch(err){ toast(err.message); }
  };
  uso();
}
function linhaLink(item, i){
  return `<div class="mat-link"><input class="in" data-nome value="${esc(item.nome)}" placeholder="Nome do material" aria-label="Nome do material ${i+1}">
    <input class="in" data-url value="${esc(item.url)}" placeholder="https://…" aria-label="Link do material ${i+1}">
    <button type="button" class="btn sm ghost" data-rm="${i}">Remover</button></div>`;
}
function coletaLinks(){
  return $$("#matLinks .mat-link").map(el => ({nome: $("[data-nome]", el).value.trim(), url: $("[data-url]", el).value.trim()}));
}
