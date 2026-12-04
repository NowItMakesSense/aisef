# Plano 0.19: receitas de skills por fase e prévia obrigatória para aprovar a UI

Aprovado pelo usuário em 2026-12-02 ("implemente o plano"). Branch `feat/v0.19`.

## 1. Estado

Legenda: `[x]` feito, `[~]` em andamento, `[ ]` a fazer, `[u]` depende do usuário.

| Ordem | ID | Tarefa | Estado |
|---|---|---|---|
| 1 | P-01 | Sonda de UI não quebra quando um clique navega para outra página | `[x]` |
| 2 | P-02 | Receita por modo: fases em ordem, skill e comando de cada fase, quando passar à próxima | `[x]` |
| 3 | P-03 | Captura do "antes" no começo da fatia | `[x]` |
| 4 | P-04 | **Prévia obrigatória depois de gerar a UI, com aprovação do usuário** | `[x]` |
| 5 | P-05 | Pedir mudança na prévia vira retrabalho rastreado | `[x]` |
| 6 | P-06 | Sugestão de modo na fase de fatias, sempre confirmada | `[x]` |
| 7 | P-07 | Piloto numa fatia de UI real do HireMe | `[~]` |

**Regras desta versão:**
- Nada de push, PR ou merge sem o usuário pedir na sessão.
- O HireMe só é lido, salvo pedido explícito.
- A 0.19 parte da branch local `feat/v0.18-release`, ou da `main` depois que o usuário publicar a 0.18 (decisão dele).

## 2. O que o usuário pediu

1. **Proposta 1:** o agente de frontend deixa de receber "uma skill e uma lista de apoio" e passa a seguir uma **receita**. Cada tipo de trabalho (componente, página, recriar design, animação, 3D) tem fases em ordem, com a skill e o comando certos em cada fase.
2. **Prévia sempre:** depois de gerar uma página, um componente ou qualquer mudança de interface, o AISEF **mostra a prévia das alterações e espera a aprovação do usuário**. Sem aprovação, a fatia não segue para validação nem é concluída.
3. **Avaliar as outras propostas** e trazer só o que ajuda nisso.

## 3. Avaliação das outras propostas

| Proposta | Entra? | Por quê |
|---|---|---|
| Sonda não quebrar com navegação (bug achado no painel do HireMe) | **Sim, P-01, primeiro** | A prévia usa as capturas da sonda; com o bug, qualquer app com mais de uma página fica sem prévia |
| Pior caso (`break-ui`) antes da prova | **Sim, como fase "estressar" da receita** | Achou o estouro do hash no painel do HireMe; é parte natural da receita, não tarefa separada |
| Sonda rápida durante o trabalho | **Sim, dentro da fase "construir"** | Sai barato (`--widths 375,768,1440 --no-zoom` já existe; 11 s contra 18 s no HireMe). Só documentar na receita; nenhum código novo |
| Aprovação visual **antes** do código (esboço) | **Parcial: opcional, recomendada em `recreate`** | A prévia depois de gerar (P-04) cobre o pedido do usuário. O esboço antes evita retrabalho grande quando se recria um design de referência; nos outros modos é custo sem retorno |
| Sugestão de modo | **Sim, simples, P-06** | Sem modo, a receita não é usada. Sempre confirmada: o protótipo errou a T-035 do HireMe (segurança, marcada como página) |
| Medir qual receita passa de primeira e aprender | **Só o registro, sem o aprendizado** | O relatório já precisa dizer quais fases foram feitas (P-02). Propor ajuste de receita a partir de dados exige amostra que ainda não existe; fica para depois |

## 4. Decisões (confirme ou troque)

### D1. Receita em fases

Seis fases, sempre nesta ordem: **entender → (esboçar) → construir → estressar → refinar → provar**. Depois vem a **prévia para aprovação** (D3), e só então a validação.

