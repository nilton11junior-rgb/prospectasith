# Filtro de lote e prévia de site (`feature/filtros-previa`)

3/12/2026 (horário de Brasília). Branch local — **não foi enviado push**. O playbook do Star-Lord (v1.2) fica fora deste repositório, em `/workspace/sith-ia-data/playbook-star-lord.md`.

## O que entrou

- **Filtro de lote** (`painel/filtros_lote.py`): nota ≥ 4,0; pelo menos 15 avaliações; tem WhatsApp; não tem site próprio; cidade e nicho, quando informados. Cada corte grava o motivo no lead (`filtro_lote.cortes`) e no histórico. O status do lead **não** muda sozinho.
- **CNPJ e MEI são opcionais.** Só eliminam o lead se `cnpj_inicio` ou `mei` já estiverem preenchidos. Sem esses campos, aparece um aviso e um TODO. A fonte gratuita já usada no painel é a BrasilAPI (`auditoria_cnpj.py`). Dá para preencher na mão ou com `POST /api/leads/<id>/cadastro` (`consultar: true` dispara a consulta).
- **Prévia de site** (`painel/previa.py`): HTML simples com nome, nicho, nota e cidade, mais um PNG (print com Chrome/Edge headless, se existir; senão um cartão gerado só com a biblioteca padrão). A prévia **nunca é enviada** no WhatsApp: `enviar: true` na API devolve 400.
- Rotas: `POST /api/leads/filtrar`, `POST /api/leads/<id>/cadastro`, `POST /api/leads/previas`, `GET/POST /api/leads/<id>/previa`, `GET /api/leads/<id>/previa/arquivo?tipo=png|html`.
- Na tela **Leads**: botões **Filtrar lote** e **Gerar prévias**. Na ficha, botão para gerar a prévia daquele lead e links para ver o print e a página.

## Como aplicar no PC (sem push)

No computador em que o Prospecta já está clonado:

```bat
cd caminho\para\prospectasith
git fetch
git checkout feature/filtros-previa
```

Se a branch ainda não estiver no GitHub (este trabalho ficou só local), copie a pasta ou leve o commit em um pendrive/`.bundle`:

```bat
git checkout main
git checkout -b feature/filtros-previa
git pull  REM só se você trouxer a branch de outro lugar
```

Ou, neste mesmo clone:

1. Abra o repositório no PC (VS Code ou a pasta do Prospecta).
2. `git checkout feature/filtros-previa` (se o clone for este, com o commit já criado).
3. Suba o painel como de costume: `Prospecta SITH.IA.cmd` ou `python -X utf8 painel/server.py --sem-navegador`.
4. Entre em **Leads**, rode **Filtrar lote**, abra um aprovado e clique em **Gerar prévia (não envia)**.
5. Confira o print na ficha. O Star-Lord só manda essa imagem depois que o cliente responder e aceitar ver, conforme o playbook v1.2.

Para voltar à versão anterior: `git checkout main`.

Nada nesta branch liga disparo automático nem manda a prévia sozinha.
