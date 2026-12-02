# ADR 0036: cara de IA é checada em três frentes, sem modelo, e só lê

- **Status:** aceito
- **Data:** 2026-12-02

## Contexto

O usuário quer saber se o projeto está com cara de IA, usando o `unslop` por exemplo. O `unslop` olha texto em inglês. A cara de IA de um projeto também aparece na interface (gradiente violeta, emoji no lugar de ícone, hero clichê) e no código (comentário que narra, erro engolido, TODO de esqueleto). E os docs deste repositório são em português.

## Decisão

1. **Três frentes** (texto, interface, código), cada uma com nota de 0 a 10 e achados com `arquivo:linha` e correção. Padrões em `core/slop-patterns.v0.1.json`, com lista própria em português. O `unslop`, quando instalado, soma à frente de texto.
2. **Sem modelo:** a checagem é determinística e barata, então pode rodar em todo aceite. Para ir fundo no código, a skill oferece os agentes `comment-analyzer` e `code-simplifier`, só leitura.
3. **Frente sem arquivo é "não medida", nunca 10.** Ausência de evidência não vira nota boa.
4. **Só lê.** Corrigir é outro passo, com o OK do usuário; no projeto AISEF, vira tarefa de manutenção.
5. **Não bloqueia.** Com `slop_check: "on_acceptance"`, o check avisa (`SLOP-REPORT-MISSING`); o aceite segue sendo do usuário.

## Consequências

- Padrão de forma pega falso positivo (um "robusto" técnico, um gradiente que é da marca). Por isso nada bloqueia, o mesmo padrão conta no máximo 3 vezes por arquivo, e o padrão que erra sempre vira melhoria da lista, não exceção silenciosa.
- A trinca de adjetivos deixa os particípios de fora: "autorizada, testada e aprovada" costuma descrever etapas reais.
