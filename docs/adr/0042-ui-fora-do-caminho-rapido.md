# ADR 0042: mudança de interface não passa pelo caminho rápido nem escapa dos portões

- **Status:** aceito
- **Data:** 2026-12-03

## Contexto

No piloto da 0.19, o conserto do painel do HireMe foi criado pelo caminho rápido. Sem `ui_behavior`, uma tarefa de UI pulava a sonda, a prévia e o verificador, com só um aviso. E dava para codar UI sem nenhuma autoridade de design aprovada.

## Decisão

1. A triagem leva mudança em arquivo de interface (as extensões do `design_check`) para `lean`, exceto quando é só texto ou typo. O `aisef_new.py quick` recusa arquivo de interface.
2. Tarefa de UI criada a partir da 0.20 sai marcada com `ui_gates: "0.20"`. Se for entregue sem `ui_behavior`, é erro (`UI-BEHAVIOR-MISSING`). As tarefas antigas continuam só com o aviso.
3. Fatia de UI marcada, em andamento, sem tokens aprovados é erro (`DESIGN-MISSING`).
4. Consistência entre telas:
   - prancha da feature (`ui_consistency.py board`);
   - a tela aprovada vira a base da rota, e a prévia de outra fatia na mesma rota mostra essa base;
   - arquivo novo com o nome de um componente que já existe dá `DESIGN-COMPONENT-DUPLICATE`.

## Consequências

- Ajuste visual pequeno fica mais caro. É o preço de nunca mais entregar tela sem prova e sem a aprovação do usuário.
- Projetos antigos não quebram: as regras duras valem só para tarefas marcadas.
