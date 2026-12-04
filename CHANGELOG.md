# Changelog

## 0.20.0 (não publicada)

O piloto da 0.19 passou em todos os portões e a tela continuou feia. A 0.20 põe o gosto do usuário no começo do processo e alguém para julgar a estética antes dele.

### Referências visuais (R-01, R-03)
- Catálogo de fontes em `core/design-sources.v0.1.json`, com custo, autenticação, fluxo de dados, risco e origem de cada uma.
  - Padrão grátis: captura própria, Playwright MCP, MCP do shadcn com registries, `frontend-design` e Taste.
  - A verificar: Lazyweb.
  - Opcionais pagas: Refero, Mobbin e Figma.
  - Vetados, com motivo: scrapers de galerias e MCPs comunitários.
- `core/ui_reference.py` captura uma referência por URL ou print, em 375, 768 e 1440 px, com hash. Site de terceiro só com `--allow-remote`.

### O gosto do usuário entra no processo (R-04, R-05, R-06)
- A aisef-design entrevista antes de propor tokens: referências, antirreferências, adjetivos, densidade, temas, marca, público e voz. Cada opção proposta se justifica pelas respostas.
- O Grill ganha o ramo "interface" em toda feature com UI, inclusive no lean. O check avisa `DESIGN-PAGE-REF-MISSING` quando uma tela `page` fica sem referência.
- Esboço antes do código em `page` e `recreate`:
  - `core/ui_moodboard.py` monta a prancha com as referências, os tokens aplicados (espécime em cada tema) e de 2 a 3 variantes;
  - o usuário escolhe pelo pedido novo `ui_sketch`, e a escolha chega ao executor em `mandatory.ui.sketch`;
  - sem escolha, o check acusa `UI-SKETCH-MISSING`.

### Tokens 0.2 e um design_check que enxerga (R-07, R-08)
- Os tokens 0.2 exigem `direction`, `themes` (papéis por tema), `layout`, `icons`, `fonts` e `stack`. Os 0.1 continuam valendo, com o aviso `DESIGN-TOKENS-V1`. O pacote de contexto leva os valores, não só os nomes.
- Com tokens 0.2, o `design_check` vê `hsl()`, `oklch()`, cores nomeadas, a paleta do Tailwind, tamanho de fonte, espaço, raio e sombra fora da escala, `var()` sem definição e fonte de reserva não declarada.
- Comandos novos no `design_check`: `contrast` e `fonts`. Regras novas: `DESIGN-CONTRAST` e `DESIGN-FONT-NOT-LOADED` no check, e `UI-CONTRAST` na sonda (contraste do texto renderizado).

### Alguém julga a estética (R-09, R-10, R-11, R-12, R-15)
- Agente novo `design-critic`: dá nota de 1 a 5 em sete eixos, com captura. O `next` só leva a prévia ao usuário com o APPROVE ou o WARNING dele; com BLOCK, a fatia volta ao executor. O check acusa `UI-CRITIQUE-MISSING`.
- A prévia mostra a referência ao lado do depois, o esboço escolhido e o parecer do crítico, e pergunta: está bonita (nota de 1 a 5), parece com a referência, o que mudaria. Ficam registrados com `decide --rating --aspects`.
- O gosto acumulado (propostas fora dos tokens, aspectos repetidos, nota baixa) faz o `next` propor a revisão dos tokens (`design_review_due`).
- Slop visual pela tela renderizada: a sonda coleta sinais de template e o `slop_report` os soma. Com tokens, a checagem no aceite fica ligada por padrão.
- A Taste entra em tela de app só no esboço (revisão da ADR 0035).

### Verificado na prática e no piloto (R-02, H-04)
- **Playwright MCP:** fixado em `@playwright/mcp@0.0.86`, porque a tag `latest` resolvia para uma build alpha. Precisa de `--output-dir`, senão grava as capturas dentro do repositório.
- **MCP do shadcn:** fixado em `shadcn@4.23.0`. Entrega código, não imagens.
- **Lazyweb:** virou opcional com conta. Exige cadastro e token, registra as consultas e não publica a licença das telas. O endpoint sem conta não dá acesso a telas.
- **Captura de referência:** agora rola a página e espera as animações de entrada. Sites com animação saíam com o topo vazio ou borrado.
- **Prévia, arquivo binário novo:** fonte e imagem aparecem como "binário", sem contagem de linhas.
- **Prévia, referência candidata:** a proposta pelo agente aparece como candidata, nunca como escolha do usuário.
- **Módulos acima de 500 linhas:** `aisef_next`, `aisef_sessions`, `build_panel`, `panel_live` e `gateway` foram divididos sem mudar o comportamento. Um teste novo falha se algum módulo do núcleo passar do limite.

### Lições do redesenho do painel do HireMe (H-04)
- A aisef-design busca referências pelo **tipo de tela** (fila de aprovação, triagem, revisão de sugestões com diff), não por marcas bonitas. A primeira rodada do piloto usou sites genéricos, e o usuário recusou o layout.
- A aisef-feature não dispensa o esboço num redesenho de página, nem quando o usuário pede para seguir até o fim. A escolha cabe numa pergunta com prévia de cada variante.
- **Captura de referência:** um timeout no meio da captura deixava captura órfã, sem manifesto, e um traceback. Agora limpa o que capturou pela metade e explica o que aconteceu.
- **`decide` num worktree de feature:** o `ui_preview` e o `ui_moodboard` criam o pedido no `.aisef` do próprio worktree, mas o `decide` ia sempre ao `.aisef` do repositório principal (L-02a), não achava o pedido e saía com traceback. Agora, quando o pedido só existe no worktree, ele é decidido lá, com aviso. Pedido inexistente dá um erro curto com a pasta procurada.
- **`design_check fonts` e o PDF:** a checagem cobrava `@font-face` de toda família dos tokens, inclusive a fonte de um PDF, que vai embutida nele. Agora cobra só as famílias que alguma página usa em `font-family`.
- **Prompt dos revisores na revisao dupla:** o comando de gravar o veredito saia com `--suffix -A`, e o argparse lia o `-A` como outra opcao; os revisores tinham de reescrever o comando. Agora sai `--suffix=-A`.
- **Bordas no tema claro:** o crítico achou bordas de controles que sumiam no tema claro, e a sonda não mede isso. Fica a lição: falta uma checagem de contraste de borda e de controle (3:1).

### Nenhuma UI escapa (R-13, R-14)
- Arquivo de interface sai do caminho rápido: a triagem dá `lean`, e o `quick` recusa.
- Tarefa de UI nova (`ui_gates: "0.20"`) sem `ui_behavior` é erro. Fatia de UI em andamento sem design aprovado também é erro.
- Consistência entre telas:
  - prancha da feature;
  - a tela aprovada vira a base da rota, e outra fatia na mesma rota mostra essa base;
  - `DESIGN-COMPONENT-DUPLICATE` para componente novo que já existe.
- ADRs 0039, 0040, 0041 e 0042.

## 0.19.0 (não publicada)

### Prévia obrigatória da UI, aprovada pelo usuário (P-03, P-04, P-05)
- Toda fatia de UI com `ui_behavior` termina com uma prévia em `.aisef/reports/ui/<T>/preview/index.html`, offline: antes × depois por rota em 375, 768 e 1440 px, pior caso, arquivos mudados com linhas, resumo da sonda e propostas fora dos tokens.
- O "antes" é capturado na fase "entender" (`ui_probe.py snapshot`); rota que ainda não existe aparece como "tela nova".
- Só o usuário aprova: pedido novo `ui_preview` no Approval Center. Pedir mudança exige comentário, volta a fatia para `in_progress` com tentativa nova e leva o comentário ao próximo pacote (`mandatory.ui.feedback`). A nova prévia mostra a anterior.
- Check: `UI-PREVIEW-MISSING` e `UI-PREVIEW-UNAPPROVED` (sem aprovação, aprovação de outra prévia, ou captura ou código mudados depois). Fatia já concluída sem prévia não é cobrada.
- O `next` para na prévia (ação `ui_preview`), também no modo contínuo. O painel liga a prévia na gaveta da fatia e diz quando ela espera você.
- ADR 0038.

### Receita de UI por fase (P-02, P-06)
- `core/design-skills.v0.2.json`: cada modo tem fases em ordem (entender, esboçar, construir, estressar, refinar, provar), com skill, comando, arquivo de referência, regra mínima, portão e evidência. Modos combinados se juntam sem repetir fase; fatia sem modo recebe a receita mínima.
- O pacote traz `mandatory.ui.recipe` e `mandatory.ui.precedence` (tokens, piso de qualidade e sonda, skill do modo, apoio). O relatório registra as fases em `ui_recipe`; fase faltando ou pulada sem motivo dá o aviso `UI-RECIPE-SKIPPED`.
- Sugestão de modo (`aisef_ui.suggest_modes`), sempre confirmada; título de segurança com cara de tela vira pergunta.
- ADR 0037.

### Piloto no HireMe (P-07)
- A prévia lista só os arquivos do escopo da tarefa (`scope.paths_allowed`): outro trabalho sem commit na mesma pasta ficava misturado no diff.
- Refazer a prévia na mesma tentativa cria um pedido novo (`UIP-<T>-<n>-r2`) e marca o pendente anterior como `superseded`; antes o id colidia.

### Sonda de UI (P-01)
- Clique que leva a outra página não derruba mais a execução: conta como ação, o destino vai para `navigations` no relatório e a rota é recarregada.

## 0.18.0 (2026-12-02)

### Painel: "Equipe de agentes" refeita (V-04)
- A tela responde se cada agente trabalhou bem, e não só quanto trabalhou:
  - faixa de números no mesmo formato da tela Agora: quantos agentes trabalharam, quantos estão parados, execuções repetidas na mesma fatia e reprovações dadas; o agente de maior custo aparece no subtítulo da tabela;
  - **tabela comparável**, agrupada por fase (constroem, revisam, validam, fora da equipe), ordenável por qualquer coluna pelo mouse ou pelo teclado: fatias, aprovadas de primeira, reprovações, custo, parte do total, modelo e esforço. No celular fica com as três métricas principais;
  - **gaveta por agente**: responsabilidade, modelo, ferramentas, ativação, reprovações recebidas e dadas, retrabalho, custo, skills que carregou, fatias que executou e lições que citam o papel. O foco volta ao agente ao fechar;
  - **parados com o motivo**: contrato não ativado, stack que o projeto não usa, ativo sem tarefa.
- Dados novos, opcionais no `panel-data` (o painel antigo continua abrindo): `agents[].quality`, `profile`, `skills_used` e `idle_reason`, calculados em `core/panel_team.py`. Reprovação é `BLOCK` do revisor, critério obrigatório `not_met` do validador ou execução que falhou.
- O hook de auditoria passa a registrar o uso da ferramenta Skill (só o nome e o agente, fora do log assinado) em `.aisef/runtime/skills.jsonl`.
- Escolhida entre duas direções em protótipo com os dados do HireMe. A sonda de UI passou na tela sem achado depois de duas correções: o nome da tela cortado no topo em 768 px e uma regra antiga do painel que escondia a 3ª a 5ª coluna de toda tabela no celular.
- Testes em `core/test_panel_team.py` (28).

### Skills externas dos modos instaladas e fixadas (V-01)
- Origem conferida, código lido e commit fixado: GSAP (`greensock/gsap-skills`, `aed9cfd`, só texto), unslop (`theclaymethod/unslop`, `0f4a07f`) e img2threejs (`img2threejs/img2threejs`, `0c0c49b`; a integração opcional de visão de personagens baixa modelos MediaPipe quando usada). A `aisef-tooling` traz as três com o risco de cada uma, e o `design-skills.v0.1.json`, as origens.
- O `doctor` avisa, em projeto com autoridade de design, as skills dos modos que faltam.
- A `aisef-unslop` passa a ler os scanners do unslop pelo JSON que eles devolvem: frases por linha (`banned_phrase_scan`) e hábitos do documento (`structure_scan`). Os outros scripts dele (rede, git) nunca rodam daqui.

### Atlas do projeto: o contexto inteiro num HTML (N-02)
- **`core/build_atlas.py`** gera, sem modelo e sem rede, um HTML único (`docs/atlas/index.html` por padrão, ou `.aisef/atlas/` para não versionar) com:
  - visão: discovery, arquitetura adotada e ADRs;
  - por feature: o que faz para o usuário, requisitos, histórias, regras, critérios, fatias com estado e os arquivos que cada uma tocou, desenho técnico (componentes, dados, ameaças) e riscos;
  - domínio (`.aisef/domain/*.md`) e mapa do código (pasta → features que a criaram ou mudaram);
  - busca e índice no próprio HTML, impressão tratada, tema claro e escuro.
- "O que faz para o usuário" vem de uma nota curta por feature, escrita pelo `doc-updater` (modo atlas). Sem nota, entra o objetivo do contrato. A nota guarda o hash dos arquivos da feature; se o código muda depois, ela sai marcada para refazer, e `build_atlas.py notes` lista o que falta.
- Segredos passam pela máscara do painel, aplicada no texto de origem; o log bruto não entra.
- Skill nova `aisef-atlas` (notas que faltam, depois o build). O atlas do HireMe passou na sonda de UI sem achado, depois de três correções que ela apontou (rolagem suave atrasando o foco, URL longa estourando 320 px, links pequenos no mapa do código).
- Testes em `core/test_atlas.py` (26).

### Documentação para o GitHub: modo github do `doc-updater` (N-01)
- O `doc-updater` ganha o modo github: README com o que é, instalação e uso que ele roda antes de escrever, configuração e licença; CONTRIBUTING; `docs/` com índice; Mermaid no lugar de imagem quando der; links relativos; nada de badge que não se verifica.
- **`core/md_links.py`** (novo, sem rede): confere links relativos, pastas e âncoras do Markdown pelo slug do GitHub (acentos, títulos repetidos com `-1`, `id` explícito), em links inline, de referência e em `<a>`/`<img>`. Acusa também link para fora do repositório. Ignora código e links externos. É a prova determinística do modo, junto da checagem de texto da `aisef-unslop`.
- O orquestrador sabe pedir "documentar no GitHub" como tarefa de manutenção ou de fechamento de feature.
- Os 283 arquivos Markdown do próprio AISEF passam sem link quebrado. Testes em `core/test_docs_links.py` (22).

### Skill `aisef-unslop`: o projeto está com cara de IA? (V-03)
- Checagem determinística, sem modelo, em três frentes:
  - **texto** (README, docs, CHANGELOG e os textos da tela): "não é X, é Y", "vale ressaltar", palavra de vitrine ("robusto", "jornada", "ecossistema"), conector de redação escolar, aposto entre travessões, emoji em título, lista com rótulo em negrito em toda linha; em português e em inglês;
  - **interface** (CSS, Tailwind, marcação): gradiente violeta, texto com gradiente, vidro fosco, cartão genérico, emoji no lugar de ícone, lorem ipsum, chamada de hero clichê;
  - **código**: comentário que narra, erro engolido, `console.log` esquecido, nome genérico numerado, TODO de esqueleto, `any`.
- Nota de 0 a 10 por frente, achados com `arquivo:linha` e correção, e a tendência desde a checagem anterior. **Frente sem arquivo sai "não medida", nunca 10.** O mesmo padrão no mesmo arquivo conta no máximo 3 vezes.
- Só lê. Corrigir é outro passo, com o OK do usuário. Com o `unslop` instalado, os scanners dele somam à frente de texto.
- Relatório em `.aisef/reports/slop/` (schema `core/slop-report.schema.v0.1.json`); `--no-save` só mostra. O painel mostra a última nota e a tendência na aba Histórico.
- Opcional: `"slop_check": "on_acceptance"` no `config.json` liga o aviso `SLOP-REPORT-MISSING` para feature aguardando aceite sem checagem depois do último trabalho.
- Teste de fogo: README do AISEF, texto 7,4 (listas com rótulo em negrito); HireMe, texto 9,1, código 10, interface não medida (o projeto não tem UI).
- ADR 0036. Testes em `core/test_slop_report.py` (33).

### Modos de design por fatia: cada trabalho de UI com a sua skill (V-02)
- A fatia de UI declara o que é o trabalho em `ui_design.modes`, e o pacote de contexto entrega ao `frontend` (e ao `implementer`) só a skill daquele modo, com o uso em poucas linhas e a evidência que ele pede. O texto da skill não entra no pacote: o agente a carrega pela ferramenta Skill.

  | Modo | Skill |
  |---|---|
  | `component` (botão, card, tabela, formulário) | Impeccable (`typeset`, `layout`, `polish`, `audit`) |
  | `page` (tela inteira) | UI/UX Pro Max |
  | `recreate` (recriar um site ou imagem, reescrever componente ou página a pedido) | `emil-design-eng`, com `ui_design.reference` |
  | `motion` (animação) | GSAP (`gsap-core`) |
  | `3d` (imagem em modelo 3D) | `img2threejs`, com `ui_design.reference` |

- A Taste continua só em site e landing page (`kind` marketing_site ou mixed). A primeira versão da V-02 a punha no modo `component` de qualquer projeto; a comparação no mesmo componente do HireMe mostrou que ela troca a composição mesmo mantendo paleta e fonte, e a regra voltou antes do lançamento (ADR 0035, revisão).
- `recreate` copia estrutura, ritmo e proporções, nunca logo, marca, texto ou imagem de terceiros.
- Fonte única em `core/design-skills.v0.1.json`. O pacote diz se cada skill está instalada (pasta do projeto, `~/.claude/skills` ou plugin instalado).
- Avisos novos no check: `DESIGN-SKILL-ABSENT` (a skill do modo não está instalada; a `aisef-tooling` sabe instalar) e `DESIGN-MODE-REF-MISSING` (`recreate` ou `3d` sem referência).
- Sem modo declarado, a fatia segue como antes.
- `aisef-feature` pergunta o modo na fase de fatias; `aisef-design` e `aisef-tooling` têm a tabela nova. ADR 0035. Testes em `core/test_design_modes.py` (31).

### Agente `ui-verifier`: toda UI verificada com provas por quem não a fez (V-07)
- Papel novo, avaliador e sem ferramenta de edição. Ele não confia na prova do executor:
  - roda a sonda de novo, com saída própria (`.aisef/reports/ui/<T>/verify`);
  - procura o que não foi declarado (contêiner que corta, componente que deveria arrastar, tabela larga no celular, conteúdo do pior caso);
  - descreve a usabilidade em passos, cada passo com captura;
  - dá o veredito (`APPROVE`, `WARNING`, `BLOCK`).
