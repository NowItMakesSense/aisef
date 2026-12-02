# ADR 0035: um agente frontend com modos de design, e a skill sai do modo

- **Status:** aceito
- **Data:** 2026-12-02

## Contexto

O usuário quer que o `frontend` use a Taste para componentes, a UI/UX Pro Max para páginas, a `emil-design-eng` para recriar o design de um site ou imagem (ou reescrever componente e página a pedido), a GSAP para animação e a `img2threejs` para transformar imagem em 3D, sem mudar muito o funcionamento do agente. Até a 0.17, o prompt tinha uma tabela fixa e a Taste valia só em `marketing_site` ou `mixed`.

Um agente por skill multiplicaria contratos, revisores e despacho para o que é a mesma função (fazer a UI dentro dos tokens). Carregar todas as skills em toda fatia gastaria contexto e misturaria direções de arte.

## Decisão

1. **Um agente, cinco modos.** A fatia de UI declara `ui_design.modes` (`component`, `page`, `recreate`, `motion`, `3d`). O catálogo `core/design-skills.v0.1.json` diz a skill de cada modo, o apoio, o que o modo exige e a evidência.
2. **O pacote de contexto entrega só a skill do modo**, com o uso em poucas linhas e se está instalada. O agente carrega a skill pela ferramenta Skill; o texto dela não entra no pacote.
3. **A Taste entra no modo `component` em qualquer projeto.** O `kind` dos tokens escolhe a trilha dela (telas de app ou landing).
4. **Os tokens continuam mandando** em todos os modos. Valor fora deles vira proposta de mudança de design, decisão do usuário.
5. **`recreate` copia estrutura, nunca identidade:** nada de logo, marca, texto, imagem ou ilustração de terceiros. `recreate` e `3d` exigem `ui_design.reference`.
6. Skill ausente ou referência ausente são **avisos** (`DESIGN-SKILL-ABSENT`, `DESIGN-MODE-REF-MISSING`), não erro: instalar é decisão do usuário, pela `aisef-tooling`.

Sem modo declarado, a fatia segue como antes.

## Consequências

- O orquestrador precisa perguntar o modo na fase de fatias; a `aisef-feature` faz a pergunta.
- A detecção de skill instalada olha a pasta do projeto, `~/.claude/skills` e o cache de plugins. Um caminho de instalação fora disso dá falso "ausente", que é só aviso.
- Mais skills de terceiros no fluxo. Cada uma passa pela `aisef-tooling`, com leitura do código e commit fixado quando a origem é incerta (`img2threejs`).
