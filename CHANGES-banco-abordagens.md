# Banco de abordagens no Prospecta (branch feature/banco-abordagens)

Aprovado pelo Nilton em 4/12/2026. Fonte: `banco-abordagens/` (Cofre de Abordagens adaptado ao playbook do Star-Lord v1.4). Nada sai sozinho que não esteja liberado.

## O que muda
- `painel/banco_abordagens.json` (265 entradas) e `painel/banco_abordagens.py`: carrega o banco, escolhe exemplos por estágio e segmento, e trava o que não pode sair sozinho (`deve_escalar`, `requer_condicao`, `bloqueado_ate`, `depende_aprovacao_nilton`, outro canal ou outro remetente).
- `painel/roteiros.py` (`ROTEIROS_VERSAO` 4): o D0 de cada segmento é só a saudação aprovada ("Oi, [Nome]! Bom dia, aqui é o Nilton, da SITH.IA. Tudo bem com você?"); follow-ups D3 a D5 e D7 a D10 (`dias` [3, 7], `dias_max` [5, 10]); toque de 48 h para fio que respondeu e esfriou (`followup.esfriado`); sem emoji; prompt `SISTEMA_IA` novo; `BASE_PADRAO` com tabela "a partir de", chatbot, meta de reunião de 15 a 20 min e a regra do robô. `migra_roteiros()` guarda os textos e a base antigos em `roteiros_anteriores`, acrescenta a base nova à do Nilton e mantém o que ele ligou ou desligou.
- `painel/disparo.py`: `proximo_followup()` com dias_max (dia estável por conversa, mínimo de 2 dias desde a nossa última mensagem), `proximo_esfriado()`, `texto_automatico()` (recusa texto bloqueado ou com variável sem dado) e `na_janela()` só 9h às 12h e 14h às 18h. Prioridade de envio: 48 h, follow-up, contato novo.
- `painel/agente.py`: `prompt_conversa()` inclui 3 a 5 exemplos do banco para o estágio e o segmento; `contexto_lead()` mostra pessoa, observação e se parece chatbot; o D0 nunca é escrito pela IA; depois de 2 tentativas com robô a IA para.
- `SISTEMA_IA`: removido "Nunca diga que é humano". Se perguntarem se é robô: assistente do Nilton, honesto, oferece o Nilton pessoalmente e passa para humano.
- `painel/chatbot.py` e `whatsapp.py`: detecta menu ("digite 1", "opção"), atendimento automático e resposta instantânea com texto pronto; marca `lead.tem_chatbot` e `conversa.parece_bot`. Menu com "sair" não vira pedido de parar.
- `painel/campanhas.py`: `saudacao()` pelo relógio de Brasília (boa noite só a partir das 18h); `preenche()` com `{pessoa}`, `{observacao}`, `{horario1}`, `{horario2}`, `{dia_semana}`, `{assunto}`; sem pessoa vira "pessoal da/do {nome}" e "com vocês"; horários só da agenda real.
- Campos do lead `pessoa` e `observacao` (PATCH `/api/leads/<id>` e ficha do lead), `tem_chatbot` (MCP e ficha).
- Testes: `painel/test_banco_abordagens.py` (32), ajustes em `test_estrategia.py` e `test_painel.py`.

## Para o Nilton decidir (ficou conservador)
Sem cases, Perfil Google escala, Instagram e e-mail só de referência, sem indicação no D0, sem reabrir lead depois de 30 dias sem o Nilton.

## Como aplicar
Revisar e juntar o PR; depois atualizar o Prospecta do PC. Ao subir, o painel migra os textos sozinho e guarda os antigos.