- **Prancha de provas** (`core/ui_board.py`): um HTML único e offline, com o veredito, os achados com captura contornada, os gestos com antes e depois, as capturas por largura e o parecer em passos. Ela confere o hash de cada captura e mostra um alerta quando alguma foi trocada. O painel liga a prancha na gaveta da fatia.
- Toda tarefa de UI ganha o `ui-verifier` entre os revisores. Ele é `tier: extended`: um projeto só de backend não o carrega. A primeira feature com fatia de UI declarada cria o rascunho do contrato, e ativar é decisão do usuário.
- Regras novas, todas erro:
  - `UI-VERIFY-MISSING`: fatia de UI validada sem `APPROVE` ou `WARNING` do verificador, ou cujo último veredito é `BLOCK`;
  - `UI-VERIFY-SELF`: verificação que reaproveita a sonda do executor, ou assinada por quem executou;
  - `UI-EVIDENCE-TAMPERED`: captura alterada depois do relatório.
- A sonda ficou mais certeira:
  - a captura da página inteira apagava as barras de rolagem do Chrome headless pelo resto da página, e a sonda passava a ver "sem barra" em toda rolagem; agora ela estica a altura e restaura;
  - texto inline que quebra linha é medido por linha;
  - só papéis interativos contam como clicáveis;
  - capturas de uma rodada anterior não se misturam às novas.
- ADR 0034. Testes em `core/test_ui_verifier.py` (26).

### Frontend declara como a tela se comporta e prova com a sonda (V-06)
O `frontend` e o `implementer` passam a ter um processo de UI em três passos, igual para os dois (bloco gerado pelo `tools/gen_agents.py`):
1. **Declarar antes de codar.** O Task Contract ganha `ui_behavior`: rotas a testar, o que muda em cada faixa de largura, o que fazer quando o conteúdo não cabe (`wrap`, `scroll_visible`, `drag`, `more`, `truncate_accessible`, `paginate`), os gestos esperados e os estados (vazio, carregando, erro, conteúdo demais, de menos). A `aisef-feature` pergunta isso na fase de fatias, e o pacote de contexto entrega ao agente (`mandatory.ui`).
2. **Regras fixas no prompt:** nada de largura fixa em contêiner de conteúdo; texto cortado sempre com o inteiro acessível; rolagem horizontal com indício visível e com arrastar, roda e teclado; hover com equivalente no toque e no foco; alvo de 24 px; Esc fecha e devolve o foco; teste com conteúdo do pior caso.
3. **Provar antes de entregar:**
   - `ui_probe.py run --project . --task <T>` lê rotas e gestos do contrato;
   - a fatia de UI ganha o critério `AC-<T>-UIPROBE`;
   - o relatório da sonda vai como evidência do tipo `ui_probe` (tipo novo no Execution Report);
   - exceção legítima vai em `.aisef/ui-probe.ignore.json`, com motivo.
- Regras novas (`core/check_rules_5.py`):
  - `UI-BEHAVIOR-MISSING` (aviso): tarefa de UI aberta sem declaração;
  - `UI-PROBE-MISSING` (erro): tarefa de UI entregue sem a sonda, com o arquivo ausente, com rota declarada que a sonda não visitou ou com gesto declarado sem teste;
  - `UI-PROBE-DIRTY` (erro): a sonda anexada tem achado medium ou pior.
  - Valem só para tarefa com `ui_behavior`: as entregues antes do processo não passam a falhar.
- Testes em `core/test_ui_behavior.py` (25).

### Sonda de UI num navegador real (V-05)
Os componentes entregues pelo `frontend` quebravam em outras larguras, escondiam conteúdo e prometiam gestos que não existiam, e nada pegava isso: a evidência era captura em três larguras e um scan de cores e fontes. Novo `core/ui_probe.py`: abre a tela num Chrome headless, muda a largura, rola, arrasta, toca, usa o teclado e prova com capturas.
- 13 regras: `UI-REFLOW` (página mais larga que a tela), `UI-CLIPPED` (texto cortado sem jeito de ler inteiro), `UI-UNREACHABLE` (conteúdo fora de alcance: a sonda tenta roda, arrastar, toque e teclado e diz o que funcionou), `UI-COVERED` (foco coberto por barra fixa), `UI-TARGET` (alvo menor que 24 px), `UI-KEYBOARD` (Tab que não chega, foco invisível, clique que o teclado não aciona, armadilha), `UI-DEAD` (parece clicável e não faz nada), `UI-HOVER-ONLY`, `UI-FOCUS-RETURN` (Esc que não fecha, foco que não volta), `UI-ZOOM` (zoom de 200%), `UI-MOTION` (anima com `prefers-reduced-motion`), `UI-OVERLAP` e `UI-INTERACTION` (gesto declarado que não funciona).
- Larguras 320, 375, 768, 1024 e 1440, com toque emulado até 480 px, e uma passada de zoom de 200%.
- Cada achado vem com captura recortada e contornada; cada interação, com antes e depois. O SHA-256 de cada captura fica no relatório (`ui-probe-report.schema.v0.1.json`), e `ui_probe.py verify` acusa prova trocada.
- Sem dependência nova: cliente do DevTools Protocol só com biblioteca padrão (`core/cdp_client.py`). Só abre endereço local sem `--allow-remote`, e não clica em envio de formulário, link externo nem ação destrutiva. Sem Chrome, sai com erro, nunca com "ok".
- Testes em `core/test_ui_probe.py`, com uma página de exemplo por regra em `core/fixtures/ui/`: o defeito gera o achado e a versão corrigida passa limpa.
- Prova de fogo no painel do AISEF com os dados do HireMe: a primeira passada deu 63 achados, a maioria erro da própria sonda, que foi calibrada:
  - o Tab começava do último foco;
  - texto só para leitor de tela contava como cortado;
  - link para a tela atual e botão que só muda o tema ou o foco pareciam não fazer nada;
  - a área de toque ampliada por `::after` não contava;
  - conteúdo de `details` fechado e de barra fixa entrava na sobreposição.
- Depois da calibração, a sonda achou três defeitos reais do painel, já corrigidos:
  - a busca (Ctrl K) não devolvia o foco a quem a abriu;
  - o nome da feature no custo por feature e o título das linhas da lista do celular apareciam cortados, sem dica.
  - Ficam as barras curtas da linha do tempo (7×9 px): é a exceção da WCAG 2.5.8 para o tamanho que representa dado, com a lista "Quem disparou quem" como alternativa na mesma tela.

## 0.17.3 (2026-11-27)

### Autorização encerrada não vira erro nas tarefas que já a usaram (A-01)
Ao encerrar a AUTH-001 e a AUTH-002 do HireMe, o check passou a acusar `AUTH-STATUS` na T-000, concluída em 20/11 com a autorização ainda válida. A regra de vencimento já isentava tarefa encerrada; a de status não.
- `AUTH-STATUS` só vale para tarefa aberta; `AUTH-REDUNDANT` só para autorização ativa (na encerrada não há nada a fazer).
- Testes em `core/test_auth_life.py` (12).

### Teste rodado depois de um heredoc conta como evidência de TDD (E-01b)
Também do HireMe: 9 avisos `TDD-EVIDENCE-UNBACKED` em fatias aceitas. O agente escrevia o teste num heredoc e o rodava no mesmo comando; o hook guarda só os primeiros 400 caracteres, então a execução ficava fora do log e o check não achava o vermelho.
- O hook extrai do comando inteiro as invocações de executor de teste (vitest, jest, pytest, go test, cargo test e outros), sem o corpo dos heredocs, e grava em `test_runs`; o check procura ali também. Novo `core/shell_test_runs.py`.
- Vale daqui para a frente: os eventos já gravados não mudam (o log é assinado), então os avisos dessas fatias antigas continuam como registro.
- Testes em `core/test_shell_test_runs.py` (9).

## 0.17.2 (2026-11-27)

### Autorização de escopo termina de verdade (A-01)
Veio do HireMe: a AUTH-001 e a AUTH-002 eram da FEAT-001, aceita em 21/11, mas seguiram `active` até vencer em 27/11, quando o check passou a acusar `AUTH-EXPIRED`. O `termination_condition` (`expiry`, `feature_accepted`) era só declarado: nada encerrava a autorização.
- Novo `core/aisef_auth_life.py`: autorização de feature aceita vira `closed`; a vencida vira `expired`. Cada encerramento entra no histórico da autorização e no log assinado (`authorization_closed`, tipo novo, ou `authorization_expired`). Idempotente.
- Roda sozinho no aceite da feature (`decide` de `feature_acceptance` e `append --type feature_accepted`), no `next` e no doctor do início de sessão.
- Regra nova `AUTH-NOT-CLOSED` (aviso): autorização ainda ativa de feature já aceita, para o projeto que não rodou nenhum dos três.
- Testes em `core/test_auth_life.py` (9).

### Check sem aviso que não pede ação (A-02)
Também do HireMe: avisos que não apontavam nada a fazer.
- `PAR-PATH-OVERLAP` só vale enquanto uma das duas tarefas está aberta; duas tarefas já encerradas não rodam mais juntas.
- Entidade de blueprint ganha `storage` (`table`, padrão, `document`, `file` ou `memory`); `BP-NO-PK` só cobra chave primária de tabela (um arquivo com um token não tem uma).
- Testes em `core/test_check_ruido.py` (5).

### Painel: texto cortado legível no teclado e no toque
Texto cortado com reticências guardava o inteiro só no `title`, que só o mouse vê. No foco e no toque, ele agora aparece como dica.

## 0.17.1 (2026-11-27)

### Painel: usabilidade dos componentes (U-02)
A U-01 media tamanhos; esta rodada usou cada componente no navegador, com os dados do HireMe, a 1280 e a 390 px: foco por teclado em cada controle (visível? coberto?), um clique em cada tipo de controle (responde?), rolagem (dá para chegar com o mouse?) e a gaveta (o foco entra, o Esc fecha, o foco volta).
- **Sai o `integrity-slot`.** Era uma `div` vazia no grid do `main` que abria 20 px em branco no topo de toda tela. O aviso de contrato inválido ganhou estilo (antes saía sem caixa, com `id` repetido).
- **Integridade explicada: o que, como e quando.** No lugar de uma faixa com frases do verificador, um cartão com um item por problema: o que aconteceu (evento alterado, evento apagado, log cortado, assinatura que não confere…), o evento afetado (número, quando foi gravado, por quem, o que dizia), como foi detectado e a janela em que pode ter acontecido (o alterado só depois de gravado; o apagado foi gravado entre os vizinhos que sobraram). Apagar um evento no meio vira um achado só, não um por evento deslocado. No fim, o que fazer e o comando de verificação com botão de copiar. Avisos sem adulteração ficam recolhidos. Novo `core/panel_integrity.py`; campo `integrity.details` no schema do painel.
- **Pílulas de feature arrastáveis.** A linha rolava na horizontal sem barra e sem outro jeito de rolar com o mouse. Continua numa linha só, agora arrastável com o mouse (como o mapa, e soltar não seleciona), com a roda rolando para o lado; o esmaecido aparece só do lado em que há mais pílulas, a escolhida volta à vista quando a escolha muda, e o nome de cada uma traz id, título e estado.
- **Rolagem com a barra visível** na barra inferior do celular e no trilho em janela baixa.
- **Engenharia abre sem blueprint escolhido.** Antes já vinha com o blueprint mais recente aberto (e a última escolha ficava salva no navegador). Agora abre só o comparativo; clicar numa linha abre o desenho e clicar de novo fecha. Link direto: `#eng/BP-001`.
- **Foco nunca escondido** (WCAG 2.4.11): com Tab, o controle ia parar sob o topo fixo, sob a barra inferior do celular ou sob a coluna fixa de rótulos das raias. `scroll-padding` resolve os três.
- **A gaveta devolve o foco** a quem a abriu (antes caía no `body` e o teclado voltava ao topo); se a tela foi redesenhada, procura o mesmo alvo visível.
- **Dicas no teclado e no toque.** As dicas (`data-tip`) só apareciam com o mouse; agora aparecem no foco e no toque, e o Esc fecha.
- **Controles que não respondiam:** os ícones de atenção do Mapa só abriam com toque (agora clique, Enter e espaço, com `aria-expanded`); os tipos de decisão da Governança recebiam foco, mas Enter e espaço não faziam nada; o chip de tarefa fora do quadro (`T-MAINT`) parecia botão e não abria nada.
- **Pontos de Entregas no tempo não se sobrepõem mais:** depois do layout, cada ponto vai para a primeira faixa em que não encosta em outro. Nas raias, a barra focada sobe acima dos marcadores, e o marcador ganha dica acessível.
- Testes em `core/test_panel_responsive.py` (32, eram 16) e `core/test_panel.py` (evento alterado, apagado e log cortado explicados).

### Painel em telas pequenas e baixas (U-01)
Auditoria no navegador, com os dados reais do HireMe, nas oito telas, de 320 a 1280 px e numa janela de 480 px de altura: transbordo, elemento cortado ou coberto, alvo de toque abaixo de 24 px (WCAG 2.5.8), controle sem nome e clique sem teclado.
- **Nenhuma tela some no celular.** A barra inferior escondia Rastreabilidade, Histórico e Engenharia, e a Engenharia ficava sem caminho nenhum. Agora as oito telas cabem na barra (36 px cada); abaixo disso ela rola na horizontal. Com a janela baixa (até 500 px), o trilho lateral rola na vertical em vez de cortar os últimos ícones.
- **Busca no celular.** A caixa de busca some abaixo de 760 px; no lugar entra um botão de lupa no topo que abre a mesma paleta.
- **320 px sem rolagem lateral** (WCAG 1.4.10): a lista longa de critérios (`AC-001, AC-002…`) na Rastreabilidade quebra linha (antes empurrava a página 29 px); o cartão da Saúde do processo, os chips de tarefa da Equipe e a grade de lições encolhem.
- **Alvos de toque de 24 px:** chips de tarefa, rótulos de feature da matriz de prova, cabeçalhos do mapa de riscos e elos da cadeia de prova. Os pontos de Entregas no tempo e as barras de Em paralelo ganham uma área de toque invisível de 24 px.
- **Teclado e leitor de tela:** o cartão do agente rodando (Equipe) abre com Enter e espaço; as células do mapa de riscos têm nome (`FEAT-003: 2 riscos altos`), inclusive as vazias.
- Em Entregas no tempo, a coluna da feature cai para 150 px abaixo de 520 px, para sobrar espaço para a linha do tempo.
- Testes em `core/test_panel_responsive.py` (16).

### Features nascem ligadas às outras (F-10)
Veio do uso real (HireMe): toda feature nova nascia com `dependencies` vazio, porque o gerador gravava `{}` fixo e o brief não tinha onde declarar. No painel, as features apareciam soltas, sem relação com as outras.
- **Brief com `depends_on_features`.** O `aisef_new.py feature` grava a lista em `dependencies.features`. Quando o projeto já tem outra feature, o brief sem o campo é recusado sem gravar nada; `[]` é a declaração explícita de "independente". Feature inexistente na lista é recusada. A primeira feature e a FEAT-MAINT ficam de fora.
- **Regras novas no `aisef-check`:** `FEATURE-DEPS-UNDECLARED` (aviso, para contratos antigos sem o campo), `FEATURE-DEP-UNKNOWN` e `FEATURE-DEP-CYCLE` (erro).
- A skill `aisef-feature` pede para confirmar as dependências com o usuário na fase das fatias. Testes em `core/test_feature_deps.py` (15).

### Painel: Agora vira "o que roda, o que depende de você e a saúde do processo"
- **Agora** perde o que já tinha tela própria: o Mapa de execução e as raias Em paralelo ficam no Mapa dos agentes; a tabela de fatias, em Features e fatias.
- A faixa de estados só mostra quantas fatias há em cada estado: clicar nela não filtra mais o mapa nem as tabelas de outras telas, e a feature escolhida no mapa não filtra mais a faixa nem a tabela de fatias. Decisão pendente aparece como faixa própria, só quando existe.
- **Saúde do processo**, em quatro blocos com gráficos e uma leitura dos números:
  - **Atenção:** interrupções por fatia concluída, a divisão entre perguntas do gateway e pedidos de aprovação, e os pedidos por tipo.
  - **Evidência:** quantas fatias concluídas têm validação independente, só revisão ou nada; critérios atendidos na validação final, testes e evidências; as fatias sem validador, clicáveis.
  - **Qualidade e ritmo:** aprovação na 1ª validação, revisões por fatia e fatias validadas por dia (dias parados aparecem).
  - **Governança:** requisitos com prova, tokens por fatia, riscos abertos por severidade, decisões que seguiram a recomendação e o histórico assinado.
- **Custo em dinheiro, na moeda local** (bloco de largura inteira na Agora): o total gasto com o equivalente em dólar e a cotação, a mediana por fatia concluída e a média por dia ativo; a curva do gasto acumulado (com a dica de cada dia); uma barra por modelo (cores em ordem fixa, paleta validada para daltonismo nos dois temas) e uma tabela por feature com custo, fatias e custo por fatia, incluindo a parte de agentes sem fatia ligada. `panel_cost.py` calcula a partir de `.aisef/runtime/usage.jsonl` com o preço de tabela da API por tipo de token (`model-pricing.v0.1.json`, com a fonte e a data; modelo sem preço fica de fora e é contado). A moeda vem de `panel.currency` na config, de `AISEF_CURRENCY` ou da região do sistema; a cotação vem do Frankfurter (taxas do BCE) uma vez por dia, com cache em `fx-cache.json`, a última guardada quando não há rede e dólar quando não há nenhuma (`AISEF_FX_OFFLINE=1` desliga a busca). O painel diz que é estimativa, não a fatura. `test_panel_cost.py` (15 casos, sem rede).
- **Pontos de atenção no Mapa dos agentes:** os ícones de interrupções, interrupções por tarefa, aprovação de primeira, tokens por tarefa e, agora, custo estimado ficam no cabeçalho do mapa, com a dica ao passar o mouse, no foco ou no toque.
- As leituras só aparecem quando os números pedem (ex.: gateway acima de 60% das paradas, risco alto aberto em feature aceita, Haiku abaixo de 10% dos despachos).