| Fase | `component` | `page` | `recreate` | `motion` | `3d` |
|---|---|---|---|---|---|
| **Entender** | inventário de componentes dos tokens: reusar antes de criar; captura do "antes" (P-03) | UI/UX Pro Max: padrão de UX do setor e da stack; captura do "antes" | captura da referência e do "antes"; `emil-design-eng`: o que faz a referência funcionar | `animate`: deve animar? para quê? | img2threejs: especificação da peça a partir da imagem |
| **Esboçar** (opcional) | — | — | **recomendado:** esboço estático ao lado da referência, aprovado pelo usuário antes de construir | — | — |
| **Construir** | código dentro dos tokens; sonda rápida a cada iteração do layout | código dentro dos tokens; sonda rápida | código dentro dos tokens, sem logo, marca, texto ou imagem de terceiros; sonda rápida | GSAP ou CSS, só transform e opacity; prefers-reduced-motion | geração por etapas; alternativa estática |
| **Estressar** | `break-ui` (ou a lista mínima do pior caso) | `break-ui` | `break-ui` | `animation-performance` | carga sob demanda; sem WebGL |
| **Refinar** | Impeccable `typeset` e `polish` | Impeccable `layout` e `polish`; `emil-design-eng` nos detalhes | `emil-design-eng` contra a referência | `review-animations` | — |
| **Provar** | sonda completa + Impeccable `audit` | sonda completa + `audit` | sonda completa + referência lado a lado | sonda completa (UI-MOTION) | captura da cena + sonda |

- **Modos combinados** juntam as receitas sem repetir fase. Exemplo, `page` + `motion`: entender das duas; construir; estressar das duas; refinar das duas; provar uma vez.
- **Fatia de UI sem modo** recebe a receita mínima: construir → estressar → refinar com o Impeccable → provar.
- **Lista mínima do pior caso**, quando o `break-ui` não está instalado:
  - texto de 80 caracteres;
  - sequência sem espaço (hash, URL, e-mail);
  - 0, 1 e 100 itens;
  - número enorme;
  - campo ausente.

**Precedência** quando duas skills discordam:
1. tokens de design;
2. piso de qualidade (Impeccable `craft-floor`) e sonda;
3. skill do modo;
4. skills de apoio.

O que perde vira proposta ao usuário, dentro da prévia.

**Contexto:** cada fase diz qual arquivo de referência da skill carregar (ex.: Impeccable `reference/layout.md`), não a skill inteira.

### D2. Skill ausente não trava

A fase sai como "pulada: skill X ausente" e segue com a regra mínima da fase. O aviso `DESIGN-SKILL-ABSENT` continua.

### D3. Prévia obrigatória depois de gerar

Vale para **toda fatia que toca UI**, com ou sem modo.

**Quando:** no fim da fase "provar", antes de o executor entregar o relatório. A fatia passa a `executed` só com a prévia gerada; passa a `validated` só com a prévia aprovada.

**O que a prévia mostra** (um HTML offline em `.aisef/reports/ui/<T>/preview/index.html`):
1. **Antes × depois** de cada rota declarada, lado a lado, em 375, 768 e 1440 px. O "antes" vem da fase "entender" (P-03); tela nova mostra "tela nova".
2. **Pior caso:** as capturas da fase "estressar".
3. **O que mudou no código:** a lista de arquivos com as linhas mudadas e o resumo do diff (sem o código inteiro).
4. **Como a sonda viu:** o resumo e o link para a prancha de provas.
5. **Propostas fora dos tokens:** o que alguma skill sugeriu e a precedência barrou. O usuário aprova a mudança do design ou descarta.
6. **Decisão:** aprovar, ou pedir mudança com comentário.

**Como chega ao usuário:**
- O orquestrador pede a aprovação no Approval Center (tipo novo `ui_preview`) e mostra no chat o resumo e o caminho do HTML.
- Em sessão remota ou no celular, envia o arquivo da prévia.
- O painel liga a prévia na gaveta da fatia e mostra "esperando você".

**No check:**
- `UI-PREVIEW-MISSING` (erro): fatia de UI `executed` sem a prévia gerada.
- `UI-PREVIEW-UNAPPROVED` (erro): fatia de UI `validated` ou `completed` sem a aprovação do usuário, ou aprovada sobre arquivos que mudaram depois (hash das capturas e do diff).

**Modo contínuo:** a prévia sempre para e espera. Nunca é aprovada pelo agente.

### D4. Pedido de mudança é retrabalho rastreado

"Pedir mudança" registra o comentário e volta a fatia para `in_progress`, com tentativa nova. O retrabalho conta no painel (V-04: execuções repetidas). A nova prévia mostra a anterior para comparar.

### D5. Sugestão de modo, sempre confirmada

