# Architecture Decision Records

Cada decisão tem data, contexto, o que foi decidido e as consequências. Para mudar uma decisão aprovada, crie um ADR novo que a substitua; não edite o antigo.

| ADR | Decisão | Data |
|---|---|---|
| [0001](0001-reabertura-de-feature-e-um-novo-ciclo.md) | Reabertura de feature é um novo ciclo | 2026-11-05 |
| [0002](0002-estados-da-tarefa-e-quem-pode-promove-la.md) | Estados da tarefa e quem pode promovê-la | 2026-11-05 |
| [0003](0003-limites-de-tentativas-e-escalonamento.md) | Limites de tentativas e escalonamento | 2026-11-05 |
| [0004](0004-matriz-de-permissoes.md) | Matriz de permissões | 2026-11-05 |
| [0005](0005-log-de-auditoria-assinado-com-head-externo.md) | Log de auditoria assinado com head externo | 2026-11-05 |
| [0006](0006-regras-para-os-agentes.md) | Regras para os agentes | 2026-11-05 |
| [0007](0007-painel-e-uma-visao-derivada.md) | Painel é uma visão derivada | 2026-11-05 |
| [0008](0008-plugin-do-claude-code-com-execution-gateway.md) | Plugin do Claude Code com Execution Gateway | 2026-11-05 |
| [0009](0009-briefs-e-caminho-rapido.md) | Briefs e caminho rápido | 2026-11-05 |
| [0010](0010-roteamento-de-modelo-e-effort-por-tarefa.md) | Roteamento de modelo e effort por tarefa | 2026-11-06 |
| [0011](0011-ferramentas-externas-sugerir-nunca-instalar-sozinho.md) | Ferramentas externas: sugerir, nunca instalar sozinho | 2026-11-06 |
| [0012](0012-context-engineering-e-paralelismo-em-ondas.md) | Context engineering e paralelismo em ondas | 2026-11-06 |
| [0013](0013-evolucao-fatias-verticais-matt-pocock-ecc.md) | Evolução 0.6–0.9: fatias verticais, método do Matt Pocock e ideias do ECC | 2026-11-18 |
| [0014](0014-skills-do-matt-pocock-sem-dependencia-declarada.md) | Skills do Matt Pocock sem dependência declarada no plugin | 2026-11-18 |
| [0015](0015-autoridade-de-design-por-projeto.md) | Uma autoridade de design por projeto | 2026-11-18 |
| [0016](0016-validacao-por-onda-e-precheck.md) | Validação por onda e precheck determinístico | 2026-11-18 |
| [0017](0017-aprendizado-continuo-revisado.md) | Aprendizado contínuo revisado (melhor que o do ECC) | 2026-11-18 |
| [0018](0018-modo-ask-e-revisao-de-ferramentas.md) | Modo Ask e revisão periódica de ferramentas | 2026-11-18 |
| [0019](0019-painel-v3-mapa-de-execucao.md) | Painel v3: mapa de execução e quem disparou quem | 2026-11-19 |
| [0020](0020-catalogo-de-agentes-e-port-do-ecc.md) | Catálogo de agentes como fonte única e port da equipe do ECC | 2026-11-19 |
| [0021](0021-deteccao-de-arquitetura-e-boas-praticas.md) | Detecção de arquitetura e boas práticas | 2026-11-19 |
| [0022](0022-revisores-em-codigo-e-gates-do-ecc.md) | Revisores escolhidos em código e gates portados do ECC | 2026-11-19 |
| [0023](0023-triagem-em-codigo-e-caminho-enxuto.md) | Triagem em código e caminho enxuto | 2026-11-20 |
| [0024](0024-confianca-mcp-com-prazo.md) | Confiança em ferramentas MCP, com prazo | 2026-11-20 |
| [0025](0025-git-por-risco.md) | Git por risco: commit livre na branch de feature, push pelo escopo | 2026-11-20 |
| [0026](0026-log-por-pessoa.md) | Um log de auditoria por pessoa | 2026-11-20 |
| [0027](0027-gateway-e-camada-o-sandbox-e-a-fronteira.md) | O gateway é uma camada; a fronteira é o sandbox | 2026-11-25 |
| [0028](0028-dependencia-nova-pergunta.md) | Dependência nova pergunta; a conferência na rede é opt-in | 2026-11-25 |
| [0029](0029-conteudo-nao-confiavel-marca-a-sessao.md) | Conteúdo não confiável marca a sessão | 2026-11-25 |
| [0030](0030-carimbo-rfc3161-nos-marcos.md) | Carimbo de tempo RFC 3161 nos marcos do log | 2026-11-25 |
| [0031](0031-chave-privada-no-cofre-do-sistema.md) | Chave privada do log no cofre do sistema | 2026-11-25 |
| [0032](0032-atestado-in-toto-e-controles-de-ia.md) | Atestado in-toto por tarefa e controles de IA no pacote de evidência | 2026-11-25 |
| [0033](0033-codigo-inline-e-pacote-baixado-perguntam.md) | Código inline, home inteira e pacote baixado na hora perguntam | 2026-11-25 |
| [0034](0034-verificacao-de-ui-independente.md) | UI declarada, provada num navegador real e verificada por quem não a fez | 2026-11-28 |
| [0035](0035-modos-de-design.md) | Um agente frontend com modos de design, e a skill sai do modo | 2026-12-02 |
| [0036](0036-checagem-de-cara-de-ia.md) | Cara de IA é checada em três frentes, sem modelo, e só lê | 2026-12-02 |
| [0037](0037-receita-de-ui-por-fase.md) | A fatia de UI segue uma receita em fases, com precedência fixa entre skills | 2026-12-02 |
| [0038](0038-previa-de-ui-aprovada-pelo-usuario.md) | A UI só é validada depois que o usuário vê e aprova a prévia | 2026-12-02 |
| [0039](0039-entrevista-visual-e-referencias.md) | O gosto do usuário é perguntado antes dos tokens, com referências capturadas | 2026-12-03 |
| [0040](0040-tokens-v0-2.md) | Tokens 0.2 cobrem direção, temas, layout, ícones, fontes e stack | 2026-12-03 |
| [0041](0041-critica-estetica-com-veredito.md) | Um crítico de design julga a estética antes de o usuário ver | 2026-12-03 |
| [0042](0042-ui-fora-do-caminho-rapido.md) | Mudança de interface não passa pelo caminho rápido nem escapa dos portões | 2026-12-03 |
