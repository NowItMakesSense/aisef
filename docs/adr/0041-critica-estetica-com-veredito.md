# ADR 0041: um crítico de design julga a estética antes de o usuário ver

- **Status:** aceito
- **Data:** 2026-12-03

## Contexto

A sonda, o `ui-verifier`, os revisores e o validador são funcionais por desenho ("veredito, nunca opinião"). Ninguém respondia se a tela estava bonita e fiel à referência. O usuário era o primeiro a julgar, na prévia, já com o código pronto.

## Decisão

1. **Agente `design-critic`** (avaliador, só lê). Dá nota de 1 a 5, com captura, em sete eixos:
   - fidelidade à referência e ao esboço;
   - hierarquia;
   - ritmo;
   - tipografia;
   - cor;
   - consistência;
   - "sem cara de template".
2. **Veredito:**
   - **APPROVE:** todos os eixos com 3 ou mais e média de 3,5 ou mais;
   - **WARNING:** todos os eixos com 3 ou mais;
   - **BLOCK:** algum eixo abaixo de 3. A fatia volta ao executor antes de incomodar o usuário.
3. **Ordem:** o `next` só leva a prévia ao usuário com o parecer APPROVE ou WARNING (`critique.json`). No check, fatia validada sem o parecer dá `UI-CRITIQUE-MISSING`.
4. **A prévia pergunta o gosto:**
   - está certa?
   - está bonita? (nota de 1 a 5)
   - parece com a referência e o esboço?
   - o que você mudaria?

   A nota e os aspectos ficam registrados (`--rating`, `--aspects`). O risco do pedido sobe para medium quando há proposta fora dos tokens ou WARNING do crítico.
5. **O gosto acumulado volta para os tokens.** O `next` propõe revisá-los (`design_review_due`) quando acontece qualquer um destes:
   - 3 ou mais propostas fora dos tokens;
   - o mesmo aspecto em 2 ou mais decisões;
   - nota média abaixo de 3.

   A revisão é sempre decisão do usuário.
6. **Slop visual pela tela renderizada.** A sonda coleta sinais de template:
   - tudo em card;
   - ícone em círculo;
   - grade de 3 idêntica;
   - gradiente roxo;
   - sombras pesadas;
   - botões sem hierarquia.

   O `slop_report` e o crítico usam esses sinais. Com tokens, a checagem no aceite fica ligada por padrão.
7. **Taste em tela de app, só no esboço.** Respeita a decisão da 0.18, porque a Taste destoava em tela de app: ela propõe variantes e a escolha do usuário manda. Revê a ADR 0035.

## Consequências

- Um passo a mais (um agente que só lê) por fatia de UI; em troca, o usuário recebe telas já julgadas.
- Nota estética é subjetiva. Por isso cada nota exige captura, e o desacordo entre o crítico e o usuário vira dado para a revisão dos tokens.