Na fase de fatias, o orquestrador sugere o modo pelo título, pelo objetivo, pelos arquivos e pela referência anexada, e mostra o motivo. O usuário confirma ou troca. Sugestão de baixa confiança vira pergunta direta. Fatia que não toca UI não recebe sugestão.

## 5. Tarefas

### P-01: sonda não quebra com navegação

- **Problema:** na fila do painel do HireMe, a sonda clicou em "Histórico", a página navegou, o script dela sumiu e a execução parou com `TypeError: ... reading 'sig'`, sem relatório.
- **Arquivos:** `core/ui_probe.py` (`clicks`, `declared`), `core/ui_probe.js`.
- **Correção:** depois de cada clique, conferir se a URL mudou ou se a sonda sumiu. Se sim, contar como "faz algo" (não UI-DEAD), registrar `navigates_to` e recarregar a rota. Um clique nunca derruba a execução inteira.
- **Testes:** fixture com link para outra página do mesmo site; a sonda termina, o relatório tem a navegação e não acusa UI-DEAD.
- **Pronto quando:** a fila do HireMe, com os links, é sondada inteira.

### P-02: receitas no catálogo, no pacote e no relatório

- `core/design-skills.v0.1.json` → `design-skills.v0.2.json`. Cada modo ganha `recipe`, uma lista de fases com: `phase`, `skill` (ou `null`), `command`, `reference` (arquivo da skill), `rule` (regra mínima sem a skill), `gate` (quando passar) e `evidence`. Mais a receita mínima para fatia sem modo.
- `core/aisef_ui.py`: `recipe_for(task)` mescla os modos, tira fases repetidas e marca a skill instalada ou ausente.
- `core/aisef_context.py`: `mandatory.ui.recipe` (as fases prontas) e `mandatory.ui.precedence`. Continua sem o texto das skills.
- `tools/gen_agents.py` (`UI_PROCESS`), para `frontend` e `implementer`:
  - siga a receita do pacote em ordem;
  - registre cada fase no relatório;
  - não pule fase sem motivo;
  - termine com a prévia (P-04).
- `core/agents/prompts/frontend.md`: a lista de skills por modo dá lugar a "siga `mandatory.ui.recipe`".
- `core/execution-report.schema.v0.1.json`: `ui_recipe` opcional, com `[{phase, status: done|skipped, reason, evidence_ids}]`.
- `core/check_rules_5.py`: `UI-RECIPE-SKIPPED` (aviso), quando uma fase da receita ficou de fora sem motivo.
- `skills/aisef-design/SKILL.md`, `skills/aisef-feature/SKILL.md`: a tabela de receitas.
- **ADR 0037:** receita por fase e precedência.
- **Testes** (`test_design_recipes.py`):
  - receita certa por modo;
  - mescla de dois modos sem fase repetida;
  - fatia sem modo recebe a receita mínima;
  - skill ausente vira fase pulada com a regra mínima;
  - o pacote não traz texto de skill;
  - prompt gerado cita a receita;
  - `UI-RECIPE-SKIPPED` dispara e não dispara nos casos certos.

### P-03: captura do "antes"

- `ui_probe.py snapshot --project . --task <T>`: abre as rotas declaradas em 375, 768 e 1440 px e grava `.aisef/reports/ui/<T>/before/` com hash, antes da primeira edição.
- A receita põe o snapshot na fase "entender".
- Rota que ainda não existe fica marcada "tela nova".
- **Testes:** snapshot de fixture; rota inexistente vira "tela nova"; hash gravado.

### P-04: prévia obrigatória e aprovação

- `core/ui_preview.py` (novo; segue o padrão do `ui_board.py`): monta `.aisef/reports/ui/<T>/preview/index.html` com o antes × depois, o pior caso, o diff resumido, o resumo da sonda, as propostas fora dos tokens e o manifesto com os hashes.
- **Approval Center:** tipo novo `ui_preview`:
  - `approval-request.schema`;
  - `aisef-approve` mostra a prévia, as capturas e as propostas;
  - a decisão é `approve` ou `request_changes` com comentário.
- **Orquestrador** (`skills/aisef/SKILL.md`):
  - depois do executor de uma fatia de UI, abre o pedido e mostra a prévia;
  - em sessão remota, envia o arquivo;
  - a validação só segue com a prévia aprovada.
- **Painel:**
  - a gaveta da fatia ganha "Prévia para aprovar";
  - a fatia aparece em "esperando você";
  - o campo `ui_preview` é opcional no `panel-data`.
