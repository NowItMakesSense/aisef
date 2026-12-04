---
name: aisef-approve
description: 'Approval Center do AISEF - leva ao usuario cada decisao que so ele pode tomar (aprovacao de plano, autorizacao de escopo, operacao, aprovacao reforcada, operacao Git, decisao arquitetural, mudanca de escopo, aceite de feature), mostrando impacto, diff, testes, rollback e riscos, e registra a decisao com auditoria. Use quando o Execution Gateway negar ou pedir aprovacao, quando um plano/blueprint/ADR precisar de OK, ou quando o usuario disser "aprovar", "autorizar", "aceitar a feature", "o que esta pendente".'
---

# aisef-approve

CORE = `<skill-dir>/../../core`. Schemas: `approval-request.schema.v0.1.json` (o pedido) e `authorization.schema.v0.1.json` (o que um escopo ou uma aprovacao reforcada gera). Exemplos validos: gere o demo (`python -I CORE/make_demo_project.py <tmp>/demo`) e veja `approvals/` e `authorizations/`.

**Voce nunca decide.** So o usuario decide; o registro da decisao passa pelo prompt nativo de permissao do Claude Code, que voce nao consegue responder.

## 1. Monte o pedido -> `.aisef/approvals/APR-NNN.json` com `status: "pending"`
Escreva o rascunho num arquivo temporario fora de `.aisef/` e registre com um unico comando, que valida contra o schema, anexa o evento `approval_requested` e grava o pedido ja com `audit.requested_event_ref` apontando para ele (nada e gravado se algo falhar; id existente nao e sobrescrito):
```
python -I CORE/aisef_project.py request --project . --file <rascunho.json>
```
Um pedido por decisao (`request_type`):
- `plan_approval`, `scope_authorization`, `operation_approval`, `reinforced_approval`, `git_operation`, `architecture_decision`, `scope_change_decision`, `feature_acceptance`, `ui_preview`.
- `ui_sketch` (0.20): mostre a prancha (`.aisef/reports/ui/<T>/sketch/index.html`: referencias, os tokens aplicados e as variantes) e registre a escolha com `decide --choice select_option --option <variante> --note "<o que mudar>"`. O codigo da tela so comeca depois disso.
- `ui_preview` (0.19): mostre o resumo e o caminho da prévia (`ui_preview.path`, HTML offline) e, em sessão remota ou no celular, envie o arquivo. Leia as propostas fora dos tokens. Pergunte as quatro coisas da prévia (está certa, está bonita de 1 a 5, parece com a referência e o esboço, o que mudaria) e registre com `--rating <1-5>` e `--aspects "cor apagada,muito denso"` (0.20): quando os aspectos se repetem ou a nota média cai, o `next` propõe revisar os tokens. Decisão: `approve` ou `request_changes` com `--note` (obrigatório): o comentário volta ao executor como nova tentativa. Nunca aprove pelo usuário, nem no modo contínuo.
- **Git: um pedido por operacao** (`git.operation`: `commit`, `push`, `pull_request`, `merge`, `release_publish`, `force_push`, `history_rewrite`, `branch_delete`). Aprovar commit nao cobre push, PR, merge nem release. Abrir PR (`gh pr create`) e `pull_request`, nao `operation_approval`.
- `presented`: arquivos afetados, `diff_ref`, testes, impacto, rollback, justificativa, requisitos e evidencias. **Nunca valores de segredo**, so o nome do recurso. `evidence_ids` e obrigatorio, mas pode ser `[]`: quando houver, use ids que ja existem (o `event_id` do evento no log, ex.: o `E2` do `evidence_recorded` gravado pelo `detect`, ou o id de uma evidencia de relatorio). Nao invente id.
- `feature_id`: obrigatorio, exceto em `architecture_decision` de **nivel de projeto** (ex.: adotar o estilo de arquitetura na discovery, antes de existir feature). Nesse caso, omita o campo.
- `blocks`: o que fica bloqueado e se o trabalho independente continua.
- `architecture_decision`: pelo menos 2 opcoes com impactos e riscos, mais recomendacao fundamentada.
- `reinforced_approval` (producao, destrutivos em staging, force push, reescrita de historico, apagar branch): diff ou plano exato, impacto, rollback, justificativa, risco medio ou maior, validade de no maximo 30 minutos, uso unico, e a `operation` **exata** (o comando literal que sera executado).
Valide com **aisef-check** antes de mostrar. Criar o pedido pendente nao abre prompt; alterar um pedido existente abre.

