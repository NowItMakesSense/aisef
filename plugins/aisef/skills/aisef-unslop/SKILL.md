---
name: aisef-unslop
description: 'Verifica se o projeto esta com cara de IA, em tres frentes - texto (README, docs, CHANGELOG e textos da tela: "nao e X, e Y", "vale ressaltar", palavra de vitrine, travessao em excesso), interface (gradiente violeta, texto com gradiente, emoji no lugar de icone, lorem ipsum, hero cliche) e codigo (comentario que narra, erro engolido, nome generico, TODO de esqueleto) - com nota de 0 a 10 por frente, achados com arquivo:linha e correcao, e a tendencia desde a ultima checagem. So le: corrigir e outro passo, com o OK do usuario. Usa o unslop quando instalado. Use quando o usuario perguntar "esta com cara de IA?", pedir para "tirar o cheiro de IA", "deixar menos generico", "unslop", antes do aceite de uma feature com slop_check ligado, ou quando o aisef-check avisar SLOP-REPORT-MISSING.'
---

# aisef-unslop

CORE = `<skill-dir>/../../core`. Responde a uma pergunta: **o projeto parece feito por IA, e onde?** A checagem é determinística (sem modelo): padrões em `CORE/slop-patterns.v0.1.json`, relatório no schema `CORE/slop-report.schema.v0.1.json`.

## 1. Rode
```
python -I CORE/slop_report.py --project .                          # as três frentes
python -I CORE/slop_report.py --project . --front text             # só uma frente (text, ui, code; pode repetir)
python -I CORE/slop_report.py --project . --paths README.md docs   # só estes arquivos ou pastas
```
- O relatório vai para `.aisef/reports/slop/SLOP-<data>.json` (o painel mostra a última nota na aba Histórico).
- **Frente sem arquivo sai "não medida", nunca 10.** Diga isso ao usuário, não arredonde para "tudo certo".
- Com o `unslop` instalado em `~/.claude/skills/unslop` (instalação pela **aisef-tooling**, com o OK do usuário), os scanners dele somam à frente de texto. Sem ele, valem só os padrões do AISEF, e o relatório diz isso.

## 2. Mostre
Para cada frente: a nota, quantos achados, a tendência ("melhorou 1,2 desde a última") e os 5 a 8 achados de maior peso, com `arquivo:linha`, o trecho e a correção. Agrupe por padrão quando o mesmo se repete: uma lista inteira no mesmo estilo é um hábito, não vinte defeitos (o cálculo já conta no máximo 3 por arquivo).

Para o código, a checagem é superficial. Se o usuário quiser ir fundo, ofereça os agentes `comment-analyzer` (comentários) e `code-simplifier` (simplificação), em modo só leitura.

## 3. Corrigir é outro passo
**Esta skill nunca edita na primeira passada.** Pergunte o que corrigir:
- texto: reescreva só os trechos apontados, no tom do resto do documento (com o unslop instalado, use as regras dele);
- interface: a cor e o efeito saem dos tokens de design (`.aisef/design/tokens.json`); mudança fora deles é decisão do usuário (**aisef-design**);
- código: num projeto AISEF, a correção vira tarefa de manutenção pelo orquestrador (**aisef**), não edição solta.

Depois de corrigir, rode de novo e mostre a tendência.

## 4. Antes do aceite (opcional)
Com `"slop_check": "on_acceptance"` no `.aisef/config.json`, o `aisef-check` avisa `SLOP-REPORT-MISSING` quando uma feature está aguardando aceite sem checagem depois do último trabalho. Rode a checagem e mostre as notas junto do pedido de aceite. É aviso: o usuário pode aceitar mesmo assim.

## Falsos positivos
Os padrões pegam forma, não intenção. Um "robusto" num contexto técnico preciso, um gradiente que é da marca, um `except: pass` com motivo comentado: diga que é aceitável e siga. Para o padrão que erra sempre no projeto, proponha a mudança em `slop-patterns.v0.1.json` como melhoria do AISEF, não como exceção silenciosa.
