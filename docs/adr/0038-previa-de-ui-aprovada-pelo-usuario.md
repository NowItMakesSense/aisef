# ADR 0038: a UI só é validada depois que o usuário vê e aprova a prévia

- **Status:** aceito
- **Data:** 2026-12-02

## Contexto

A sonda de UI e o `ui-verifier` provam que a tela não quebra, mas não que é a tela que o usuário queria. O usuário pediu para ver toda mudança de interface antes de ela seguir.

## Decisão

1. **Antes:** na fase "entender", `ui_probe.py snapshot` grava as rotas declaradas em 375, 768 e 1440 px; rota que ainda não existe fica "tela nova".
2. **Prévia:** no fim da fase "provar", `ui_preview.py build` monta `.aisef/reports/ui/<T>/preview/index.html`, offline: antes × depois, pior caso, diff resumido, resumo da sonda, propostas fora dos tokens e, a partir da 2ª tentativa, a anterior e o pedido do usuário. O manifesto guarda o hash de cada captura e do conteúdo de cada arquivo mudado.
3. **Aprovação só do usuário:** pedido `ui_preview` no Approval Center. Aprovar libera a validação; pedir mudança exige comentário, volta a fatia para `in_progress` com tentativa nova e leva o comentário ao próximo pacote (`mandatory.ui.feedback`).
4. **Check:** `UI-PREVIEW-MISSING` (fatia de UI entregue sem prévia) e `UI-PREVIEW-UNAPPROVED` (validada sem aprovação, com aprovação de outra prévia, ou com captura ou código mudados depois). Vale para fatia com `ui_behavior`; fatia já concluída sem prévia nenhuma é de antes da 0.19 e não é cobrada.
5. **Modo contínuo:** a prévia é ponto de parada; o `next` não manda validar a fatia sem a prévia aprovada e intacta.

## Consequências

- App que não roda localmente fica sem prévia e o check acusa; a exceção é decisão do usuário.
- O hash do conteúdo sobrevive a commit, mas qualquer edição depois da aprovação pede nova prévia.
