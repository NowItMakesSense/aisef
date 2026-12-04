# ADR 0037: a fatia de UI segue uma receita em fases, com precedência fixa entre skills

- **Status:** aceito
- **Data:** 2026-12-02

## Contexto

Na 0.18 o agente de frontend recebia "a skill do modo e uma lista de apoio" e decidia sozinho a ordem. O resultado variava: pior caso esquecido, refinamento antes do layout firmar, skill de apoio contradizendo os tokens sem que ninguém visse.

## Decisão

1. **Receita por modo** em `core/design-skills.v0.2.json`: fases sempre na ordem entender → (esboçar) → construir → estressar → refinar → provar. Cada fase diz a skill (ou nenhuma), o comando, o arquivo de referência da skill a carregar (só ele), a regra mínima sem a skill, o portão e a evidência.
2. **Modos combinados** juntam as receitas sem repetir fase; fatia de UI sem modo recebe a receita mínima (construir, estressar, refinar, provar).
3. **Skill ausente não trava:** a fase segue com a regra mínima e o aviso `DESIGN-SKILL-ABSENT` continua.
4. **Precedência:** tokens de design; piso de qualidade e sonda; skill do modo; apoio. O que perde vira proposta ao usuário, dentro da prévia (ADR 0038).
5. O executor registra as fases em `ui_recipe` no Execution Report; fase faltando ou pulada sem motivo gera o aviso `UI-RECIPE-SKIPPED`.
6. Na fase de fatias, o modo é sugerido (`aisef_ui.suggest_modes`) e sempre confirmado pelo usuário; confiança baixa vira pergunta.

## Consequências

- Mais passos por fatia, compensados por carregar só a referência de cada fase e pela sonda rápida (3 larguras, sem zoom) durante a construção.
- O aviso não bloqueia: relatório de antes da 0.19, sem `ui_recipe` e sem modo, não é cobrado.
