# ADR 0034: UI declarada, provada num navegador real e verificada por quem não a fez

- **Status:** aceito
- **Data:** 2026-11-28

## Contexto

O usuário relatou que o agente `frontend` entregava componentes que não se adaptavam a outras larguras, com conteúdo escondido ou inalcançável, e sem teste de usabilidade. O exemplo foram pílulas que deveriam ser arrastáveis e não eram. A evidência exigida eram capturas em três larguras e um scan de cores e fontes, e quem declarava a checagem de acessibilidade era o próprio executor. O `a11y-architect` revisa lendo código. Ninguém abria a tela, mudava a largura, rolava, arrastava e usava o teclado.

## Decisão

Três camadas, nesta ordem:

1. **Ferramenta determinística (`core/ui_probe.py`).** Abre a tela num Chrome headless pelo DevTools Protocol, num cliente só com a biblioteca padrão, sem dependência nova. Passa por 320, 375, 768, 1024 e 1440 px, com toque emulado até 480 px e zoom de 200%, e mede 13 regras.
   - Cada achado vem com captura recortada e contornada; cada gesto, com antes e depois. O SHA-256 de cada captura fica no relatório.
   - A sonda só abre endereço local sem `--allow-remote` e não clica em envio de formulário, link externo nem ação destrutiva.
2. **Processo do executor (V-06).** A tarefa de UI declara `ui_behavior` antes de codar: rotas, larguras, overflow, gestos e estados. O `frontend` e o `implementer` seguem regras fixas e entregam com a sonda anexada e sem achado medium ou pior (`UI-PROBE-MISSING`, `UI-PROBE-DIRTY`).
3. **Verificador independente (V-07).** O papel `ui-verifier` é avaliador, sem ferramenta de edição.
   - Roda a sonda de novo, com saída própria, procura o que não foi declarado e descreve a usabilidade em passos, com captura de cada passo.
   - Monta a prancha de provas (`ui_board.py`), que o painel liga na gaveta da fatia.
   - O check recusa: fatia de UI validada sem o `APPROVE` ou `WARNING` dele (`UI-VERIFY-MISSING`); verificação que reaproveita a sonda do executor ou é assinada por quem executou (`UI-VERIFY-SELF`); captura alterada depois do relatório (`UI-EVIDENCE-TAMPERED`).

O `ui-verifier` é `tier: extended`. Um projeto só de backend não o carrega. A primeira feature com fatia de UI declarada cria o rascunho do contrato, e ativá-lo é decisão do usuário, como em todo agente.

Tudo vale para tarefa com `ui_behavior`. As tarefas entregues antes do processo não passam a falhar; as abertas sem declaração recebem o aviso `UI-BEHAVIOR-MISSING`.

## Consequências

- Cada fatia de UI custa mais: a sonda leva de 10 a 60 s por rota, e o verificador é mais um agente. A sonda faz o grosso sem modelo, e o agente só investiga o que ela não mede.
- Exceção legítima da WCAG (tamanho que representa dado, com alternativa na mesma tela) vai em `.aisef/ui-probe.ignore.json`, com motivo visível no relatório e conferido pelo verificador.
- Falso positivo da sonda trava fatia boa. Mitigações: nível de certeza por achado; só medium ou pior suja a entrega; o `ignore` com motivo; e a calibração feita no painel do AISEF, que caiu de 63 achados para 3 reais.
- Sem Chrome ou Edge na máquina, a sonda sai com erro, nunca com "ok". O CI já tem o Chrome.
