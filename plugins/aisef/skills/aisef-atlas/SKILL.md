---
name: aisef-atlas
description: 'Gera o atlas do projeto AISEF - um HTML unico e offline com o contexto inteiro: visao (discovery, arquitetura, ADRs), o que cada feature faz para o usuario, requisitos, historias, regras, criterios, fatias com estado e os arquivos que cada uma tocou, blueprint (componentes, dados, ameacas), riscos, dominio e o mapa do codigo, com busca e boa impressao. Use quando o usuario pedir "documentacao do projeto inteiro", "atlas", "o que cada feature faz", "documentacao em HTML", "explicar o projeto para alguem novo", ou no fechamento de uma feature quando o atlas ja existe.'
---

# aisef-atlas

CORE = `<skill-dir>/../../core`. O atlas é gerado (`CORE/build_atlas.py`), não escrito à mão: os contratos, os blueprints e os relatórios já dizem quase tudo. Só uma coisa pede redação: **o que cada feature faz para o usuário**, em linguagem de quem usa. Isso fica numa nota curta por feature, escrita pelo `doc-updater`.

## 1. Notas que faltam
```
python -I CORE/build_atlas.py notes --project .
```
Lista, em JSON, as features **sem nota** (`missing`) e as **com nota velha** (`stale`: o código da feature mudou depois da nota, pelo hash dos arquivos que os relatórios citam). Para cada uma, delegue ao `doc-updater` (papel `tier: extended`; sem contrato ativo, ofereça ativar):
- escrever `.aisef/atlas/notes/<FEAT>.md` com o cabeçalho que a lista traz (`<!-- atlas-hash: ... -->`) na primeira linha;
- de 3 a 8 frases: o que a pessoa consegue fazer agora, como chega lá, o que fica de fora. Lendo o código e o contrato, **sem inventar** o que não foi entregue;
- sem frase feita (rode a `aisef-unslop --front text` na nota).

Sem nota, o atlas usa o objetivo do Feature Contract, e diz isso. Nota velha aparece marcada para refazer.

## 2. Gere
```
python -I CORE/build_atlas.py build --project .                              # docs/atlas/index.html (versionado)
python -I CORE/build_atlas.py build --project . --out .aisef/atlas/index.html # fora do Git
```
Pergunte ao usuário onde ele quer na primeira vez. O padrão é `docs/atlas/` para versionar junto do código.

## 3. Confira e mostre
- O atlas é uma tela: passe a sonda de UI (`CORE/ui_probe.py run --url <atlas servido localmente>`), como em qualquer UI entregue.
- Mostre ao usuário: o caminho, quantas features, quantas notas ainda faltam ou estão velhas.

## O que nunca entra
Segredos passam pela mesma máscara do painel; o log bruto de auditoria não entra; nada de rede (o HTML abre offline, sem fonte nem script externo).