- **Check:**
  - `UI-PREVIEW-MISSING` (erro);
  - `UI-PREVIEW-UNAPPROVED` (erro), que também cobre aprovação de prévia cujos hashes não batem mais com os arquivos.
- **Modo contínuo** (`next`): a prévia é ponto de parada obrigatório, como as aprovações reforçadas.
- **ADR 0038:** a UI só é validada depois que o usuário vê e aprova a prévia.
- **Testes** (`test_ui_preview.py`):
  - a prévia tem todas as seções;
  - tela nova sem "antes";
  - a aprovação libera a validação;
  - sem aprovação, `UI-PREVIEW-UNAPPROVED`;
  - captura alterada depois da aprovação é acusada;
  - o modo contínuo para na prévia;
  - o HTML abre offline e passa na própria sonda em 375 px.

### P-05: pedido de mudança vira retrabalho

- `request_changes` grava o comentário no log, volta a fatia para `in_progress` com `attempt + 1`, e o próximo pacote de contexto traz o comentário em `mandatory.ui.feedback`.
- A nova prévia mostra a versão anterior e a atual.
- O painel conta a volta como retrabalho.
- **Testes:**
  - o comentário chega ao pacote;
  - a tentativa sobe;
  - a prévia nova compara com a anterior.

### P-06: sugestão de modo

- `aisef_ui.suggest_modes(task)` devolve os modos, o motivo e a confiança: títulos com "tela", "página" ou "painel" sugerem `page`; "botão", "tabela" ou "formulário", `component`; "recriar" ou uma referência anexada, `recreate`; "animação" ou "ao rolar", `motion`; "3D", `3d`.
- A `aisef-feature` mostra a sugestão e pede confirmação; baixa confiança vira pergunta.
- **Testes:** os casos do protótipo, incluindo o erro da T-035 (deve sair como pergunta, não como modo decidido).

### P-07: piloto no HireMe `[u]`

Uma fatia de UI real escolhida pelo usuário, feita com receita e prévia. Candidata: o estouro do hash e da URL no painel de aprovação no celular, achado pela sonda (116 px a mais em 375 px).

- Só com pedido explícito.
- Antes, atualizar o plugin no HireMe e ativar o `ui-verifier` lá (decisões do usuário).

## 6. Custos e riscos

| Risco | Mitigação |
|---|---|
| Mais passos por fatia | Cada fase carrega só a referência dela; o esboço é opcional; a sonda rápida é curta |
| A prévia atrasa a entrega | É o pedido do usuário. A prévia é gerada sem modelo, a partir das capturas que a sonda já faz, e o painel mostra a fatia em "esperando você" |
| App que não roda localmente fica sem prévia | O check acusa `UI-PREVIEW-MISSING` com o motivo; a exceção é decisão do usuário (`.aisef/ui-probe.ignore.json` não serve para isso) |
| Prévia aprovada e código mudado depois | Hash das capturas e do diff; a mudança invalida a aprovação |
| Sugestão de modo erra | Sempre confirmada; baixa confiança vira pergunta |

## 7. Fechamento de cada tarefa

- Teste no `run_tests.py`.
- CHANGELOG.
- Linha em `docs/reference/maturity.md`.
- ADR (P-02 e P-04).
- `python tools/gen_agents.py`.
- Contagem de regras nos 3 READMEs.
- Commit local e parar: push, PR e merge só com pedido do usuário.

## 8. Retomada

- P-01 a P-06 feitos em 2026-12-02 na `feat/v0.19`, suíte inteira verde, sem commit.
- P-07 em andamento (2026-12-03): no HireMe, projeto migrado, `ui-verifier` ativo, fatia `T-MAINT-007` (hash e URL estourando no painel em 375 px) corrigida em `panel-html.ts`, sonda limpa, testes do HireMe verdes. Prévia em `.aisef/reports/ui/T-MAINT-007/preview/index.html`, pedido `UIP-T-MAINT-007-1-r3` **esperando o usuário**.
- Servidor de exemplo do piloto: `packages/mcp-server/.aisef-demo-panel.ts` no HireMe (porta 8790), apagar no fim.
- Achados do piloto já corrigidos no AISEF: diff da prévia filtrado pelo escopo; pedido refeito substitui o pendente.