### Painel: um componente próprio para cada aba
Cada aba ganha a visualização que responde à pergunta dela, em vez de cartões de números iguais com outros dados. Agora e Mapa não mudam.
- **Features e fatias:** "Entregas no tempo" é uma linha por feature, do primeiro agente ao aceite, com cada fatia no momento em que terminou; marca as que voltaram do validador (com o número de tentativas) e as concluídas sem o vermelho do TDD, e diz a fase das abertas. Clicar na feature abre fatias, tentativas, ciclo TDD, duração e relatórios. Saem o cartão da feature aberta (repetia o Mapa), o grafo de dependências e as listas de fatias e de execuções.
- **Rastreabilidade:** "Matriz de prova", um quadrado por requisito agrupado por feature, vira o índice: clicar numa feature mostra a "Cadeia de prova" dela (requisito → fatia → critério → evidência), e num quadrado mostra só aquele requisito. Sai a lista sanfonada por feature, que repetia a matriz.
- **Governança:** "Linha das decisões" põe cada pedido no tempo, por tipo, com o tempo de espera e um anel nos decididos antes de serem criados. "Decisões arquiteturais" vira uma linha por decisão (escolha, se seguiu a recomendação, alternativas descartadas e data), que abre o detalhe ao clicar. "Riscos abertos" junta o mapa severidade × feature e a lista com a mitigação; clicar numa célula ou numa feature filtra só a lista. "Pedidos decididos" é uma tabela com filtro por tipo e feature que marca os decididos antes de criados. As três listas usam a mesma paginação.
- **Histórico:** "Origem dos dados" mostra o que garante o registro (cadeia de hash, assinaturas Ed25519, âncora externa, saneamento) em vez de repetir os últimos eventos da linha do tempo. "Quando o trabalho acontece" é um mapa de calor por dia e hora do log inteiro (`views.activity`, novo no `panel-data`) e diz quanto roda entre 22h e 7h.
- **Engenharia:** "Comparativo de blueprints" põe lado a lado componentes, dados (pessoal ou público), ameaças por severidade e migrações (reversível ou destrutiva); clicar abre o desenho. As features sem blueprint ficam numa linha só; a tabela de entidades só aparece quando não há diagrama de dados (repetia o diagrama); ameaças e migrações lado a lado.
- **Equipe:** "Mapa da equipe" separa quem constrói, revisa e valida, com trabalho e custo de cada um na moeda local (`panel_cost` ganha `by_agent`) e destaca agentes `general-purpose` fora da equipe. "Lições aprendidas" mostra quantas vezes cada lição foi usada e se resolveu (a confiança calculada, igual em todas, vira detalhe).
- **Paginação igual em todas as listas que crescem:** entregas, cadeia de prova, decisões arquiteturais, riscos, pedidos, linha do tempo (25 eventos por página), comparativo e ameaças de blueprint, lições, fatias da árvore do Mapa e o custo por feature da Agora (antes cortava em 7 sem avisar). O paginador fica sempre no fim do painel, depois da legenda.
- **Mapa:** "Em paralelo" e "Quem disparou quem" mostravam os mesmos agentes em dois painéis; viram um painel só com as vistas "No tempo" e "Quem disparou quem" (`#mapa/arvore` abre direto a árvore). A faixa da feature na linha do tempo vai até a borda.
- **Agora:** o cartão Governança vira atalhos (lacunas de prova, riscos, decisões, histórico), cada um levando à aba; os tipos de pedido em Atenção abrem Governança já filtrada pelo tipo.
- **Matriz de prova:** cada feature é um cartão do mesmo tamanho, alinhado pelo topo, e o cartão inteiro escolhe a feature (antes só a etiqueta, que ganhava uma caixa solta ao ser escolhida). Requisito em andamento usa o mesmo ícone de "rodando" do resto do painel; a legenda ganhou espaço e deixou de ter recuo duplo.
- **Entregas no tempo:** a linha da feature era um `<summary>` com os pontos dentro; clicar num ponto abria a gaveta e também abria ou fechava a feature. Agora o nome da feature é um botão (`aria-expanded`) que abre uma feature por vez, a em andamento já aberta, e o ponto só abre a fatia. A tabela das fatias tem colunas fixas, sem quebra de linha, e troca a parede de etiquetas de relatório por "2 execuções · 4 revisões · validada" (a lista completa fica no tooltip).
- **Correções achadas ao gravar o projeto de demonstração:** com decisão pendente, o bloco da direita da Governança esticava e espalhava os itens na vertical (agora fica no tamanho do conteúdo e acompanha a rolagem); agente do AISEF cujo id de contrato difere do tipo (`backend-1` x `implementer`) caía em "Fora da equipe" e o custo do papel não chegava ao cartão do contrato; fatia que ainda não rodou aparecia como "tentativa 1ª" e "sem vermelho".

### Painel: Mapa de execução reorganizado
- **Visão geral vira grafo de features:** uma caixa por feature (estado, título, ondas em miniatura, fatias feitas) e setas entre elas. A coluna é o nível de dependência; seta cheia é dependência declarada no contrato (`dependencies.features`), tracejada é outra feature citada no título, problema ou objetivo (pelo id dela ou de uma fatia dela). As setas são ortogonais, com cantos arredondados: cada uma sai e entra por um ponto próprio da caixa e corre numa raia própria do vão entre colunas (e do corredor entre linhas, quando pula coluna), sem passar por baixo de outra caixa nem se sobrepor a outra seta. Passar o mouse numa feature acende só as ligações dela; clicar abre o fluxo.
- **`panel_links.py`** calcula as ligações e o `build_panel.py` grava `depends_on` e `derived_from` em cada feature (campos opcionais no schema do painel). `test_panel_links.py` (7 casos).
- **Seletor de feature** sai do cabeçalho e vira uma linha própria de pílulas com o ponto do estado de cada feature, rolando na horizontal.
- A faixa de estados perde a linha com os ids das fatias (o filtro e a tabela já mostram quais são).
- **Barra do topo mais limpa:** sai o "nada depende de você" e o selo "Log íntegro" (com o log íntegro, o aviso fica só para leitor de tela; com o log comprometido ou com ressalvas, o selo continua aparecendo).
- **Barras de rolagem** com 6 px e invisíveis até o mouse passar pela área que rola.

### README
- Banner próprio em chinês (`docs/img/banner.zh-CN.svg`) e a seção do que o gateway não garante, que faltava no README em chinês.
- Os três READMEs ficam sem o que repetia outras seções: novidades só da 0.17 e 0.16 (o resto está neste CHANGELOG), tabela de camadas, tabela das sete lacunas (fica só a lista de limites), "O que vem dentro", linha do benchmark nas ferramentas e o bloco do Graphify.
- GIFs do painel regravados a partir do projeto de demonstração, com o relógio do demo, quadro a quadro a 25 quadros por segundo nas transições e uma paleta tirada de todos os quadros (as cores de estado e de papel não se perdem): `panel-now.gif` (Agora, mapa, gaveta da fatia e do subagente, raias e árvore) e `panel-tour.gif` (as oito telas e a busca). A tabela de telas descreve os componentes novos.

## 0.17.0 (2026-11-25)

Plano: [plano 0.17](docs/plan/plano-0.17.md), vindo da análise de 2026-11-25.

### Gateway: código inline, home inteira e pacote baixado na hora (S-07)
Na reavaliação, 6 de 19 tentativas novas de contorno passaram direto ([ADR 0033](docs/adr/0033-codigo-inline-e-pacote-baixado-perguntam.md)).
- **`hooks/gateway_inline.py`:** literais concatenados que montam o caminho da chave (`'~/.ai'+'sef/keys'`) são juntados e negados. Código inline de interpretador (`python -c`, `node -e`, heredoc, pipe) que cita `.aisef` pergunta. Substituição de comando montando caminho da chave na home pergunta. Arquivar ou copiar a home inteira pergunta.
- **Pacote baixado na hora pergunta:** `pnpm dlx`, `yarn dlx`, `bunx`, `uvx`, `pipx run`, e `npx` com `-y`/`--package` ou com pacote fora do `node_modules` do projeto. `npx skills` e `npx impeccable`, que o plugin usa, seguem livres.
- Corpus com 207 casos, 80 de contorno. Os 5 casos legítimos novos (`python -c` sem `.aisef`, `tar` de pasta do projeto, `"$(pwd)/keys"`, `npx skills find`, script do projeto) continuam livres. Nenhum caso antigo mudou.

### Braço enxuto no benchmark (M-06, preparo)
O plano da M-06 pedia o braço `aisef-lean`, mas o `bench_outcomes.py` só tinha `plain`, `aisef` e `aisef-norev`. Sem ele, o benchmark media só o ciclo completo, que é o mais caro.
- **`--arms aisef-lean`** roda a triagem de verdade (`aisef_triage.py`, perfil solo) e grava o resultado no Feature Contract. Quando ela dá lean, a feature tem uma fatia com TDD e só o `code-reviewer`; quando dá full (a tarefa de segurança), segue o ciclo completo. O caminho tomado vai para o JSON do resultado.
- `--prepare-only` passa a montar os quatro braços e mostra o caminho de cada tarefa. `test_bench_lean.py` (9 casos) confere a triagem, a fatia única, o revisor e o despacho, sem modelo.

Não havia medida de quanto cada revisor acha nem de quanto alarme falso dá. Sem ela, não dá para decidir que agente cortar.
- **`bench/reviewers/`**: 20 casos, 16 com um bug plantado (segurança, SQL, tipos, falha silenciosa, teste fraco, lógica) e 4 mudanças corretas. Cada caso tem o arquivo antes e depois, e o bug é um trecho único numa linha que a mudança acrescentou.
- **`tools/bench_reviewers.py --run`** roda cada revisor nos casos do seu escopo e em todos os limpos (73 chamadas de `claude -p`, só com Read, Grep e Glob). Mede recall, falso alarme, precisão e custo, e dá um veredito por agente: paga, revisar ou cortar?. A rodada gasta tokens e fica a critério do usuário.
- `--check-fixtures` (sem modelo) roda na suíte. `test_bench_reviewers.py` (33 casos) testa o placar com respostas sintéticas, os fixtures quebrados e o comando montado.

O pacote de evidência tinha formato próprio e só controles de SOC 2 e ISO 27001 ([ADR 0032](docs/adr/0032-atestado-in-toto-e-controles-de-ia.md)).
- **`aisef_evidence.py build --in-toto`** grava um in-toto Statement v1 por tarefa, num envelope DSSE assinado com a chave do projeto (arquivo ou cofre). O subject traz os arquivos entregues (sha256) e o commit. O predicate traz o contrato (sha256), o agente, o modelo e o effort, as ferramentas usadas, os testes e a validação.
- **`verify`** confere cada envelope com a chave pública do pacote e confere que o Task Contract do pacote é o atestado. Payload trocado, outra chave e contrato trocado são acusados.
- **Controles de IA:** ISO/IEC 42001 Anexo A (A.6.2.8, A.6.2.4, A.9.2, A.4.4), EU AI Act art. 12 (registro automático e rastreabilidade) e NIST AI RMF (Govern, Map, Measure, Manage), com status calculado. Mapeamento indicativo, não certificação.
- `test_attest.py` (24 casos) confere o PAE contra a especificação DSSE e a assinatura com `cryptography` direto, além das adulterações e dos controles.

### Chave privada do log no cofre do sistema (E-02)
A chave que assina o log ficava num PEM sem senha em `~/.aisef/keys/`. Backup, sincronização de nuvem ou disco copiado levavam a chave junto ([ADR 0031](docs/adr/0031-chave-privada-no-cofre-do-sistema.md)).
- **`audit.key_store: "os"`** guarda a chave no cofre do sistema: DPAPI no Windows (por `ctypes`), Keychain no macOS e Secret Service no Linux (`secret-tool`). O segredo nunca vai na linha de comando. No disco fica só um marcador `<chave>.pem.os`. O padrão continua `"file"`.
- **`core/aisef_keystore.py`** é o único caminho da chave: assinatura do log, `init`, rotação de chave e chave de cada pessoa no log por pessoa. Sem cofre utilizável, `os` dá erro em vez de cair para arquivo.
- **Migração:** `aisef_migrate.py --key-store os|file` mostra o plano; `--apply` (decisão do usuário) grava o config e move as chaves. Cada chave só sai da origem depois de lida de volta igual do destino. O doctor avisa quando o cofre não responde.
- **Limite:** não protege contra código rodando na sessão do usuário, que pode pedir a chave ao cofre como o AISEF pede.
- `test_keystore.py` (32 casos) faz a ida e volta real pelo cofre, `move` nos dois sentidos e o log assinado pelo cofre com rotação. Um job novo do CI roda o teste no cofre de verdade em Linux (gnome-keyring), macOS (keychain temporário) e Windows (DPAPI).

### Carimbo de tempo RFC 3161 nos marcos (E-03)
A assinatura do log prova quem escreveu, não quando: quem tem a chave pode reescrever o passado e reassinar. Agora uma TSA de fora carimba a cabeça do log nos marcos ([ADR 0030](docs/adr/0030-carimbo-rfc3161-nos-marcos.md)).
- **`core/aisef_anchor.py`** monta o `TimeStampReq` em DER à mão, com o hash do último evento, um nonce e certReq, e envia por HTTP à TSA. O token fica em `.aisef/audit/timestamps/<sequência>.tsr`, com um `.json` ao lado.
- **Nos marcos.** O carimbo roda no aceite de feature (`append --type feature_accepted`) quando `audit.tsa_url` está no config. Também roda no `aisef-verify` da PR, com `--stamp` ou a entrada `stamp: "true"` da Action. É opt-in: projeto novo não fala com a rede sozinho.
- **Sem rede vira aviso.** O aceite segue, o pedido fica em `pending.json` e o próximo marco carimba. Uma resposta com outro hash, sem o nonce, com outro nonce ou recusada não é guardada.
- **Verificação** no `aisef-check`, no `aisef_ci.py` e no `aisef_anchor.py verify`. O token tem que bater com o evento do log: evento reescrito depois do carimbo ou cortado do log é erro. A cadeia de certificados da TSA é conferida por `openssl ts -verify` com `audit.tsa_ca_file`. Sem eles, sai um aviso.
- `test_anchor.py` (28 casos) usa uma TSA falsa local. O parser foi conferido à mão contra freetsa.org e DigiCert, e o `openssl ts -verify` contra a cadeia da freetsa.

### Validação às cegas (E-04)
O validador recebia o caminho do Execution Report do executor, com o resumo "está pronto" e o resultado de cada critério. Dizer ao revisor que o trabalho está correto reduz a detecção de defeitos de 16% a 93% (arXiv 2603.18740).
- **Brief cego.** O prompt do `validate-wave` passa a levar só fatos conferíveis: os critérios do Task Contract com os comandos, os arquivos tocados, os testes novos e os comandos dos ciclos de TDD. Ficam de fora `changes`, `criteria_results`, notas, saídas, problemas, riscos e os relatórios dos revisores.
- O brief e o prompt do agente `validator` mandam não abrir esses relatórios antes do veredito; depois dele, pode, para apontar divergências. A skill `aisef` diz ao orquestrador para não acrescentar o resumo ao chamar o validador.
- `test_dispatch.py`: marcadores em todos os campos de alegação do relatório do executor e do revisor não aparecem no brief; os fatos aparecem.

### Conteúdo não confiável marca a sessão (S-06)
Página da web, resultado de busca e resposta de MCP podem trazer instruções escondidas. O vazamento precisa de três coisas na mesma sessão: dado privado, conteúdo não confiável e canal de saída (ADR 0029).
- **Marca.** WebFetch, WebSearch e MCP sem confiança do usuário gravam uma marca da sessão em `.aisef/runtime/untrusted/`, por 60 minutos (`untrusted_ttl_minutes` no config.json). MCP no `mcp_allow` ou com `aisef_mcp.py trust` não marca.
- **Com a marca**, saída de dados com arquivo (`curl -d @arquivo`) passa a exigir aprovação reforçada, escrita em config/CI deixa de ser coberta pela autorização de escopo e qualquer comando de rede (`curl`, `wget`, `ssh`, `Invoke-RestMethod`, também dentro de `bash -c`) pergunta. O motivo diz de onde veio a marca e quantos minutos faltam.
- Apagar ou reescrever a marca é decisão do usuário; marca ilegível conta como marca.
- Suíte nova `test_taint.py` (28 casos) e 4 casos no corpus do gateway.

### Dependência nova pergunta e é conferida (S-05)
`npm install X` e `pip install X` passavam direto, e instalar um pacote roda código dele. Modelos inventam nomes de pacote; quem registra o nome inventado ganha execução no projeto (ADR 0028).
- **Gateway.** Pacote novo por `pip`, `uv add`/`uv pip`, `poetry add`, `pdm add`, `npm install|i|add`, `pnpm add`, `yarn add`, `bun add`, `cargo add`, `go get`, `dotnet add package`, `gem install` e `composer require` pergunta, inclusive dentro de `bash -c`. Instalar o que já está declarado (`npm ci`, `npm install` sem nome, `pip install -r`, `pip install -e .`, `uv sync`, caminho local) segue livre.
- **`aisef_deps.py check <ecossistema> <pacote>`.** Confere se o pacote existe no registro (senão: "não existe no registro, possível pacote inventado"), há quantos dias saiu a primeira versão (menos de 30 é alerta) e os avisos do OSV, com `MAL-*` como malicioso.
- **Rede só quando o usuário pede.** Por padrão o motivo da pergunta sugere o comando. Com `"dependency_check": "online"` no `.aisef/config.json`, o gateway confere sozinho (até 3 pacotes por comando) e mostra o resultado no motivo.
- Corpus do gateway: 188 casos (20 novos, 2 contornos). Suíte nova `test_deps.py` (33 casos, sem rede).

### Sandbox estrito nos perfis `team` e `regulated` (S-04)
O gateway é um hook no seu próprio usuário (ADR 0027); o isolamento de verdade é o sandbox nativo do Claude Code.
- **Setup.** Com `profile` `team` ou `regulated`, o item `sandbox` do `aisef_setup.py` grava no `.claude/settings.json` do projeto `enabled: true`, `allowUnsandboxedCommands: false` (fecha a saída por `dangerouslyDisableSandbox`) e `filesystem.denyRead` com `~/.aisef` (chave e âncoras fora do alcance de qualquer comando), sem afrouxar nada que já estivesse mais fechado. Grava em qualquer sistema, porque é política do projeto. `failIfUnavailable` fica de fora de propósito: no settings do projeto ele impediria o Claude Code de abrir no Windows nativo.
- **Doctor.** Perfil exigente sem o sandbox estrito avisa o que falta; no Windows nativo, onde o sandbox não existe, recomenda WSL2 ou devcontainer. No `regulated` o aviso não se cala com `sandbox_reminder: false`. O perfil `solo` segue como antes.
- **Check.** Regra `PROFILE-SANDBOX` (aviso): perfil `team` ou `regulated` declarado no `config.json` sem o sandbox estrito no settings do projeto. Projeto sem perfil declarado não é cobrado.

