# Estratégia de vendas (fonte das mensagens)

Método do usuário, em 7 etapas: encontrar, abordar, criar conexão, descobrir o problema, conduzir, apresentar, fechar, fazer follow-up e pós-venda. É a fonte dos textos em `painel/roteiros.py` e das regras do prompt da IA. Se este documento mudar, atualize `roteiros.py`, suba `ROTEIROS_VERSAO` e rode os testes (`painel/test_estrategia.py`).

## 1. Primeiro contato (o que o painel envia sozinho)

Atualizado com o banco de abordagens (`painel/banco_abordagens.json`) e o playbook do Star-Lord v1.4.

- **D0 é só a saudação do Nilton:** "Oi, [Nome]! Bom dia, aqui é o Nilton, da SITH.IA. Tudo bem com você?" (sem nome da pessoa: "Oi, pessoal da [empresa]! ... Tudo bem com vocês?"). Sem link, sem preço, sem pitch, sem anexo, sem emoji. Nunca "por aqui está tudo bem".
- **O gancho vem depois que a pessoa responde** (quem escreve é a IA, com 3 a 5 exemplos do banco como guia): observação verificável + uma pergunta + "Se não quiser receber, é só avisar." `{gancho}` faz o elogio sem inventar (cita avaliações só com nota 4,2+).
- Onde achar: Google Maps, Instagram, comércio local. O painel só envia por WhatsApp.
- Janelas de envio: dias úteis, 9h às 12h e 14h às 18h (Brasília). Sem almoço, sem noite, sem fim de semana.
- Campos do lead usados nas mensagens: `pessoa` (primeiro nome de quem decide), `observacao` (fato verificável sobre o negócio) e `tem_chatbot` (marcado sozinho quando a resposta parece robô).

## 2. Relacionamento (a IA)

- Conversa humana, sem script decorado. Pergunta, comentário, pergunta; sem interrogatório.
- Confiança: mostrar trabalho feito, nunca prometer. Entender o negócio: o que vende e de onde vem cliente.
- Objetivo: o cliente gostar de falar com você.

## 3. SPIN (a IA e o banco de perguntas por segmento)

Situação (como funciona hoje), Problema (o que incomoda ou falta), Implicação (quanto isso custa), Necessidade (a pessoa diz a solução). O banco de perguntas de cada segmento está em `estrategia` (linhas `S —`, `P —`, `I —`, `N —`) e a IA o recebe junto do lead.

## 4. Sim ou Sim

Nunca perguntar "você quer comprar?". Quem conduz controla o próximo passo: com interesse, a IA oferece **dois horários** da agenda para uma chamada de 15 minutos. Só confirma depois que a reserva entra na agenda.

## 5. Apresentar e vender (na chamada, com o humano)

Mostrar na tela, não descrever. Valor: site = mais cliente. Falar preço com segurança, sem pedir desculpa. Proposta: escopo + prazo + forma de pagamento. Justificar R$ 1.000 / R$ 2.000+ (retorno x custo). "Está caro": comparar com o que ele ganha. "Vou pensar": achar a objeção real. Fechar: próximo passo + entrada/sinal.

**A IA nunca oferece preço nem promete prazo.** Só se o lead perguntar, e sempre como "a partir de" com o valor da tabela aprovada (a base do agente); sistema, app, desconto e fora da tabela vão para o Nilton. Depois, convida para a chamada de 15 a 20 minutos com dois horários.

## 6. Follow-up

- **D3 a D5:** um toque leve, só para quem não respondeu à saudação. **D7 a D10:** encerramento cordial e ponto final (sem terceiro toque). O dia exato de cada conversa é sorteado de forma estável dentro da faixa.
- **48 h:** um toque só, para fio que já respondeu e esfriou (nossa última mensagem tem de 48 h a 5 dias, o Nilton não assumiu, não há reunião marcada nem pedido de parar). Depois de 5 dias, fica para o Nilton decidir.
- Sempre algo novo, nunca "e aí?". Para quando o lead responde, pede para parar, ou fecha. Reabrir depois de 30 dias só com motivo novo e o Nilton autorizando.
- Entradas do banco marcadas `deve_escalar`, `requer_condicao`, `bloqueado_ate` ou `depende_aprovacao_nilton` nunca saem sozinhas.

## 7. Pós-venda (vai para Clientes e Tarefas)

Entrega como experiência, manter contato depois do site no ar, pedir indicação no momento certo, novos projetos do mesmo cliente (upsell), virar recorrência (manutenção/mensalidade) e montar a carteira de clientes. Alimenta o design de **Clientes fechados** (recorrência, indicações) e **Tarefas e retornos** (pedir indicação, oferecer manutenção).