## 2. Apresente ao usuario (AskUserQuestion)
Resuma em linguagem direta o que sera feito, por que, o impacto, o rollback e os riscos, citando o arquivo do pedido. Opcoes: aprovar, recusar, pedir mudancas (e, em decisao arquitetural, uma opcao por alternativa). Em reforcadas e operacoes Git destrutivas, peca as tres confirmacoes: impacto lido, rollback lido, diff revisado.

## 3. Registre a decisao (um unico comando, abre o prompt nativo)
Para escopo ou reforcada aprovados, escreva antes o rascunho da autorizacao num arquivo temporario fora de `.aisef/` (mesmo formato do demo, sem `status`/`granted_*`).
```
python -I CORE/aisef_project.py decide --project . --request APR-NNN --choice approve \
    [--option OPT-A] [--note "..."] [--ack impact_read,rollback_read,diff_reviewed] [--authorization <rascunho.json>]
```
O comando valida tudo contra os schemas antes de gravar, gera a autorizacao (escopo `active` ou reforcada `approved`), anexa `approval_granted`/`approval_rejected` e `authorization_granted` com ator `user`, e preenche `audit.decided_event_ref`. Pedido decidido nao muda: para mudar, crie outro pedido.
Aprovar `reinforced_approval` ou `git_operation` de `force_push`, `history_rewrite` ou `branch_delete` **exige** `--authorization` com um rascunho `kind: "reinforced"` cuja `operation` e identica a `operation.operation` do pedido (e mesma feature e tarefa); sem isso o `decide` recusa e nada e gravado, porque um pedido aprovado sem autorizacao reforcada nao libera nada no gateway. Recusar nao exige autorizacao.

## Ferramenta MCP que pede aprovacao a cada chamada
Quando o gateway perguntar por uma ferramenta MCP, ofereca ao usuario (AskUserQuestion) confiar nela por ate 7 dias,
em vez de aprovar chamada a chamada: so a ferramenta, um glob do servidor (ex.: `mcp__github__get_*`, so leitura) ou
nada. Com a escolha, um comando, que abre o prompt nativo e vai para o log:
```
python -I CORE/aisef_mcp.py trust --project . --tool <nome ou glob>[,<outro>] [--days N] [--reason "..."]
```
Ferramenta que executa codigo ou comandos exige `--allow-code-execution` e um aviso claro do risco. Revogar:
`aisef_mcp.py revoke --id MCP-NNN`; ver as ativas: `aisef_mcp.py list`.

## 4. Depois
- Escopo ativo: o gateway libera as operacoes cobertas (recurso + ambiente + validade) sem novo prompt.
- Reforcada: repita **exatamente** a `operation` aprovada. O gateway ainda pede a confirmacao nativa uma vez. Um prefixo `cd <raiz do projeto> &&` ou `cd <raiz do projeto>;` e ignorado na comparacao (inclusive no estilo Git Bash, `/c/...`); `cd` para outro diretorio ou qualquer comando a mais faz a operacao deixar de ser a aprovada.
- `feature_acceptance` aprovado: a feature fecha, mas commit, push, merge e release continuam pedindo aprovacao propria.
- Para listar pendencias: `python -I CORE/aisef_project.py next --project .` (acoes `await_decision`, com o que cada pedido bloqueia), os arquivos em `.aisef/approvals/` com `status: "pending"` ou a aba Aprovacoes do **aisef-panel**.