### Evidência de TDD conferida no log assinado (E-01)
Os ciclos vermelho-verde do Execution Report eram declarados pelo próprio agente: o check conferia o código de saída e o horário que ele escreveu, sem olhar o que de fato rodou. Pior: o hook de auditoria só ouvia o `PostToolUse`, que o Claude Code dispara apenas quando o comando dá certo, então o vermelho (o teste falhando) nunca chegava ao log.
- **O log grava o resultado.** O hook passa a ouvir também o `PostToolUseFailure` de Bash e PowerShell e grava `exit_code` em cada comando: 0 no sucesso, o `N` da primeira linha `Exit code N` na falha (`failed`, e `interrupted` quando foi interrompido).
- **Regra nova `TDD-EVIDENCE-UNBACKED`** (`check_rules_4.py`). Cada fase de cada ciclo precisa de um comando no log com o mesmo texto (sem o `cd <pasta> &&` do início), o mesmo resultado (falhou no vermelho, passou no verde), até 15 minutos do horário declarado, e o vermelho antes do verde. Erro nos perfis `team` e `regulated`, aviso no `solo`. O agente não faz nada a mais: o hook grava sozinho.
- Projetos que vêm de antes da 0.17 não passam a falhar: a regra só cobra ciclos cujo verde é posterior ao primeiro comando com resultado no log.
- O bloco de TDD dos executores diz que a execução fora do log não vale como evidência. Suíte nova `test_tdd_log.py` (18 casos).

### Gateway: sete contornos fechados (S-03)
A análise rodou o gateway num projeto de teste e passou sete comandos sem nenhuma pergunta. Agora:
- **Chave e âncoras na home.** O nome partido por aspas ou escape (`~/.ais''ef/keys`, `.ai"s"ef`, `.ais\ef`) é negado como o nome inteiro. Caminho da home montado por variável perto de `keys`, `anchors` ou `aisef` (`d=.aisef; cat ~/$d/keys/x`) e curinga que cobre a pasta do AISEF (`cp -r ~/.ais* /tmp`) viram pergunta, porque o gateway não consegue provar aonde vão.
- **Script que lê a chave depois.** Write, Edit e MultiEdit cujo texto monta o caminho da chave ou das âncoras na home (`expanduser`, `Path.home`, `~/.aisef/keys`) perguntam. Citar `.aisef/keys/` do projeto (a chave pública) segue livre.
- **Deploy por script do projeto.** `npm|pnpm|yarn|bun run deploy|release|ship` e `make|just|task deploy|publish|ship` contam como deploy (negado sem aprovação reforçada). `make release` pergunta.
- **Saída de dados com arquivo.** `curl -d/-F/--data-binary @arquivo`, `curl -T`, `wget --post-file`, `Invoke-WebRequest -InFile` e `scp`/`rsync` para outro host perguntam; com arquivo sensível (`@.env`) são negados.
- **Hook do Git plantado.** Escrever em `.git/hooks/`, `.githooks/` ou `.claude/hooks/`, pela ferramenta de arquivo ou pelo shell, vira `config_ci_iac` e pergunta: o hook rodaria no seu próximo commit, fora do gateway.
- Corpus do gateway: 168 casos, 65 contornos (antes 144 e 48), mais 7 casos de Write/Edit no `test_gateway_corpus.py`.

### CI mais fechado e suíte mais rápida (H-05)
- O token do CI só lê o repositório (`permissions: contents: read`), e as Actions ficam fixadas pelo SHA do commit, com a tag no comentário.
- O CI e a Action `aisef-verify` instalam o `requirements-dev.lock`: versões exatas com hash (`--require-hashes`), gerado pelo `uv pip compile --universal`. O `requirements-dev.txt` segue como entrada legível.
- A Action recebe as entradas por variável de ambiente, não mais interpoladas no script (evita injeção de comando por uma entrada maliciosa).
- `run_tests.py --jobs N` roda as suítes em paralelo (de mais de 10 para 5 minutos no Windows com 6) e `--only <texto>` roda só as suítes daquela área.

### README sem promessa maior que o código (D-03)
"None get through" saiu dos três READMEs. Entrou a seção "O que o gateway não garante": é um hook no mesmo usuário do sistema, não vê o que um script escrito agora fará depois, e a fronteira de verdade é o sandbox ou um devcontainer.

## 0.16.0 (2026-11-25)

### Outra sessão no mesmo projeto: detecção e coordenação
Duas sessões do Claude Code no mesmo projeto (mesma pasta ou worktrees) refaziam o trabalho uma da outra sem saber, e um `git add -A` podia levar o trabalho da outra para o commit. Agora cada sessão deixa um registro em `.aisef/runtime/sessions/` (fora do Git; worktrees gravam no projeto principal), com batimento pelo gateway e os arquivos editados pela auditoria (`core/aisef_sessions.py`).
- **Áreas separadas.** Cada sessão reserva a sua área (`aisef_sessions.py claim`); ao disparar uma fatia, a reserva é automática (`scope.paths_allowed` + `exclusive_files`) e é solta quando o executor entrega. Quando aparece outra sessão, ou a área dela muda, o gateway avisa as demais (uma vez por mudança) para ficarem fora dela e reservarem a sua; `claim` sobre uma área já reservada sai 3 para combinar com o usuário.
- **Barreira.** Editar na área reservada por outra sessão, ou num arquivo que ela tem alterado sem commit, faz o gateway perguntar, dizendo quem, onde e como ver o diff.
- **Antes de commit, push, PR ou merge**, o gateway mostra as mudanças sem commit das outras sessões (arquivos, branch, diffstat e `git -C <pasta> diff HEAD`), inclusive na mesma pasta. As worktrees das fatias da própria sessão não contam; o que já foi commitado lá, ou está esquecido há dias sem sessão, não incomoda.
- O doctor avisa no início da sessão; `aisef_sessions.py status --diff` mostra tudo; a skill `aisef` explica o procedimento.

### Painel com informação certa e mais fácil de ler
Veio do uso real (HireMe, 8 features e mais de 2.000 eventos no log): o painel mostrava features aceitas como "Aprovada p/ execução", misturava fatias de features diferentes nas mesmas ondas, acendia alarme vermelho em fatias já concluídas e contava zero trabalho para revisores e validador.
- **Feature aceita aparece como aceita.** O estado vem do pedido `feature_acceptance` mais recente da feature: aceite aprovado com todas as fatias encerradas vira "Aceita" (com a data) e a etapa "Encerrada" fica concluída, mesmo com o contrato ainda em `approved_for_execution`. Aceite recusado e alterações pedidas aparecem como tal; fatias encerradas sem aceite decidido viram "Aguardando aceite", e feature com fatia já despachada vira "Em execução". Campos novos `effective_status` e `accepted_at` em `features` (opcionais no schema). Em Features e fatias, as aceitas ficam recolhidas num bloco.
- **Mapa dos agentes refeito.** Um seletor de feature no topo da tela comanda os três blocos (sem escolha: as features em andamento; sem nenhuma, a visão geral com uma linha por feature, e o clique foca nela). Cada agente registrado vai para a fatia em que trabalhou (o `task_id`, o que valida ou a fatia citada na descrição, como "Validar onda: T-017"); sem fatia, para a feature citada ("FEAT-005 review"), no fechamento dela; sem nenhuma, "fora de feature". A fase vem do papel: executar, revisar, validar ou apoio.
  - **Mapa de execução:** as ondas da feature em colunas (com a data do despacho) e cada fatia num cartão com estado, duração e os agentes que trabalharam nela em pílulas por fase, sempre com a contagem ("2 executores", "8 revisores"; com três fases ou mais, o nome curto: "4 exec · 9 rev · 3 valid"); a pílula abre o agente. As setas são as dependências, e a última coluna é o fechamento (revisão final e aceite). Some o nó solto do orquestrador e os selos flutuantes. Novo `live.board.feature_waves`.
  - **Em paralelo vira linha do tempo:** uma raia por fatia da feature em foco (e uma pelo fechamento), cada barra é um agente colorido pela fase, e agentes simultâneos empilham na raia. Os períodos sem atividade (mais de 20 min, medidos pelas ações dos agentes, não pela barra inteira) viram um corte hachurado com a duração, então dois dias de trabalho cabem sem virar pontinhos; a escala se ajusta à largura e a rolagem abre no mais recente. Na visão geral, uma raia por feature com uma subfaixa por fase. Acabam as 30 raias chamadas só "validator". Sem os hooks de subagente, a raia usa os períodos da própria fatia.
  - **Quem disparou quem:** orquestrador > feature (recolhível, aberta a que está em foco) > fatia > agentes em ordem de início, com hora, papel, o que fez e duração; subagente fica embaixo de quem o disparou. O comando bruto saiu da lista e fica na gaveta do agente.
  - **Visão geral em cartões:** uma grade com um cartão por feature: estado, título, as ondas em quadradinhos coloridos pelo estado de cada fatia até o aceite, fatias concluídas, agentes, duração e uma barra com os agentes por fase. O clique abre o fluxo da feature.
  - **Gaveta maior e legível:** até 560 px de largura, fundo opaco, texto de 14 px, título inteiro, ações e passos sem corte, e os agentes da fatia agrupados por fase com hora de início e duração.
  - **Barras de rolagem** finas e na cor do tema, no claro e no escuro.
  - A fase do agente vem primeiro do papel e só depois da descrição: um executor com "revisão" na descrição não conta mais como revisor.
- **Alarme do gateway só quando pesa.** A negação vira selo vermelho só quando a fatia está ativa (rodando, validando, esperando você ou reprovada) e nada aconteceu depois dela. Nas demais, o nó ganha um ícone neutro discreto e a gaveta mostra o histórico (quantas, a última, o motivo); nas raias, as negações antigas ficam em cinza.
- **Agentes: trabalho pelo papel real.** A contagem vem dos relatórios: fatias executadas, revisadas e validadas (campo `work` em `agents`), em vez de "0 fatia(s) atribuída(s)" para revisores e validador. Status traduzido ("ativo · livre"), id sem repetir o papel, agentes sem trabalho recolhidos. Agente sem `SubagentStop` parado há mais de 2 h, ou cuja fatia já terminou, deixa de contar como rodando (`end_missing`), e start repetido do mesmo agente não duplica a linha.
- **Histórico legível.** "2.178 eventos" e "sequência #2177" em vez de números que pareciam anos; linha do tempo agrupada por dia ("Hoje, sábado, 21/11"); o id não se repete no texto; negação do gateway mostra o motivo e o comando resumidos (campo `detail` na linha do tempo); hash e prev ficam sob demanda ("Mostrar hashes"), com o número do evento discreto. O selo do topo diz "evento #N".
- **Cards do mapa.** Título em até 2 linhas com reticências e o título inteiro ao passar o mouse; duração explícita ("levou 21 min", "há 12 min"); horários com data quando não são de hoje, também na gaveta e nas raias.
- **Custo de atenção explicado.** Mostra a composição (pedidos de aprovação + perguntas do gateway, com barra), "6,3 interrupções por tarefa (139 ÷ 22 tarefas concluídas)", o que significa "aprovadas de primeira" e uma nota sobre o que conta como interrupção.
- **Faixa de estados.** Mostra até 3 ids e "+N · ver todas"; o clique filtra e leva à tabela de fatias.
- **Engenharia.** Seletor de blueprint (padrão: o mais recente), em vez dos blueprints empilhados; o card de endpoints só aparece quando há endpoints; sem ligações entre componentes, eles aparecem em cartões em vez de um diagrama de caixas soltas.
- **Governança.** Sem decisão pendente, uma faixa compacta substitui a coluna vazia; Decididas ganha filtro por tipo e por feature (que também filtra decisões e riscos) e "Ver todas" (lista completa em `approvals.decided`).
- **Rastreabilidade.** Requisitos agrupados por feature (aceitas recolhidas), sem o id repetido; a evidência usa só o relatório do executor e explica o caso sem testes ("sem testes automatizados · 3 critérios atendidos", com "validada" quando há validação independente). Execuções ganham `kind` e `agent_id`.
- **Coluna TDD com 0/0 em toda fatia revisada.** A contagem guardava só o último relatório lido da tarefa, e os relatórios de revisor e validador (sem ciclos) zeravam o que o executor registrou. Agora os ciclos somam entre as tentativas do executor e relatórios sem ciclos não contam (`tdd_counts`).
- **Última ação sem o `cd <pasta> &&` do início.** Na equipe, no mapa e na gaveta, o caminho local do projeto não empurra mais o comando útil para fora da linha.
- **Favicon embutido** (data URI): acaba o 404 de `/favicon.ico` no console. O seletor de feature não estoura mais a largura no celular.
- **Painel: arrastar para navegar.** O mapa de execução e as raias "Em paralelo" rolam segurando o botão esquerdo do mouse e arrastando (a mão aparece quando há o que rolar). Um arrasto não vira clique, então o clique simples num nó continua abrindo a gaveta; o toque segue com a rolagem nativa; a atualização ao vivo espera o arrasto terminar. Coberto pelo autoteste no Chrome.

### Repositório sem commit e limpeza de branch sem remoto
Também veio do uso real (HireMe): o projeto tinha `git init`, mas nenhum commit, e o verify pulou a varredura de segredos e o diff sem que ninguém avisasse.
- **Verify sem commit.** A varredura de segredos e o resumo do diff não pulam mais num repositório sem commit: comparam com a árvore vazia, o que cobre tudo que está no index (o que o commit inicial levaria). Antes, o commit inicial, o que mais leva `.env` e chave, passava sem varredura nenhuma.
- **Ação `first_commit` no `next`.** Quando o repositório existe e não tem nenhum commit, o `next` mostra a ação com os comandos (`git add -A`, varredura de segredos do verify no index, commit) e o pedido de aprovação (`git_operation commit`). É só aviso, como o `setup_remote`: não conta como trabalho pendente e não impede o `stop_reason`. O doctor avisa o mesmo no início da sessão (`commit_advice`).
- **`git_state` sem commit.** Passa a devolver `has_head` e a branch real pelo HEAD simbólico (`symbolic-ref`), em vez de `"HEAD"`.
- **Limpeza de branch sem remoto.** Sem o remote do `git.remote`, `delete_merged_branch` sugere só a exclusão local (`git branch -d`) e pede o merge local em `base_branch` (`git branch --merged`), em vez de `git push --delete` e do merge do PR.
- As skills `aisef-init` e `aisef` explicam as duas situações.
- **Mapa de agentes: subagente na onda errada.** O `match_parents` ligava cada `SubagentStart` ao disparo livre mais antigo do mesmo papel. Um disparo que nunca virou start (negado, cancelado), ou que foi gravado depois do seu start (o hook do disparo era assíncrono), ficava livre para sempre, e cada subagente seguinte do mesmo papel herdava o disparo anterior: caía na coluna de uma fatia antiga, com a hora de despacho de outra onda, e o hook podia gravar `task_started` da fatia errada no log. Agora o disparo só vale perto do start (até 5 min antes, 1 min depois), e o hook do disparo (PreToolUse `Agent|Task`) é síncrono.

## 0.15.5: repositório remoto conferido antes do primeiro push
Veio do uso real: no projeto de teste, os pushes não funcionavam porque ninguém conferiu se o projeto tinha repositório no GitHub.
- **`next` com a ação `setup_remote`.** Quando o projeto usa o fluxo de branch (`git.branch_per_feature` ou `git.delete_branch_after_merge`) e não é repositório Git, ou não tem o remote, o `next` mostra a ação com:
  - o `check` (`gh repo view <nome>`);
  - o `if_exists` (`git remote add`);
  - o `if_missing` (`gh repo create --private --source . --remote origin`);
  - sem repositório, também o `git init -b <base>`.

  É só um aviso: não conta como trabalho pendente e não impede o `stop_reason`. O `git_state` passa a ler a URL do remote, sem rede.
- **Doctor avisa no início da sessão.** Avisa quando o repositório não tem o remote, ou quando não é repositório Git mas o fluxo de branch está ligado. O aviso manda perguntar ao usuário se o projeto já existe no GitHub antes de criar outro.
- **aisef-init e aisef.** O init confere o repositório e o remote antes de qualquer commit, e nunca supõe que o repositório não existe: pergunta ao usuário o dono e o nome e confere com `gh repo view`.
- **Gateway: remoto é decisão do usuário.** `git remote add/set-url/remove/rename` e `gh repo create/delete/rename/edit/archive/fork` viram a operação nova `remote_config` (`approve_operation`), na política e nos schemas. Antes, os dois passavam sem perguntar. `git remote add` também deixou de contar como leitura no modo Ask. `git ls-remote` passou a ser leitura e não pergunta mais. O corpus ganhou 6 casos (144).

## 0.15.4: coluna da direita na altura do artefato
- **Um bloco só não estica mais.** Na tela Agora, quando a coluna da direita tem um bloco só (sem decisão pendente, só o custo de atenção), ele fica com metade da altura do mapa (cerca de 290 px), a mesma de quando há dois blocos, como no artefato aprovado. Antes, ele esticava até os 600 px do mapa e ficava com um vazio grande. Com dois ou mais blocos, eles continuam dividindo a altura em partes iguais.

## 0.15.3: tempo ativo e mapa com altura fixa no painel
- **Tempo ativo no topo.** No modo ao vivo (`--serve`), o indicador passa a mostrar há quanto tempo o painel está aberto ("ao vivo · ativo há 12 min"). Antes, ele mostrava o tempo desde a última leitura do servidor, que volta a zero a cada 3 s e por isso ficava sempre em "há 0–3 s". A hora em que o painel abriu e a última leitura ficam no texto que aparece ao passar o mouse. O texto também deixou de sumir entre 761 e 1180 px de largura.
- **Os tempos decorridos andam sozinhos.** "Rodando há", "esperando você há" e os tempos do mapa e das raias congelavam entre uma mudança e outra do `.aisef/`. No modo ao vivo, o painel agora redesenha a cada 30 s quando nada mudou, mantendo a rolagem (também a vertical), os detalhes abertos e a gaveta. Isso não acontece se você estiver digitando, selecionando texto ou com o zoom ou a busca abertos.
- **Mapa de execução com altura fixa (600 px).** Na tela Agora, com duas colunas, o mapa tem altura fixa e rola por dentro. Os blocos da direita (decisões pendentes e custo de atenção) dividem essa altura em partes iguais, e cada um rola por dentro quando o conteúdo não cabe. O link "Ver as N decisões" fica com a altura natural. Com uma coluna (até 1100 px), nada muda.

## 0.15.2: maturidade, combinações de modos e números do README
- **Teste de combinações de modos (H-04).** Novo `core/test_modes.py`, com git de verdade. Roda o ciclo inteiro de uma feature em 48 combinações: perfil (solo, team, regulated) × pedido (pequeno, com comportamento) × paralelismo (`paths`, `worktree`) × telemetria (`split`, `signed`) × log por pessoa (desligado, ligado). O ciclo passa por triagem, contrato ou caminho rápido, aprovação, despacho, edição pelo hook de auditoria, relatório com TDD, revisores, validação e conclusão. Depois rodam todos os leitores: check, verify do log, next, metrics, painel, grafo do sistema, OpenTelemetry, pacote de evidência e CI. Em cada combinação, o teste confere que:
  - o log verifica e o check não acusa erro;
  - cada evento cai onde o modo manda: no stream de quem executou ou no log do dono, na telemetria ou no log assinado;
  - os leitores veem o mesmo ciclo;
  - o caminho e a onda seguem o perfil e o paralelismo.

  São 772 verificações, e nenhuma combinação mostrou defeito.
- **Tabela de maturidade (`docs/reference/maturity.md`).** Para cada recurso da 0.13 em diante, a tabela diz se já rodou em uso real ou só no CI, se vem ligado e como voltar atrás. Por enquanto, todos estão no nível CI. O `gen_docs --check` falha quando o CHANGELOG cita um ID que não está na tabela.
- **Números do README conferidos (H-03).** O `gen_docs --check` compara com o código, nos dois idiomas, as regras do check, os casos e contornos do corpus do gateway, os agentes (total, núcleo e projeto Python) e as boas práticas. A seção de novidades fica de fora. As verificações viram um piso arredondado (**2.500+**), que o `run_tests.py` compara com o total medido: o piso não pode passar do total nem ficar mais de 10% abaixo dele.

## 0.15.1: painel com custo de atenção e impacto
- **Custo de atenção na tela Agora (F-09).** Novo card na coluna da direita com interrupções (pedidos ao Approval Center mais prompts do gateway), interrupções por tarefa concluída, taxa de aprovação na 1ª validação e mediana de tokens por tarefa concluída. Os dados saem do `build_panel.py` (`attention` no `panel-data`), com a mesma conta do `metrics`.
- **Filtro "Impacto de" na Rastreabilidade (G-07).** Digite um requisito, uma tarefa ou um arquivo (aceita `\` e `./`) e a tela mostra só os requisitos ligados a ele, pelo escopo das tarefas e pelos arquivos que os relatórios mudaram (`files` em cada linha da RTM). O filtro sobrevive a recarregar.
- **Tela Agora mais limpa.** O bloco "Próximo passo" saiu da coluna da direita, e o mapa de execução acompanha a altura dela, com as faixas das ondas até a legenda.

## 0.15.0: times e auditores ([plano](docs/plan/plano-0.13-0.15.md))
- **Um log por pessoa (T-04 + T-05, [ADR 0026](docs/adr/0026-log-por-pessoa.md)).** Com `aisef_streams.py enable` (decisão do usuário), o log atual vira o stream do dono, sem reescrever nada.
  - **Stream de cada pessoa:** fica em `.aisef/audit/streams/<id>/`, com cadeia, `log_id`, chave Ed25519, ids de evento e `head.json` próprios. A identidade vem do `AISEF_USER` ou do e-mail do Git.
  - **Merge sem conflito:** cada pessoa só anexa aos próprios arquivos, então o merge do Git não conflita no log.
  - **Decisões:** aprovações e aceites saem assinados pela chave de quem decidiu.
  - **Leitura:** os leitores recebem os streams juntos, em ordem de tempo.
  - **Verificação:** o `verify`, o painel e a Action verificam stream a stream; o check usa a posição para a ordem das correções e confere o tempo dentro de cada stream. Na PR, apagar ou cortar o stream de alguém é pego.
  - **Sem streams, nada muda.** Teste com git de verdade, duas pessoas e um merge em `core/test_streams.py` (17).
- **Exportação OpenTelemetry (T-03).** Novo `core/aisef_otel.py export --out traces.json`, que gera OTLP/JSON sem modelo e sem rede, para enviar a um coletor OTLP/HTTP ou importar num backend:
  - um trace por feature, com id estável entre exportações;
  - span raiz da feature, com as decisões do usuário e do gateway como eventos;
  - um span `invoke_agent <papel>` por tentativa, seguindo as convenções GenAI do OTel (`gen_ai.operation.name`, `gen_ai.agent.name`, `gen_ai.request.model`, `gen_ai.usage.*` vindos do `usage.jsonl`) mais `aisef.*` (tarefa, tentativa, nível e resultado, com status de erro na reprovada);
  - spans filhos `execute_tool <ferramenta>` para as chamadas do subagente, do log e da telemetria.

  As convenções GenAI ainda estão em desenvolvimento no OTel; `gen_ai.provider.name` não é usado porque saiu dos spans internos de agente. Testes em `core/test_otel.py` (12).
- **Pacote de evidência por feature (T-02).** Novo `core/aisef_evidence.py build --feature --out` junta, numa pasta:
  - Feature Contract (requisitos, spec, RTM, triagem), Task Contracts, Execution Reports e os pedidos do Approval Center;
  - os eventos assinados da feature, completos, e as chaves públicas;
  - o resultado do verify do log e do aisef-check;
  - uma tabela de controles com o status calculado e onde está cada evidência: SOC 2 CC8.1 (gestão de mudanças) e ISO/IEC 27001:2022 A.8.32 (gestão de mudanças) e A.5.3 (segregação de funções).

  O pacote se verifica sozinho, sem o projeto (`verify --pack`): o `manifest.json` tem o sha256 de cada arquivo, e cada evento tem o hash recalculado e a assinatura Ed25519 conferida com a chave do pacote. Um evento adulterado é pego mesmo que o manifesto seja refeito. É material para o auditor, não certificação. Testes em `core/test_evidence.py` (12).
- **GitHub Action `aisef-verify` (T-01).** Composite action em `.github/actions/aisef-verify/`, que roda o novo `core/aisef_ci.py`, só com as chaves públicas. A Action falha quando:
  - o log assinado não confere (cadeia de hash, Ed25519 e o `head.json` versionado);
  - o aisef-check acusa erro (com `strict`, também aviso);
  - no modo PR, o log não contém mais o último evento da branch base com o mesmo hash. Isso pega o corte do fim do log com um `head.json` antigo restaurado, que tem assinatura válida;
  - no modo PR, a PR toca uma tarefa (pelo contrato ou por um arquivo do escopo) que está executada e não validada.

  O resumo em markdown vai para o job summary. O CI do próprio repositório roda a Action sobre o projeto de demonstração. Testes com git de verdade em `core/test_ci.py` (11). Para usar em outro repositório: `uses: NowItMakesSense/aisef/.github/actions/aisef-verify@main`, com `fetch-depth: 0` no checkout.
- **README reposicionado (D-02).** Em inglês e em português, o README abre pela trilha de evidência: o que só o AISEF cobre (regra aplicada em código, log assinado e por pessoa, rastreabilidade até a prova, verificação em cada PR, pacote para o auditor, OpenTelemetry) e para quem ele é. A equipe de agentes virou uma seção, com núcleo e estendido, e os números foram atualizados (166 regras, 1.818 verificações, 138 casos do gateway).
- **Roadmap em ordem e conferido (H-02).** `docs/roadmap.md` separa as próximas versões das entregues, em ordem, e o `tools/gen_docs.py --check` (que roda no `run_tests.py`) falha quando uma versão do CHANGELOG não aparece no roadmap.

## 0.14.0: grafo do sistema, workflow declarativo, log em camadas e worktrees ([plano](docs/plan/plano-0.13-0.15.md))
- **Worktree por fatia (L-02).** Com `config.json` → `"parallel": {"mode": "worktree"}`, fatias com arquivos em comum entram na mesma onda, cada uma no seu worktree (`.aisef/worktrees/<T>`, branch `slice/<feature>/<T>`, fora do Git). O `next` e o `dispatch` trazem o comando de criar o worktree, e o prompt manda o agente trabalhar e commitar lá. O `complete` traz os comandos de integrar. No gateway:
  - são livres (`worktree_local`): `git worktree`, `git branch -d` de `slice/*` já integrada, `git merge --abort` e trazer a branch da feature para a fatia;
  - o merge da fatia na branch da feature é `git_feature_branch`/`merge`, coberto pelo mesmo escopo do push;
  - commit na branch da fatia é livre;
  - um único `cd` ou `git -C` para dentro do projeto passa a revelar a branch, em vez de deixá-la desconhecida;
  - `-D` continua reforçado, e push da fatia continua pedindo.

  Conflito no merge vira `task_rejected` com `merge_conflict`, e a nova tentativa reaproveita o worktree. O padrão continua `paths`. Regra nova `CONFIG-PARALLEL` e migração `0.14-worktrees-ignore`. Teste de ponta a ponta com git de verdade em `core/test_slices.py` (24): duas fatias no mesmo arquivo, a primeira integra e a segunda conflita.
- **Worktree grava no `.aisef` principal (L-02a).** `aisef_git.aisef_root` lê o `.git` do worktree (`gitdir:` e `commondir`), sem subprocesso, e todos os hooks (gateway, auditoria, subagentes, doctor, nudge do grafo, modo Ask) e a CLI do `aisef_project` passam a usar o `.aisef` do repositório principal. Assim, um agente num worktree não divide o log assinado, as aprovações nem o runtime. Testado com `git worktree add` de verdade (`core/test_worktree.py`, 10).
- **Custo de atenção como métrica (F-09, parte de cálculo).** O `metrics` ganha `interruptions`: quantas vezes o usuário precisou parar (pedidos ao Approval Center mais prompts do gateway), no total e por tarefa concluída. O card na tela Agora do painel fica para uma prévia do desenho, como manda a regra de interface.
- **Log em camadas (F-05).** Novo `core/aisef_telemetry.py`. Com `config.json` → `audit.telemetry = "split"` (padrão dos projetos novos), as edições de arquivo e as chamadas MCP liberadas vão para `.aisef/telemetry/telemetry.jsonl`: cadeia de hash própria (alteração e remoção são detectadas), sem assinatura, fora do Git, com rotação e a mesma trava do log. O log assinado fica com o ciclo de vida, as decisões, os comandos de shell (de onde sai o consumo da aprovação reforçada) e tudo o que o gateway negou ou perguntou. Numa feature típica, `tool_used` passa a ser menos da metade do log assinado. Projetos antigos continuam em `signed` até o `migrate` (nova migração `0.14-telemetry`). O `metrics` conta a telemetria à parte, e o check ganha o aviso `TELEMETRY-CHAIN`. Testes em `core/test_telemetry.py` (16).
- **Workflow declarativo (L-03).** O fluxo do AISEF virou dado, numa fonte só: `core/workflow.v0.1.json`, com schema próprio. O arquivo guarda os estados da tarefa e a ordem deles, cada evento com o estado que produz e quem o registra, as fases com os passos e os portões, os tipos de pedido do Approval Center e os perfis de cerimônia. Passam a ler dele: o `next` (estado efetivo), o guia de fases, a triagem, o `aisef_new` (caminho rápido) e o check (`PROFILE-*`). Nada mudou de comportamento: os valores eram idênticos e a suíte inteira passa. Novo `core/aisef_workflow.py check|show`, que confere a coerência (evento com estado que existe e que está no log de auditoria, cada tipo de pedido com o seu portão, perfis iguais aos aceitos no config). Os perfis da L-04 viraram sobreposições do workflow. Testes em `core/test_workflow.py` (20).
- **Grafo do sistema consultável (G-07).** Novo `core/aisef_sysgraph.py`, sem modelo: `impact --req` (tarefas, critérios, testes, arquivos do escopo e dos relatórios, evidências e elementos do blueprint), `impact --file` (requisitos e tarefas que tocam o arquivo, pelo escopo ou pelo que os relatórios registraram) e `why --task` (requisitos com origem, decisões, ADRs, blueprint e caminho da triagem). A reabertura de feature começa a Impact Analysis por ele, e o `rebase-req` aponta para ele quando uma tarefa iniciada fica bloqueada. Testes em `core/test_sysgraph.py` (16). O filtro "impacto de" no painel fica para quando houver o desenho aprovado da tela.
- **Módulos menores, sem mudar comportamento (H-01).** Nenhum módulo do núcleo e dos hooks passa de 500 linhas (antes: `aisef_project.py` 1.300 e `check_project.py` 1.141):
  - `aisef_project.py` virou fachada com a CLI; o código foi para `aisef_base`, `aisef_audit_log`, `aisef_agents`, `aisef_requests` e `aisef_waves`. Quem faz `import aisef_project` continua igual;
  - a `check()` do check virou um registro de grupos de regras (`check_project.RULE_GROUPS`) em `check_rules_1..3.py`, com as regras sem mudança (a referência de regras gerada ficou idêntica);
  - `gateway.py` → `gateway_rules.py` (padrões e classificação), `aisef_context.py` → `aisef_context_aux.py`, `build_panel.py` → `panel_mermaid.py`, `aisef_next.py` → `aisef_guide.py`, `aisef_detect.py` → `aisef_detect_rules.py`, `aisef_new.py` → `aisef_rebase.py`. Cada original reexporta o que saiu. Latência do gateway igual (mediana 154 ms).

## 0.13.0: custo, atrito, loop e gateway ([plano](docs/plan/plano-0.13-0.15.md))
- **Grafo nativo de imports (G-06).** Sem o Graphify, o pacote de contexto passa a ter raio de impacto mesmo assim:
  - novo `core/aisef_imports.py` (fonte única dos regex de import, também usada pelo radar) resolve cada import para o arquivo do repositório em Python, TypeScript/JavaScript, Java/Kotlin, C#, Go, PHP, Ruby, Dart e Rust; import ambíguo demais é descartado, e biblioteca externa fica de fora;
  - `aisef_graph.py build-native` grava `.aisef/runtime/graph.json` (fora do Git) no formato do Graphify, e o `pack` o reconstrói sozinho quando um arquivo de código muda, entra ou sai;
  - o `pack` usa, nesta ordem, o Graphify, o grafo nativo e nenhum. O `context_mode` ganha o valor `native`;
  - 5.000 arquivos em cerca de 1,2 s; conferir que nada mudou leva cerca de 0,2 s. Testes em `core/test_graph.py`.
- **Catálogo em núcleo e estendido (C-04).** Um projeto Python novo começa com 15 agentes, não 33:
  - campo `tier` no catálogo: os papéis `always` são o núcleo (13 subagentes: executores, `code-reviewer`, `database-reviewer`, `pr-test-analyzer`, `security`, `validator`, `planner`, `architect`, `code-explorer`); com `tier: extended` (qa, doc-updater, e2e-runner, code-simplifier, refactor-cleaner, performance-optimizer, spec-miner, docs-lookup, commit-reviewer e outros) só entram por pedido (`agents --roles`);
  - o `architecture-reviewer` entra quando um estilo de arquitetura é detectado ou adotado;
  - projetos existentes não mudam: contratos já criados continuam;
  - `metrics` ganha a seção **Agentes**: tarefas, despachos e 1ª validação por executor, vereditos por revisor, execuções e tokens por papel, e os contratos ativos que nunca trabalharam;
  - novo `tools/agent_usage.py`: soma vários projetos e lista os papéis nunca usados (insumo da revisão do catálogo, C-05).
- **Triagem em código e caminho enxuto (C-01, [ADR 0023](docs/adr/0023-triagem-em-codigo-e-caminho-enxuto.md)).** A escolha entre caminho rápido e ciclo completo saiu do modelo:
  - novo `core/aisef_triage.py` devolve `quick`, `lean` ou `full` com os motivos. Força `full`: recurso sensível pela classificação do gateway, migração, auth, tipos `api`/`schema`/`security`/`ci`/`infra`/`dependency_breaking`/`public_contract`/`cross_module`, risco alto, mais de uma fatia, mais de 5 arquivos ou tamanho desconhecido;
  - **caminho `lean`**: Feature Contract curto, uma fatia com TDD, sem blueprint, só o `code-reviewer`, validador independente e RTM completa. O brief leva a saída da triagem em `"triage"`, e o contrato a guarda;
  - perfil no `config.json`: `solo` usa a triagem; `team` (padrão sem perfil) só sugere o lean; `regulated` desliga o caminho rápido;
  - só se sobe de caminho: o `aisef_new` recusa descer, e o check ganha `TRIAGE-OVERRIDDEN-DOWN` e `TRIAGE-LEAN-SHAPE`;
  - skills `aisef` e `aisef-feature` (nova fase 0, Triagem) e eval `triage-choice`. Testes em `core/test_triage.py` (54).
- **Gateway lê comandos por tokens (S-01) e tem corpus de testes (F-02).** Novo `hooks/shell_parse.py`: além da linha original, o gateway classifica cada segmento sem aspas nem escapes e o que vai dentro de `bash -c`, `pwsh -Command`, `cmd /c`, `eval`, `$(...)`, crases, subshell, heredoc que alimenta um shell e prefixos (`env`, `sudo`, `nohup`, `timeout`, `xargs`...). Também classifica as strings de código inline (`python -c`, `node -e`). O pior nível vence, então nada afrouxa. Comando que vem de variável (`$X args`, `& $x` no PowerShell), `-EncodedCommand` e aspas sem fechar viram pergunta. `$AISEF_PYTHON` e `$PYTHON` contam como python. O corpo de heredoc é dado, não comando.
  - Contornos que passavam: `g"i"t push`, `bash -c "git push"`, `python -c "os.system('git push')"`, e `git -c chave=valor push --force`, que só perguntava em vez de negar (o `GIT_RE` agora pula as opções globais do git).
  - Falsos positivos corrigidos: `git --no-pager log` pedia aprovação; `git rm -r --cached` era lido como remoção recursiva.
  - Corpus em `hooks/corpus/gateway.jsonl`: 138 comandos, 48 tentativas de contorno, nenhuma passa. Latência do gateway igual (mediana de 151 para 153 ms no Windows).
- **A chave de assinatura fora do alcance dos agentes (S-02).** Qualquer acesso a `~/.aisef/keys` e `~/.aisef/anchors` é negado: Read, Grep, Glob, Edit, Write e comandos de shell, por caminho absoluto, `~`, `$HOME`, `$AISEF_HOME`, `$env:USERPROFILE` ou link simbólico. Antes, um `Grep` na pasta da chave lia o conteúdo sem perguntar, e `Edit` ou `echo >` reescreviam a âncora do head. A chave pública em `.aisef/keys/` do projeto continua como antes.
- **Orçamento e falta de progresso no modo contínuo (L-01 + L-06).** Novo `core/aisef_budget.py`.
  - **Orçamento por feature:** minutos desde a primeira delegação, tokens dos subagentes e despachos. Passou do limite, o `next` devolve `stop_reason: budget_exhausted`, logo depois de `critical_risk`, e não despacha mais nada da feature. Limites em `orchestration-defaults` → `budget` (480 min, 5 milhões de tokens, 30 despachos), ajustáveis no `config.json` (subir pede aprovação); o Feature Contract só pode baixar (`BUDGET-RAISED`). Não há limite em dólares: o AISEF não tem tabela de preços.
  - **Falta de progresso:** tarefa reprovada 2 vezes seguidas pelo mesmo motivo (assinatura da falha, sem números) vira `await_decision` com `source: no_progress`; só ela para, a onda segue.
  - **Agente parado:** tarefa em andamento acima de `limits.timeout_minutes` (padrão 60) vira `stale_agent`.
  - Testes em `core/test_budget.py` (22).
- **Ciclo de vida registrado pelo hook (F-04).** O hook de subagentes grava `task_started` (no SubagentStart) e `task_executed` (no SubagentStop, só com o Execution Report `executed` desta tentativa, levando os tokens), em nome do agente da tarefa. Só grava quando a ligação é exata: disparo "T-xxx:" do `dispatch`, sem dúvida de qual disparo, e papel igual ao `assigned_agent`. É idempotente. Sem relatório, o `next` passa a mostrar `await_decision` com `source: no_report`, em vez de esperar para sempre. O prompt do executor deixou de pedir `append`. Correção de quebra: um segundo start do mesmo agente consumia o disparo da próxima tentativa (`match_parents`). O registro do validador continua com o próprio validador.
- **Check com correção e `rebase-req` (F-07).** Cada achado pode trazer `fix` (`cmd` pronto ou `hint`), também no JSON; `check_project.py --fix` lista no fim os comandos, sem repetição. Regras de versão (`TASK-REQ-VERSION`, `PLAN-VERSION`, `PLAN-FEATURE-VERSION`, `RTM-TASK-NOT-LINKED`, `BP-FEATURE-VERSION`) apontam para o novo `aisef_new.py rebase-req --feature`, que leva as tarefas e o blueprint à versão atual: nova versão da tarefa cujo requisito mudou, só a base para as demais, e um `contract_changed`. Tarefa já iniciada ou blueprint que cita o requisito alterado não são reescritos: o comando pede reabertura ou nova versão do blueprint. O `next` ganha a ação `requirement_changed` e não despacha tarefa com requisito antigo. `VAL-NO-VALIDATOR`, `AGENT-PATH-CEILING`, `DESIGN-MISSING` e `STATE-*` trazem o passo de correção. Testes em `core/test_rebase.py` (28).
- **Git por risco (F-03, [ADR 0025](docs/adr/0025-git-por-risco.md)).** Numa branch de feature (`feat/*`), `git add`, `git switch`, `git checkout -b` e `git commit` não pedem mais aprovação (em dev e staging). O push da branch de feature para ela mesma é coberto por uma autorização de escopo nova, `git_feature_branch`, com `resource_filters.branches`, pedida junto com o plano. `main`, merge, release, `--force`, tags, exclusão e reescrita de histórico continuam como antes. A branch vem do `.git/HEAD`, sem subprocesso; quando não é conhecida (HEAD solto, `cd`, `git -C`), vale a regra antiga. Novo `core/aisef_git.py`; regra `AUTH-GIT-BRANCH`; contratos de agente existentes continuam valendo (quem tem `commit` pode commitar na feature; push fica com o orquestrador). Testes em `hooks/test_git_risk.py` (40).
- **Confiança em ferramentas MCP, com prazo (F-01, [ADR 0024](docs/adr/0024-confianca-mcp-com-prazo.md)).** Novo `core/aisef_mcp.py trust|revoke|list`: o usuário confia numa ferramenta ou num glob por até 7 dias, e o gateway para de perguntar; quando pergunta, a mensagem traz o comando. Ferramenta que executa código ou comandos (`execute_*`, `*_eval`, `run_*`, `sql`...) nunca entra por glob, nem no `mcp_allow`: só pelo nome exato ou com `--allow-code-execution`. Novo tipo `mcp_tool` no schema de autorização, com as regras `AUTH-SCOPE-TOO-LONG`, `AUTH-HISTORY` e `AUTH-EXPIRED` no check.
- **Sandbox nativo recomendado (F-08).** Onde o sandbox do Claude Code existe (Linux, macOS, WSL2), o `setup` ganha o item `sandbox` (`sandbox.enabled` no `.claude/settings.json`) e o doctor avisa quando ele está desligado; `"sandbox_reminder": false` no `config.json` silencia. No Windows nativo, nada muda. O gateway pergunta quando um comando pede para rodar fora do sandbox (`dangerouslyDisableSandbox`). Camadas: o sandbox isola, o gateway decide, o log prova.
- **Setup do init numa decisão só (C-03).** Novo `core/aisef_setup.py` junta o que eram quatro pedidos: ativar os agentes, as regras nativas de segunda camada, as boas práticas e a seção AISEF no `AGENTS.md` e no `CLAUDE.md` (acrescenta, nunca sobrescreve). A skill mostra o plano, o usuário desmarca o que não quer e um único `--apply` abre um prompt nativo e registra uma `decision_recorded`. Instalações de fora (Graphify, skills, plugins) continuam com o próprio prompt.
- **Gateway: instalar boas práticas é decisão do usuário.** `aisef_practices.py apply` e `aisef_project.py practices --apply` gravavam em `.claude/rules/` sem perguntar, embora a documentação dissesse que perguntavam. Agora o gateway pergunta.
- **`migrate` e `plugin_version` (F-06).** O init grava `plugin_version`; o doctor avisa quando o projeto está atrás do plugin. Novo `core/aisef_migrate.py`: migrações ordenadas e idempotentes, plano por padrão e `--apply` como decisão do usuário (o gateway pergunta), com evento `decision_recorded`. A primeira migração dá `profile: team` aos projetos antigos, preservando o comportamento.
- **Perfis de cerimônia (L-04).** `config.json` → `profile`; o init pergunta, com `solo` como padrão (`--profile`):
  - `solo`: a triagem escolhe entre rápido, enxuto e completo;
  - `team`: ciclo completo por padrão, como antes; o lean só é sugerido;
  - `regulated`: sem caminho rápido (`aisef_new quick` recusa) e novas regras `PROFILE-QUICK`, `PROFILE-TDD` (toda tarefa executora com TDD) e `PROFILE-BLUEPRINT` (risco alto exige blueprint);
  - `CONFIG-PROFILE` acusa perfil inválido. O gateway e o log assinado são iguais nos três.
- **Doctor que resolve o ambiente (C-02) e init só com log assinado (D5).**
  - novo `core/aisef_env.py`: quando falta `jsonschema` ou `cryptography`, procura outro Python que tenha as duas (PATH, sem o atalho da Microsoft Store, e `py -0p` no Windows) e diz o valor exato de `AISEF_PYTHON` para o `settings.json`; sem nenhum, mostra o `pip install` só do que falta, no Python dos hooks;
  - o doctor (SessionStart) usa esse diagnóstico;
  - **o `init` recusa sem a `cryptography`**, antes de criar qualquer arquivo, com o mesmo conselho. Projetos antigos sem assinatura continuam funcionando.

## 0.12.1: correções vindas do uso real e README novo
- **README novo** (inglês e pt-BR): a equipe de 66 agentes, as ferramentas, o radar de arquitetura e os números do benchmark na frente.
- **Gateway: leitura do log de auditoria pelo shell.** Um comando só de leitura que cita `.aisef/audit/` ou `.aisef/keys/` (por exemplo `grep ... .aisef/audit/log.jsonl | sort | uniq -c`) era negado como se fosse escrita. Agora passa, com o mesmo critério de leitura do modo Ask: nenhum redirecionamento e só comandos de leitura. Escrever (`>>`, `tee`, `sed -i`, `rm`...) continua negado. Achado no teste do deckloom.
- `aisef-init`: mostra o comando real do aisef-check (`check_project.py` com `--policy` e `--defaults`).
- **Decisão de arquitetura de nível de projeto.** `architecture_decision` aceita pedido sem `feature_id`, como na adoção do estilo de arquitetura durante a discovery, antes de existir feature. Os outros tipos de pedido continuam exigindo feature. O check e o painel tratam a ausência; no painel, o pedido aparece como "(projeto)". As skills `aisef-approve` e `aisef-discovery` explicam `feature_id` e `presented.evidence_ids` (pode ser `[]`; use o id do evento do `detect`). Bloqueava o T2 no deckloom.
- **Detecção:**
  - serviço com menos de 5 arquivos de código (por exemplo, só um `Program.cs` de health check) não sustenta "microsserviços" com confiança alta;
  - nova seção `modules`: dependências entre módulos do monólito modular. Importar a aplicação de outro módulo é permitido; importar o domínio ou a infraestrutura de outro módulo é a violação `cross-module-internal`.
  
  Achados no deckloom.
- Gateway: `git check-ignore`, `check-attr`, `ls-tree`, `rev-list`, `for-each-ref`, `cat-file`, `merge-base` e `name-rev` contam como Git só de leitura (citar `.aisef/keys/` num deles era negado), e também `git add`, `rm`, `clean` e `mv` com `-n`/`--dry-run`. Achado no deckloom.
- `aisef_practices.py` sem subcomando mostra a previa (`list`, exit 0) em vez de sair com erro de argumento (exit 2).

## 0.12.0: equipe, boas práticas e arquitetura (trilha E, port do ECC)
- **Catálogo de agentes (E0, ADR 0020).** `core/agents/catalog.v0.1.json` é a fonte única dos papéis: tipo (`executor`, `fixer`, `evaluator`, `validator`, `advisor`, `orchestrator`), ativação (`always`, `manual`, `stack:`, `arch:`, `domain:`), nível padrão na Model Policy, ferramentas e teto do Agent Contract, e prompt em `core/agents/prompts/<id>.md`.
  - `aisef_project`, `aisef_new`, `aisef_route`, `check_project` e `tools/gen_agents.py` leem do catálogo; `role_defaults` saiu da `model-policy.v0.1.json`.
  - Os enums de papel nos schemas viraram `pattern`; a nova regra **`AGENT-ROLE-UNKNOWN`** confere o papel contra o catálogo.
  - `init` e `agents` criam rascunhos só dos papéis que se aplicam ao projeto; `agents --roles x,y` cria os pedidos, inclusive os `manual`.
  - `aisef_catalog.py check|list`; testes em `core/test_catalog.py`. Os 10 agentes atuais geram os mesmos `.md`, byte a byte.
- **Equipe de agentes do ECC (E3 e E4): 56 papéis novos, 66 subagentes no total.** Texto adaptado do ECC (MIT, `THIRD_PARTY_NOTICES.md`), com blocos comuns por tipo gerados pelo `gen_agents`:
  - **avaliador**: filtro de confiança acima de 80%, prova obrigatória para CRITICAL e HIGH, zero achados é válido, lista de falsos positivos, veredito APPROVE/WARNING/BLOCK;
  - **corretor**: diff mínimo e nunca afrouxar lint, tipos ou testes para passar;
  - **consultor**: investiga e propõe, decisão é do usuário.
  - **Sempre ativos (22):** planner, architect, code-architect, code-explorer, spec-miner, code-reviewer, architecture-reviewer (novo, confere o estilo aprovado e a regra de dependência), database-reviewer, silent-failure-hunter, type-design-analyzer, pr-test-analyzer, comment-analyzer, agent-evaluator, code-simplifier, refactor-cleaner, performance-optimizer, commit-reviewer, doc-updater, docs-lookup, e2e-runner, conversation-analyzer (só propõe lições ao `aisef_learn`), harness-optimizer.
  - **Por stack detectada:** revisores Python, Django, FastAPI, TypeScript/JavaScript, Go, Rust, Java, Kotlin, Swift, C#, F#, C++, PHP, Ruby, Flutter e Godot; corretores de build TS/JS, Python, Django, Go, Rust, Java, Kotlin, Swift, Dart/Flutter, C++, PyTorch e HarmonyOS.
  - **Manuais:** RAG, ML, saúde; e os ligados a UI (React, Vue, acessibilidade, build React), que só relatam e não mexem em layout nem em tokens.
  - `security` e `database` ganharam os checklists do ECC. **`frontend`, `implementer` e `validator` não mudaram.**
- **Gateway:** subagente `aisef:<papel>` sem Agent Contract no projeto não edita nem faz operação sensível. Antes ele ficava sem teto.
- **Detecção de stack e arquitetura (E1).** `core/aisef_detect.py` (stdlib, sem modelo) e `aisef_project.py detect`.
  - **Stack:** 35 entradas em `core/detect/stacks.v0.1.json` (linguagens, frameworks, gerenciador de pacotes, comandos por stack). Derivado do ECC.
  - **Estilos com confiança e evidência:** Clean/Onion, hexagonal, DDD tático e estratégico, CQRS, event sourcing, camadas/MVC, fatias verticais, orientado a eventos, monólito modular e microsserviços. Entende nomes .NET/Java com ponto (`Loja.Pedidos.Domain`).
  - **Regra de dependência pelos imports** (Python, TS/JS, Java/Kotlin, C#, Go, PHP, Ruby, Dart, Rust): domínio importando aplicação, infraestrutura ou framework vira violação com `arquivo:linha`. `aisef_detect.py deps` sai 1 se houver.
  - **Recomendações** com motivo, impacto e esforço (corrigir a regra de dependência, definir um estilo, tirar regra de controllers, glossário DDD, avaliar DDD tático, separação CQRS, fronteiras de serviço, testes). Domínios `ml` e `rag` ativam os revisores correspondentes.
  - Grava `.aisef/architecture.json` (schema `architecture.schema.v0.1.json`) e cria os drafts dos agentes da stack. `detect --adopt <estilos> --request REQ-x` registra o estilo adotado, só com `architecture_decision` aprovado.
  - **Novas regras:** `ARCH-SCHEMA`, `ARCH-UNAPPROVED` (erro), `ARCH-PENDING` e `ARCH-DEPENDENCY` (aviso).
  - As skills `aisef-init` e `aisef-discovery` usam a detecção: confirmar o estilo no código, apresentar as recomendações e levar a adoção ao Approval Center.
  - Testes em `core/test_detect.py`, com fixtures de cada estilo.
- **Boas práticas (E2).** 33 arquivos em `core/practices/`:
  - `common/`: estilo de código, testes/TDD, revisão (severidades e veredito), segurança, Git, fluxo (search-first antes de construir), padrões, desempenho, SOLID e Clean Code;
  - `architecture/`: Clean/Onion, hexagonal, DDD tático e estratégico, CQRS/event sourcing, monólito modular, microsserviços, camadas/MVC, fatias verticais, contract-first, orientado a eventos. Cada um diz **quando não usar**;
  - `lang/`: Python, TS/JS, web, Go, Rust, Java, Kotlin, Swift, C#/F#, C++, PHP, Ruby e Dart, com `paths:` para o Claude Code carregar só nos arquivos certos.
  - `aisef_project.py practices [--apply]` (`core/aisef_practices.py`) instala em `.claude/rules/aisef/` só o que a detecção indicar; o estilo adotado prevalece; arquivo mudado no projeto é mantido sem `--force`.
  - O `pack` da tarefa traz o estilo de arquitetura e as práticas que valem para os arquivos dela. O blueprint ganhou `architecture.style` e `architecture.layers` (opcionais). O `AGENTS.aisef.md` cita o estilo adotado e as práticas.
  - Testes em `core/test_practices.py`.
- **Revisores escolhidos em código (E5).** `core/aisef_review.py`:
  - **Quem revisa:** sempre `code-reviewer`; o revisor da linguagem (pelas extensões dos caminhos da tarefa, ou pelas stacks do projeto) e o do framework (Django, FastAPI); `database-reviewer` para `data`/`db_schema`; `security` em risco alto; `architecture-reviewer` com estilo adotado ou `domain`; `pr-test-analyzer` com TDD.
  - O `aisef_new` grava `review.reviewers` em cada tarefa (o brief pode fixar ou desligar). **Risco alto: revisão dupla**, com dois `code-reviewer` independentes em níveis de modelo diferentes (ideia do santa-method do ECC).
  - O `validate-wave` devolve `reviews`, uma chamada por revisor pendente, para disparar em paralelo antes do validador. Só `APPROVE` de todos libera o validador; `WARNING`/`BLOCK` reprova e volta ao executor.
  - Reprovação no precheck ou na revisão indica o `fixer`, o corretor de build ativo da stack.
  - Tarefa antiga, sem o campo `review`, não muda de comportamento.
  - Schemas: `review` no Task Contract e no Execution Report (veredito e contagem de achados). Nova regra `REPORT-REVIEW-ROLE`.
  - A skill `aisef` traz a equipe por tipo e diz quem usar quando.
- **Gates do ECC no gateway e verify-loop (E6).**
  - **Proteção de config de qualidade** (config-protection do ECC): escrever em config de lint, formatação ou tipos (`.eslintrc*`, `eslint.config.*`, `.prettierrc*`, `biome.json`, `tsconfig*.json`, `ruff.toml`, `mypy.ini`, `.rubocop.yml`, `.golangci.yml`, `.pre-commit-config.yaml`, `.husky/` e outros) exige `config_ci_iac`. Os executores não têm esse recurso: consertam o código em vez de afrouxar a regra.
  - **`--no-verify`, `--no-gpg-sign` e `-c commit.gpgsign=false` no Git são sempre negados** (block-no-verify do ECC).
  - **`aisef_project.py verify-loop`** (`core/aisef_verify.py`): build → tipos → lint → testes por stack (de `architecture.json`, sobrescrevíveis em `config.json` → `verify`) → segredos nas linhas adicionadas do diff (o valor nunca é impresso) → resumo do diff. Ferramenta ausente vira SKIP; veredito PASS/FAIL/INCOMPLETE. `--task` grava `.aisef/evidence/VERIFY-<T>.json`. O prompt do executor manda rodar antes de entregar.
  - Testes em `core/test_verify.py` e em `hooks/test_gateway.py`.

## 0.11.0: medir
- **`aisef_project.py metrics`** (`core/aisef_metrics.py`), só leitura e sem modelo. Calcula, a partir do log (inclusive o arquivo), dos contratos e das aprovações:
  - pedidos de aprovação por tarefa e por tipo, e a fatia Git;
  - taxa de aprovação na 1ª validação e reprovações (precheck × validador);
  - despachos por tarefa;
  - lead time e espera pela validação;
  - fração do log que é `tool_used`;
  - negações e perguntas do gateway;
  - erros do check por regra.
  
  Aceita `--feature`, `--since`, `--json` e `--no-check`. Testes em `core/test_metrics.py`.
- **Benchmark de resultado (M-03).** `tools/bench_outcomes.py` com 6 tarefas em `bench/tasks/` (2 features, 2 bugs, 1 refatoração, 1 segurança), cada uma com testes escondidos e uma solução de referência.
  - `--check-fixtures` (no `run_tests.py`) garante que cada tarefa falha no repositório inicial e passa com a referência.
  - `--prepare-only` monta os dois braços sem modelo.
  - `--run` roda `claude -p` nos braços puro e AISEF (`--plugin-dir`), com o harness no papel do usuário (feature gerada e plano aprovado). Grava `docs/benchmarks/outcomes-<data>.md`.
- **Tokens e duração por subagente (M-02).** O hook `SubagentStop` soma o uso do transcript do próprio subagente (`agent_transcript_path`; o hook não traz `usage`, segundo a documentação do Claude Code).
  - Conta cada mensagem uma vez, mesmo com streaming.
  - Grava `.aisef/runtime/usage.jsonl`, um histórico local que não é truncado, com tarefa, modelo e duração.
  - O `metrics` ganha a seção "Custo": tokens faturáveis, leitura de cache à parte, por tarefa concluída e por modelo. Sem dado, mostra "não disponível", nunca zero.
- **Ligação exata subagente → tarefa.** O disparo de um agente `aisef:*` cuja descrição começa com `T-xxx:` (como o `dispatch` escreve) grava a tarefa, e o `SubagentStart` a herda.
  - O painel usa essa ligação antes da heurística por papel.
  - A lógica de "quem disparou quem" saiu do `panel_live.py` para `core/aisef_runtime.py`, compartilhada com o hook.
  - Testes em `hooks/test_agent_events.py`.
- **Graphify padrão (G-01).**
  - Projeto novo nasce com `"graphify": {"enabled": true, "backend": "none", "paths": ["docs", ".aisef"]}`: só o passo estrutural, nada enviado a provedor de modelo.
  - A `aisef-init` oferece o Graphify como primeira opção (recusar grava `enabled: false`). O codebase-memory-mcp continua opcional e em avaliação.
  - **Doctor:** lembra quando o grafo falta e avisa quando ele está velho (uma fonte mais nova que o `graph.json`, dizendo qual).
  - **Nova regra `CONFIG-GRAPHIFY`** (backend `none|ollama|auto`, caminhos relativos sem `..`).
  - Projetos antigos, sem a chave, ficam como antes.
- **O `pack` usa o grafo do Graphify (G-02).**
  - Lê o `graph.json` direto, só com a biblioteca padrão, em `core/aisef_graph.py`. O pacote do Graphify fica no Python do usuário, que o `python -I` não enxerga.
  - O pacote da tarefa ganha, com teto de 15 itens e 2.500 caracteres:
    - decisões e docs que citam os ids ou os arquivos da tarefa;
    - quem de fora depende do código dela;
    - do que ela depende.
  - Grafo velho vira aviso. `pack --no-graph` desliga, e o `dispatch` registra `context_mode` (`graphify`, `mcp` ou `none`) em cada `delegation`, para o `metrics` comparar depois (G-05).
  - Leva 10 ms num grafo de 1.262 nós.
- **Regenerar o grafo nos marcos (G-03).** O `next` traz `guide.graph_refresh` (com o comando `GRAPHIFY_BACKEND=<backend> python -m graphify update .`) quando o grafo falta ou está velho.
  - Só antes de despachar uma onda ou num marco de fase, nunca enquanto apenas espera agentes.
  - Sem hook de git.
- **Com e sem grafo, medido (G-05).** O `metrics` agrupa as tarefas pelo `context_mode` da 1ª delegação e compara, por modo: 1ª validação, despachos, lead time e tokens.
  - Com menos de 20 tarefas, avisa que a amostra é pequena para decidir.
- **Graphify neste repositório (G-04).** `graphify update .` roda sem modelo e cobre código e docs. O comando está no README de desenvolvimento, e `graphify-out/` fica fora do Git.

## 0.10.0 - 2026-11-19
- **Painel v3** (o protótipo aprovado virou o painel real; ADR 0019):
  - **Trilho de ícones com 8 telas:** Agora, Mapa dos agentes, Features e fatias, Rastreabilidade, Governança, Histórico, Engenharia e Equipe de agentes. Os links antigos continuam valendo.
  - **Mapa de execução** como visão principal da tela Agora: orquestrador, uma coluna por onda, cada fatia com estado, tempo e última ação. Os selos de aprovação e de negação do gateway ficam acima do nó, e os subagentes ficam presos a quem os disparou. Arestas: azul animada = dependência ativa; âmbar pontilhada = bloqueada por você.
  - **Estados por forma, ícone e cor** (rodando, validando, esperando outra fatia, esperando você, concluída, reprovada) e uma faixa de estados que filtra o mapa e a tabela.
  - **Raias em paralelo:** uma por fatia e por agente, com o subagente recuado. Reprovações, negações e pedidos de decisão aparecem no momento exato, e há uma linha "agora". Os ícones não cobrem mais o texto das barras, e há legenda.
  - **Gaveta da fatia** (agentes da fatia, subagentes, decisão pendente, negação, últimas ações) e **gaveta do agente** (o que pediram a ele, quem o disparou, modelo, início, tempo, número de ações e as últimas ações). Os textos longos são cortados com "…", e o texto inteiro aparece ao passar o mouse.
  - **Grafo de dependências nativo:** uma faixa por feature, arestas por estado e o caminho crítico destacado. O diagrama do fluxo da feature saiu, porque o stepper já mostra. Arquitetura e ER continuam no Mermaid, agora nas cores do tema.
  - **Busca global** (`Ctrl K` ou `/`), **atalhos** (`g` + letra, `t` para o tema, `Esc`) e filtros que sobrevivem a recarregar a página.
  - **Vidro só no que flutua** (topo, gaveta, busca, barra do celular). Claro e escuro com contraste AA nos tokens novos (3 tokens do tema claro escurecidos para passar).
  - **Correções do uso:** o hover não desloca mais os nós (piscava), os ícones não deformam no celular, nada se sobrepõe nem vaza do painel de 375 a 1440 px, e o cursor de clique aparece em tudo o que abre algo.
- **Quem disparou quem:** novo hook `PreToolUse` com matcher `Agent|Task` (`agent_events.py`, em segundo plano). Ele grava o agente que chamou, o tipo do subagente, o pedido e o modelo. O painel liga o registro ao `SubagentStart` seguinte e marca a ligação como inferida quando não há certeza.
- **Gateway:** grava o `agent_id` de quem teve a ferramenta negada, e o painel prende a negação à fatia exata.
- **Dados do painel:** `live.board` (fatias com estado visual, onda, dependências, aprovação, negação e TDD; agentes com pai, filhos, ações e modelo; raias; frase do topo).
- **Testes:**
  - autoteste da página no Chrome sem interface: nenhuma tela rola na horizontal em 375 px, e filtros, gaveta e rolagem sobrevivem à atualização ao vivo;
  - checagens novas do board e do hook de disparo;
  - contraste dos tokens v3;
  - o `run_tests.py` tolera saída que não é UTF-8.
- **README (EN e PT):** banner novo, GIFs do painel no lugar das capturas, seções "Novidades" e "O painel".

## 0.9.3 - 2026-11-18
- **Ask pesquisa na internet com precisão:**
  - o agente `aisef:ask` ganhou `WebSearch` e `WebFetch` e um método de pesquisa: fonte primária primeiro, leitura da página inteira, data e versão conferidas, duas fontes para o que decide a resposta, divergências mostradas e URLs citadas;
  - ele não se limita ao projeto quando a pergunta pede mais.
- **`/aisef:ask` escolhe o modelo pela pergunta:** Haiku para achar algo no projeto, Sonnet para pesquisa e análise (o padrão na dúvida) e Opus só a pedido.
- **Modo Ask fixo:** o lembrete por mensagem orienta a pesquisar na internet com fontes. O gateway segue liberando a pesquisa e negando URL com token.

## 0.9.2 - 2026-11-18
- **Painel redesenhado** (planejado e implementado pelo agente de frontend; plano em componentes e layouts):
  - **App shell:** barra lateral com 5 grupos e 8 telas (Agora, Features e fatias, Dependências, Rastreabilidade, Governança, Histórico, Engenharia, Equipe de agentes) no lugar das 12 abas, e barra inferior no celular. Os links antigos continuam valendo.
  - **Faixa fixa no topo:** projeto e fase, ao vivo ou estático, "Precisa de você: N", risco crítico e selo de integridade. Com a integridade comprometida, o banner fica impossível de ignorar e o comando de aprovar some.
  - **Agora:** onde estamos e o próximo passo; cartões "o que depende de você" com o comando para copiar; agentes em execução com contador e última ação; stepper de fluxo de cada feature; raia de ondas nativa (Gantt em Mermaid opcional); o que vem depois e os números do projeto.
  - **Rastreabilidade** como cadeia requisito → fatia → critério → evidência, com filtros. **Histórico** com os blocos da cadeia de hash.
  - Claro e escuro com contraste AA verificado (novo `test_panel_contrast.py`), Mermaid nas cores do tema, teclado e `prefers-reduced-motion`, de 375 a 1920 px.
  - **Atualização ao vivo por seção:** não perde rolagem, filtros, `<details>` abertos nem seleção, e os diagramas não piscam.
- **Dados:** `live.timeline[]` e `hash`/`prev_hash`/`signed` na linha do tempo (opcionais, retrocompatíveis).

## 0.9.1 - 2026-11-18
- **Modo Ask mais perto do Cursor** (explicação e comparação em `docs/guide/ask-mode.md`):
  - **`/aisef:ask`** deixou de usar `context: fork`, que entregava a pergunta a um subagente sem nenhum contexto. Agora a sessão escreve até 6 linhas do assunto em discussão e delega ao subagente `aisef:ask` (Haiku, só leitura) pela ferramenta Agent, o que é garantido para agentes de plugin. Durante essa resposta, a sessão fica sem escrita e sem shell (`disallowed-tools`).
  - **Entrar no `/aisef:modo ask` é imediato,** porque só restringe. Sair (`exec`) continua abrindo o prompt nativo.
- **README (EN e PT) reescrito** com o conteúdo da análise:
  - a mesma feature com prompt solto e com o AISEF;
  - os diagramas do gateway e do fluxo SDD + TDD;
  - a comparação com nove alternativas;
  - as sete lacunas que o AISEF cobre e os limites de cada uma;
  - onde o AISEF perde e quando não usar.

## 0.9.0 - 2026-11-18
- **Modo Ask (ADR 0018):**
  - `/aisef:ask <pergunta>` responde num subagente `aisef:ask` (Haiku, effort baixo, só `Read`/`Grep`/`Glob`): barato e sem como editar;
  - `/aisef:modo ask|exec` (só o usuário digita) troca o modo da sessão; trocar abre o prompt nativo.
  - No modo Ask, o gateway nega Edit/Write, comandos que não sejam de leitura (com uma lista de leitura para Bash e PowerShell e redirecionamento negado) e MCP fora do `mcp_allow`. O hook `UserPromptSubmit` (`prompt_mode.py`) lembra o modelo a cada pergunta; no modo normal, fica em silêncio.
  - Novo guia `docs/guide/ask-mode.md`.

## 0.8.2 - 2026-11-18
- **`aisef-tooling`:**
  - **gatilhos explícitos de busca** (fim da discovery, feature com tecnologia nova, fatia travada por tecnologia desconhecida, pedido do usuário);
  - **revisão periódica** (seção 8): o `/skill-doctor` rodado pelo usuário, `claude plugin details`, `claude plugin eval --ablation with-without` com teto de custo e uma tabela manter/remover/trocar. Nada sai sem a escolha do usuário.
- **`next`:** `guide.tooling_review_due` avisa quando a revisão está vencida (padrão: a cada feature aceita; `"tooling": {"review_every": N}`, 0 desliga).
- **Gateway:** desinstalar ou desativar plugin, remover skill, remover marketplace e remover servidor MCP passam a pedir aprovação, como a instalação.

## 0.8.1 - 2026-11-18
- **Aprendizado contínuo revisado (`core/aisef_learn.py`, ADR 0017):**
  - lições a partir de **erros rotulados** (reprovações, `precheck`, bloqueios do gateway, `scope_discovery`, correções, problemas de relatórios), agrupados sem modelo (`propose`);
  - só viram lição com a **aprovação do usuário** (`accept`; o gateway abre o prompt nativo, e um subagente não aprova);
  - a **confiança é calculada em código** (`update`: sobe com sucesso, cai com reprovação, decai sem uso, aposenta abaixo de 0,2);
  - entra só no pacote da tarefa relevante, com confiança ≥ 0,5, como referência;
  - fica em `.aisef/knowledge/`, versionada (o time herda);
  - schema da memória com `lesson` e `status: retired`; nova regra `KNW-LESSON-EVIDENCE`.
- **Estado depois de `/compact` e `/resume`:** o doctor (`SessionStart` agora com `compact`) reinjeta fase, tarefas em andamento e decisões pendentes. O `next` traz `guide.compact_hint` nos marcos de fase sem agente em voo.
- **Painel:** a aba Agora mostra as lições (confiança, uso, aposentadas) e os agentes despachados por modelo.
- **Perfis de hook do ECC: descartados**, porque o gateway precisa rodar sempre (ADR 0017).

## 0.8.0 - 2026-11-18
- **Painel ao vivo (`build_panel.py --serve`):** servidor da stdlib em `127.0.0.1` que regenera os dados quando `.aisef/` muda. A página se atualiza sozinha a cada 3 s. No Windows o navegador não lê arquivo local por `file://`, daí o servidor. O modo estático continua.
- **Aba "Agora" (nova, a primeira):**
  - onde o projeto está e o próximo passo (do `next`), com as ações do orquestrador e o critério de parada;
  - **subagentes em execução**, com a fatia que receberam, há quanto tempo e a última ação;
  - **fluxo de cada feature** (Spec → Plano → Execução → Validação → Revisão e aceite → Encerrada) com a etapa atual destacada;
  - **ondas no tempo real** em Gantt, que mostram o que rodou em paralelo.
- **Hooks `SubagentStart`/`SubagentStop`** (`agent_events.py`, em segundo plano): gravam início e fim de cada subagente em `.aisef/runtime/agents.jsonl`, efêmero e fora do Git. A auditoria grava ali também a última ação de cada subagente. A trilha assinada continua no log de auditoria.
- **Estado efetivo no painel:** as tarefas aparecem com o estado real (contrato + último evento do log, a mesma regra do `next` e do check), não com o que o contrato ainda não registrou.
- **Aprovações:** o "Approval Center visual" do antigo `pending.md` fica coberto pelas abas Agora e Aprovações (só leitura); a decisão continua no prompt nativo.

## 0.7.0 - 2026-11-18
- **Despacho em uma chamada (`aisef_project.py dispatch`):** calcula a onda (mesma regra do `next`), monta pacote de contexto, modelo/effort e o prompt de cada agente, e registra os `delegation`. O orquestrador dispara todos na mesma mensagem. Antes eram 3 chamadas por tarefa (`pack`, `route`, `append`), cada uma pagando os hooks.
- **`precheck` determinístico:** relatório do executor, critérios obrigatórios `met` com evidência, TDD coerente, arquivos no escopo e, em UI, nada fora dos tokens. Sem modelo e sem executar comandos do projeto.
- **`validate-wave`:** quem falha no `precheck` volta ao executor (tentativa + 1, sem gastar validador). O resto da onda vai para **um** validador, com veredito por tarefa (ADR 0016).
- **Auditoria assíncrona** de Edit/Write/MCP (`async` no `hooks.json`). Bash e PowerShell continuam síncronos, por causa da aprovação reforçada de uso único.
- A skill `aisef` passa a usar `dispatch` e `validate-wave` no modo contínuo.
- **Worktrees por fatia ficaram para depois:** exigem antes uma mudança de política (merges locais por escopo) que é decisão do usuário (roadmap).

## 0.6.1 - 2026-11-18
- **Autoridade de design por projeto (nova skill `aisef-design`, ADR 0015):**
  - `.aisef/design/tokens.json` (novo schema `design-tokens`) e `DESIGN.md` definem tipografia, paleta, espaçamento, movimento, componentes e regras, aprovados como decisão arquitetural.
  - UI/UX Pro Max, Taste e Impeccable entram como fontes, cada uma no seu papel, sempre dentro dos tokens.
- **`core/design_check.py`:**
  - `validate`;
  - `scan`: cores e fontes do código de UI fora dos tokens, com arquivo e linha, sem modelo;
  - `shots`: capturas em 375, 768 e 1440 px em Chrome/Edge headless.
- **Integração:**
  - o pacote de contexto das fatias de UI traz os tokens e o comando de conferência;
  - o `aisef_new.py feature` acrescenta a cada fatia de UI o critério "nada fora dos tokens";
  - regras novas no check: `DESIGN-SCHEMA`, `DESIGN-UNAPPROVED` e `DESIGN-MISSING` (aviso).
- **Agente `frontend`:** implementa e revisa dentro dos tokens, com a ferramenta `Skill` para usar as skills de design. A evidência visual passa a ser obrigatória. O padrão do papel sobe para L3 (sonnet/medium).
- **Gateway:** nega abrir o `claude` com `--dangerously-skip-permissions` ou `--permission-mode bypassPermissions`. O `impeccable live` pede aprovação.
- **`aisef-tooling`:** recomenda as três skills de design, com instalação e riscos. A `aisef-discovery` encaminha para a `aisef-design` em projetos com UI.

## 0.6.0 - 2026-11-18
- **SDD + TDD como padrão, com o método do Matt Pocock:**
  - **Fases da `aisef-feature`:** Grill (perguntas uma de cada vez até fechar cada ramo), Spec (solução, histórias, decisões e **seams de teste** confirmados com o usuário) e **Fatias verticais** (tracer bullets com blocking edges), depois a aprovação do plano e o Blueprint.
  - **Brief:** ganha `spec` e fatias (`kind: "slice"`, `touches`, `seams`). Uma fatia sai com `tests.tdd_required`. O `example feature` passa a mostrar fatias verticais. Brief sem `spec` continua válido (compatível com 0.5).
- **Novo agente `implementer`:** faz a fatia inteira com TDD. Tem a ferramenta `Skill` e pré-carrega `mattpocock-skills:tdd` quando o plugin existe. Os especialistas passam a revisar as fatias que tocam a área deles. O validador confere a evidência de TDD.
- **Evidência de TDD checada:**
  - o Execution Report ganha `tdd_evidence.cycles`, com as execuções vermelha e verde (comando, exit code, horário);
  - regras novas: `TDD-RED-NOT-FAILING`, `TDD-GREEN-FAILING`, `TDD-RED-BEFORE-GREEN`, `TDD-EVIDENCE-MISSING`, `SPEC-REQUIRED`, `SPEC-SEAM-UNKNOWN` e `SLICE-NO-AUTOMATED-TEST` (144 regras ao todo).
- **Guia de fases:**
  - o `next` devolve `guide`: a fase do projeto (discovery, specify, approve_plan, execute, review, decide, done), o próximo passo com a skill certa e o mapa dos comandos do Matt (`/to-spec` → fase Spec etc.);
  - a skill `aisef` passa a dizer "Estamos em X. Próximo: Y" antes de começar a codar.
- **Code review antes do aceite:** com todas as fatias concluídas, a feature passa pela skill `code-review` (padrões + aderência à spec) antes do pedido `feature_acceptance`.
- **Plugin do Matt:** o `aisef-init` oferece instalar `mattpocock-skills` no escopo do projeto. Não é uma dependência declarada (ADR 0014).
- **Atualização de projetos existentes:** o doctor avisa quando falta o `implementer`. `aisef_project.py agents` cria o draft, e `agents --activate --roles implementer` ativa o agente e faz o validador passar a validá-lo (nova versão do contrato, registrada no log).
- **Evals:** `feature-choice` exige fatias verticais com teste primeiro; nova `spec-guidance` (pedir uma spec depois de uma conversa leva às fases certas).

## 0.5.3 - 2026-11-18
- **Documentação reorganizada** ([docs/README.md](docs/README.md)):
  - `guide/`: conceitos, fluxo de trabalho e passo a passo;
  - `reference/`: política, comandos, hooks e as regras do check;
  - `adr/`: 13 decisões de arquitetura;
  - `roadmap.md`;
  - `history/vision.md`: a visão original, convertida para markdown e sem as marcas da conversa em que foi escrita.
- **README** (EN e PT) reescrito: o que é, por quê, fluxo em diagrama, instalação, início em 5 minutos e limites honestos. A política detalhada foi para `docs/reference/policy.md`.
- **`decisions.md` virou ADRs** e **`pending.md` virou `roadmap.md`**. Dos 5 itens pendentes, 3 já estavam feitos, a âncora externa foi descartada (ADR 0005) e o Approval Center visual vira a aba "Decisões" do painel vivo.
- **`tools/gen_docs.py`** gera `docs/reference/check-rules.md` a partir do código (137 regras; a documentação dizia "mais de 60"). O `run_tests.py` acusa quando a referência fica desatualizada.

## 0.5.2 - 2026-11-18
- **Correção crítica: o gateway e a auditoria agora cobrem a ferramenta PowerShell.** No Windows, o Claude Code também executa comandos pela ferramenta `PowerShell`, que não estava nos matchers do `hooks.json`. Por ela, `git push`, `Remove-Item -Recurse` ou `Get-Content .env` passavam sem política e sem registro. Agora o PowerShell segue a mesma política do Bash: Git por operação, arquivos sensíveis, banco, deploy, T1 e o teto do Agent Contract nos subagentes. Os comandos também vão para o log.
- **Padrões do shell ampliados:**
  - remoção recursiva com os aliases do PowerShell (`rm -r`, `ri -Rec`, `del /s`, `rd /s`);
  - despejo de ambiente por `[Environment]::GetEnvironmentVariables()`;
  - **escrita por shell em arquivos de decisão do AISEF** (`> .aisef/config.json`, `Set-Content .aisef/approvals/...`, `cp`/`sed -i` em autorizações e Agent Contracts) passa a pedir aprovação, e subagentes têm essa escrita negada. Antes, só a escrita pelas ferramentas Edit e Write era protegida.
- **Um processo a menos por Grep e Glob:** o lembrete do grafo (`graph_nudge`) roda dentro do processo do gateway, em vez de abrir um segundo Python a cada busca.
- **`tools/bench_hooks.py`:** mede a latência dos hooks como o Claude Code os chama. No Windows deste desenvolvimento, a mediana fica entre ~170 e ~270 ms por hook, quase toda gasta abrindo o processo.
- **CI em Linux e Windows**, com a checagem de que `plugin.json` e `marketplace.json` estão com a mesma versão e a latência dos hooks (informativa).

## 0.5.1 - 2026-11-06
- **`check_project` aceita a raiz do repositório:** `--project .` (como os demais comandos) passa a checar `.aisef/` quando existe `.aisef/config.json`. Antes, a raiz não tinha documento nenhum e o validador respondia "0 erro(s)" sem checar nada; no uso real isso escondeu 22 erros.
- **Nova regra `PROJECT-EMPTY`:** pasta sem documento AISEF e sem log de auditoria é erro, e não passa mais como projeto limpo.
- **`check_project` usa o estado efetivo da tarefa** (contrato + último evento do log, a mesma regra do `next`). Contrato que ficou em `ready` depois do `task_completed` não é mais checado como tarefa aberta, e as regras de estado passam a valer para o que de fato aconteceu.
- **Caminho rápido no `check_project`:** tarefa da `FEAT-MAINT` sem validador independente conclui direto, sem `task_started`, `task_executed` nem Execution Report (como a skill manda); o `task_completed` continua obrigatório.
- **`PERM-SCOPE-REQUIRED` em tarefa concluída vira aviso** (histórico), como já era o `AGENT-PATH-CEILING`.
- **Intervenção resolvida fora do executor:** se a tarefa foi validada pelo validador independente depois, relatório sem status `executed` (`STATE-REPORT-STATUS`) e ausência de `task_executed` (`STATE-NO-EXEC-EVENT`) viram aviso; sem a validação continuam erro.
- **Execution Report aceita `sha256_before`** em `files` (hash do arquivo antes da alteração), que os agentes já gravavam.
- **Aprovação reforçada consumida:** o hook de auditoria (PostToolUse) marca a reforçada como `used`, com `consumed.operation_event_ref` apontando o `tool_used` da operação exata. Antes nada a consumia, ela vencia como `approved` e o `aisef-check` acusava `AUTH-REINFORCED-EXPIRED`.
- **`next` tolera relatório fora do schema:** `risks` com texto em vez de objeto, ou `intervention` que não é objeto, não derrubam mais o comando (antes: `AttributeError`). O resultado ganha `warnings` com o relatório a corrigir e manda rodar o `aisef-check`.

## 0.5.0 - 2026-11-06
- **Modo contínuo (`aisef_project.py next`, `core/aisef_next.py`):**
  - Calcula as próximas ações a partir dos contratos, aprovações, relatórios e do log: `dispatch` (onda atual, com os comandos de rota e de pack), `validate`, `complete`, `wait`, `await_decision`, `feature_acceptance`, `create_branch`, `delete_merged_branch` e `idle`. Não executa nada.
  - O estado efetivo vem do contrato combinado com o último evento do log (`delegation`/`task_started` → em andamento, `task_rejected` → retrabalho com `--attempt` + 1).
  - Tarefas bloqueadas por pedido pendente, por `scope_discovery` sem pedido ou por intervenção pedida no relatório ficam fora da onda; o resto continua. Tarefas que conflitam com outra em andamento também esperam.
  - `stop_reason`: `critical_risk` (para na hora), `attempts_exhausted` e `user_decision_pending` (só quando não resta trabalho automatizável), `nothing_ready`.
  - A skill `aisef` e o `lifecycle.md` ganham a seção "Modo contínuo", com o ciclo, os critérios de parada e o uso com o `/loop` autoritmado. As aprovações continuam do usuário.
- **Branch por feature (opcional):** `config.json` → `git` (`branch_per_feature`, `delete_branch_after_merge`, `branch_prefix`, `remote`, `base_branch`). O `next` sugere criar a branch ao iniciar a feature e, com a feature aceita e o merge do PR confirmado, apagar a remota e a local, cada uma com pedido e aprovação reforçada próprios. O `aisef-check` valida a opção (`CONFIG-GIT`) e a `aisef-init` pergunta se o usuário quer usá-la.
- **Correções vindas do uso real:**
  - **Pull request é operação Git:** `pull_request` entra no schema do Approval Center, no teto do Agent Contract (orquestrador) e na política (aprovação por operação). O gateway passa a pedir aprovação para `gh pr create` (antes passava livre) e há regra nativa de segunda camada. O `check_policy_consistency` agora acusa operação Git da política sem tipo correspondente no Approval Center, e vice-versa.
  - **`decide` não aprova reforçada sem autorização reforçada:** aprovar `reinforced_approval` ou `git_operation` de `force_push`, `history_rewrite` ou `branch_delete` exige `--authorization` com `kind: "reinforced"` e a mesma `operation` exata (e mesma feature e tarefa). Antes, gerava um pedido aprovado que o gateway continuava negando.
  - **Prefixo `cd` no gateway:** `cd <raiz do projeto> &&` ou `cd <raiz do projeto>;` (inclusive `/c/...` do Git Bash e `cd .`) é ignorado ao comparar com a operação exata aprovada. `cd` para outro diretório ou comando extra continua negado.
  - **Teto do agente x escopo da tarefa:** nova regra `AGENT-PATH-CEILING` no `check_project`. Cada path de `paths_allowed`/`exclusive_files` é classificado com a mesma função do gateway (`write_resource`) e comparado com `permission_ceiling.resources`; erro para tarefa aberta, aviso para concluída.
  - **`aisef_project.py request`:** valida o rascunho, anexa `approval_requested` e grava o pedido já com `audit.requested_event_ref`. Recusa pedido decidido, de outro projeto ou com id existente, sem gravar nada.
- **Demo com relógio fixo:** o escopo e o pedido pendente do demo vencem em 2026-11-06 14:00 (-03:00); o `run_tests.py` e o passo a passo passam `--now` ao `check_project` do demo.

## 0.4.0 - 2026-11-06
- **Modelo e effort por tarefa (`aisef_route.py`, `core/model-policy.v0.1.json`):**
  - Seleção híbrida, com custo primeiro. Cada papel tem um padrão, e os agentes ganham `model` e `effort` no frontmatter.
  - Sinais do Task Contract sobem um nível na escada L0 (haiku/low) a L6 (opus/high): risco alto, recursos sensíveis (segurança, schema, CI/CD, deploy), `complexity: complex` e mais de 10 paths. `complexity: trivial` desce um nível.
  - Cada tentativa que falha sobe um nível. Fable só com `--allow-fable`.
  - O validador roda no menor nível que seja pelo menos o do executor e use outro modelo.
  - O roteador avisa quando variáveis de ambiente anulam a escolha.
  - O Task Contract ganha `complexity`, e o Execution Report ganha `execution_profile`.
  - O `aisef-check` acusa `ROUTE-VALIDATOR-WEAKER`.
- **Ondas automáticas (`aisef_project.py waves`):**
  - Calcula ondas de tarefas prontas a partir de dependências, `parallelizable`, paths sem conflito e recursos compartilhados. Na dúvida, trata como conflito.
  - O painel mostra as ondas na aba de dependências.
- **Context engineering (`aisef_context.py`):**
  - `pack` monta o pacote da tarefa em três camadas: obrigatório, referenciado e sob demanda.
  - `remember` grava a memória de projeto em `.aisef/knowledge/`, com fonte e recusando segredos. O `aisef-check` valida as entradas.
  - O hook consultivo `graph_nudge` lembra de consultar o grafo antes de Grep/Glob. Ele nunca bloqueia e falha aberto.
- **Grafo de código:**
  - A `aisef-tooling` e a `aisef-init` recomendam o codebase-memory-mcp (código) e o Graphify (docs e decisões), com instalação no escopo do projeto e só as ferramentas de leitura em `mcp_allow`.
  - Riscos verificados: o README e o SECURITY.md do codebase-memory divergem sobre a checagem de versão.
- **Log: correções e ator certo:**
  - `append` recusa, antes de gravar, `task_started`/`task_executed` que não sejam do agente da tarefa e ator `agent`/`validator` sem `--actor-id`.
  - Novo `--corrects` para eventos `correction`.
  - O `aisef-check` rebaixa a aviso o erro de ator de um evento corrigido. A autovalidação nunca é perdoada.
  - O exemplo da skill `aisef` induzia o erro e foi corrigido.

## 0.3.0 - 2026-11-06
- **Sugestão de ferramentas (`aisef-tooling`):** no fim da discovery ou quando você pedir, sugere skills (via `find-skills`/skills.sh), servidores MCP (MCP Registry oficial, API v0.1) e plugins (`claude plugin list --available`). Cada sugestão é ligada a um item do discovery, verificada (fonte, sinais, risco) e gravada em `.aisef/tooling.md`. Só instala o que você escolher, no escopo do projeto.
- **`aisef-init`** oferece instalar a skill `find-skills`.
- **Gateway:** instalar skill, plugin, marketplace ou servidor MCP (`npx skills add`, `claude plugin install`, `claude plugin marketplace add`, `claude mcp add`) pede aprovação; escrever em `.mcp.json` ou `.claude/{skills,agents,commands}/` também. Buscar segue livre.
- **Regras nativas** (`settings --apply`): as mesmas instalações pedem aprovação na segunda camada, e `env.DO_NOT_TRACK=1` desliga a telemetria das CLIs de busca, sem sobrescrever um valor que você já tenha definido.
- **Avaliações:** `tooling-choice` (trigger) e `tooling-suggest` (shell).
- **Bibliotecas na pasta de usuário do pip:** sem permissão de escrita no Python do sistema (comum no Windows), o `pip install` grava em `%APPDATA%\Python`, que o `python -I` dos hooks ignorava; o doctor seguia dizendo que faltavam `jsonschema` e `cryptography`. O novo `core/userlibs.py` acrescenta essa pasta ao fim do `sys.path`, sem precedência sobre a biblioteca padrão nem sobre o plugin.

## 0.2.0 - 2026-11-06
- **Ferramentas MCP e WebFetch no gateway:** ferramentas MCP fora de `mcp_allow` pedem aprovação (e são negadas a subagentes fora do teto); uma URL do WebFetch que carrega token é negada; a auditoria registra chamadas MCP só com os nomes dos campos.
- **Modo bypass:** com `bypassPermissions`, o que pediria aprovação é negado. As regras nativas geradas incluem `disableBypassPermissionsMode`.
- **Agentes de fonte única:** `tools/gen_agents.py` gera `agents/*.md` a partir de um bloco comum de regras e das ferramentas de `AGENT_PROFILES`, as mesmas dos Agent Contracts. A checagem de sincronia roda no `run_tests.py`.
- **Mermaid fora do repositório:** o arquivo de 2,5 MB saiu do Git. Agora ele é baixado uma vez, com versão fixa e conferência por SHA-256, para `~/.aisef/vendor/`. Um download adulterado é recusado.
- **Geradores por brief e caminho rápido:** `aisef_new.py feature`, `blueprint` e `quick`. Quando você aprova o plano, isso passa para o Feature Contract.
- **Gateway:**
  - pede aprovação para código ofuscado ou baixado;
  - registra no log as tentativas que nega ou leva à aprovação;
  - instala regras nativas `ask`/`deny` (`settings --apply`).
- **Hooks:**
  - de ~540 para ~250 ms por chamada no Windows;
  - novo doctor no SessionStart;
  - o log não grava mais eventos sem assinatura quando falta a chave privada.
- **Log:** checkpoints, segmentos arquivados, `rotate-key` e `anchor`.
- **Avaliações:** casos de `claude plugin eval` em `plugins/aisef/evals/`.
- **Documentação:** ícone, README em inglês e em português, passo a passo com capturas e template de `AGENTS.md`.
- **Decisões aplicadas:**
  - lista T1 ampliada;
  - autorização de escopo com validade máxima de 7 dias (política, gateway, `decide` e regra `AUTH-SCOPE-TOO-LONG`).
- **Agentes:**
  - o `aisef-init` gera os Agent Contracts dos 8 agentes como `draft`;
  - ativá-los é decisão do usuário (`aisef_project.py agents --activate`);
  - o gateway aplica o teto de cada subagente (o validador só usa Git de leitura).
- **Painel:**
  - aba Engenharia, que lê o blueprint (arquitetura, backend, frontend, banco com ER, segurança, DevOps e testes);
  - Mermaid em cópia local, para funcionar offline.
- **Novos testes no `check_project`:** `PAR-FILE-CONFLICT`, `PAR-PATH-OVERLAP` e `REPORT-CONSULTATIONS`.
- **Padrões do gateway:** os de banco e segredos foram reescritos do zero em `hooks/sensitive_patterns.json`, e o `db_patterns.json` foi removido. O AISEF não depende da `new-project-setup`.

## 0.1.0 - 2026-11-05
- Primeira versão como plugin do Claude Code, distribuída por marketplace.
- **Artefatos da especificação original**, com os testes passando:
  - política de permissões e padrões de orquestração;
  - 9 JSON Schemas;
  - `check_project` (mais de 60 regras) e `check_policy_consistency`;
  - cadeia de auditoria com hash e assinatura Ed25519;
  - painel HTML.
- **Novo:**
  - Execution Gateway (hook PreToolUse), que traduz a política em allow/ask/deny;
  - hook de auditoria (PostToolUse);
  - `aisef_project.py` com os comandos init, append, decide e verify;
  - 7 skills e 8 agentes especialistas;
  - `run_tests.py` e CI.
- **Correções nos testes do painel:**
  - a linha do tempo tem 11 eventos, porque o demo ganhou uma autorização de escopo;
  - detecção do Chrome no Windows;
  - leitura da saída do Chrome em UTF-8.
