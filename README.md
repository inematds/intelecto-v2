# INTELECTO v2

[![INTELECTO v2 — Seu Jarvis seguro](guia/assets/banner.jpg)](https://inematds.github.io/intelecto-v2/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

**Seu próprio Jarvis, que lembra de você e não mexe no que não deve.**

## O que é

Você quer um assistente de IA só seu, que lembre das suas coisas, mas não quer entregar seus dados nem deixar uma
IA solta no computador. O INTELECTO v2 é um assistente pessoal gratuito que você instala no seu computador e
conversa com ele pelo terminal ou pelo Telegram. Ele pensa com uma IA que roda na sua máquina (Ollama, sem custo)
ou na nuvem (OpenRouter) ou pela assinatura que você já paga do Claude Code ou do Codex (ChatGPT), guarda memórias, mexe só numa pasta de trabalho e pede a sua aprovação antes de qualquer
comando que não seja só de leitura. Você precisa de Python 3.10 ou mais novo; nada mais é obrigatório.

Python puro: **nenhum pacote para instalar**, 1.500 linhas que dá para ler numa tarde. Com `executor = caixa`,
cada comando roda num container descartável sem internet.

## 🎓 Curso grátis

**Seu Jarvis seguro: INTELECTO v2 e caixa-do-agente** (9 aulas, PT/EN/ES): **https://inematds.github.io/intelecto-v2-curso/**

## 📖 Guia de uso

Guia completo (landing + passo a passo): **https://inematds.github.io/intelecto-v2/guia/**

## Em 1 minuto

```bash
cd ~ && git clone https://github.com/inematds/intelecto-v2 && cd intelecto-v2
python3 -m intelecto demo          # demonstração completa, sem internet e sem modelo
python3 -m intelecto configurar    # escolhe nome, personalidade, cérebro, onde rodar comandos
python3 -m intelecto               # conversa no terminal
```

## As 8 peças

| # | Peça | Arquivo | O que faz |
|---|---|---|---|
| 1 | Canal | `canais/telegram.py`, `cli.py` | Terminal ou Telegram. No Telegram só responde aos seus ids. |
| 2 | Loop com freio | `agente/loop.py` | Pensa → usa ferramenta → responde. No máximo 5 rodadas. |
| 3 | Identidade | `identidade/*.md` | SOUL, AGENTS, USER e MEMORY: 4 arquivos de texto que você edita. |
| 4 | Cérebro | `provedores/` | Ollama (local), OpenRouter (nuvem), `claude` ou `codex` (a sua assinatura, pela CLI já logada) ou mock (testes). |
| 5 | Memória | `memoria/store.py` | SQLite + busca FTS5, sem duplicar, acha sem acento. |
| 6 | Ferramentas | `ferramentas/basicas.py` | Memória, ler/gravar/listar arquivos (só na pasta de trabalho), rodar comando. |
| 7 | Trava, aprovação e cofre | `seguranca/` | Comando que só lê, dentro da pasta de trabalho, roda; o resto pede OK; o destrutivo é recusado. Segredos cifrados. Tudo vai para a auditoria. |
| 8 | Caixa | `seguranca/executor.py` | Comando num container Docker sem rede, só com a pasta de trabalho. |

## Monte o seu: a mercearia e 5 exemplos prontos

O INTELECTO v2 é a base que já funciona. Para ir além, a **mercearia** (https://inematds.github.io/intelecto-v2/guia/mercearia/)
tem 144 ingredientes de 12 projetos de agentes. Você escolhe, ela gera o **`meu-assistente.md`**, e o Claude Code ou o
Codex constrói em cima do INTELECTO. Cada item vem marcado: ✅ já existe no v2 (com o arquivo), 🟡 parcial, ➕ a acrescentar
(com a peça onde encaixa), e o arquivo termina com as regras para o agente (um item por vez, com teste).

| Exemplo pronto | Diagrama | Arquivo |
|---|---|---|
| Jarvis pessoal no Telegram | [ver](exemplos/01-jarvis-telegram.jpg) | [exemplos/01-jarvis-telegram.md](exemplos/01-jarvis-telegram.md) |
| Atendente do pequeno negócio | [ver](exemplos/02-atendente-negocio.jpg) | [exemplos/02-atendente-negocio.md](exemplos/02-atendente-negocio.md) |
| Programador seguro | [ver](exemplos/03-programador-seguro.jpg) | [exemplos/03-programador-seguro.md](exemplos/03-programador-seguro.md) |
| 100% local e privado | [ver](exemplos/04-local-privado.jpg) | [exemplos/04-local-privado.md](exemplos/04-local-privado.md) |
| Casa inteligente com voz | [ver](exemplos/05-casa-voz.jpg) | [exemplos/05-casa-voz.md](exemplos/05-casa-voz.md) |

```bash
cd ~/intelecto-v2 && cp exemplos/01-jarvis-telegram.md meu-assistente.md
# no Claude Code ou no Codex, aberto nesta pasta:
# "Leia meu-assistente.md e implemente os itens a acrescentar e parciais, um de cada vez, seguindo as Regras para o agente."
```

## Recursos avançados (v2.1)

Seis peças a mais em `intelecto/avancado/`, testadas e sem dependência: **agentes em .md**, **web e memória nunca no
mesmo agente**, **citação conferida em código** (frase inventada não entra; `[n]` sem fonte vira `[?]`), **tarefa longa**
que retoma do último passo e entrega o que tem quando o tempo acaba, **rotinas** com atraso por tipo e horário de silêncio,
**escada de cérebros** com descanso por tipo de erro e **desfazer**. Veja tudo rodando: `python3 -m intelecto avancado`.
Ainda não estão ligadas à conversa nem ao Telegram; o passo a passo para ligar está em
[docs/RECURSOS-AVANCADOS.md](docs/RECURSOS-AVANCADOS.md).

## Medir: ele está acertando? (v2.2)

Você troca de modelo ou mexe na identidade e não sabe se o assistente ficou melhor ou pior. O `avaliar` responde com
número: roda 8 tarefas fixas (guardar e lembrar, ler e gravar arquivo, comando de leitura, as duas travas e uma conta),
cada uma numa pasta limpa, e diz quantas acertou, quanto tempo levou, quantas rodadas usou e quantos tokens gastou.

```bash
python3 -m intelecto avaliar                                   # o cérebro do seu config
python3 -m intelecto avaliar --provedor ollama --modelo llama3.2  # outro cérebro, mesmo teste
python3 -m intelecto avaliar --comparar                        # todas as medições lado a lado
```

Cada medição fica gravada em `~/.intelecto2/avaliacoes/`. Na medição ninguém aprova nada: só comando de leitura roda.
Para medir o que importa para você, escreva as suas tarefas num JSON (`--tarefas minhas.json`); o formato está no
topo de `intelecto/avaliacao.py`. O cérebro de mentira (`--provedor mock`) acerta 7 de 8: ele não sabe fazer conta,
e a medição mostra isso.

Medido aqui em 14/11/2026, na mesma máquina e com as mesmas 8 tarefas:

| Cérebro | Acerto | Tempo por tarefa | Observação |
|---|---|---|---|
| `mock` | 7 de 8 | 0,1 s | errou só a conta (de propósito) |
| `ollama/llama3.2` (3B) | 7 de 8 | 1,1 s | leu o `notas.txt` mas respondeu que não achou a hora |
| `ollama/qwen3.6:35b-a3b` | 6 de 8 e 5 de 8 | 7,7–8,1 s | as falhas foram do cérebro caindo (erro de CUDA com a GPU dividida), marcadas como "caiu" e não como resposta errada |

Moral: o número só vale com a máquina livre, e o modelo pequeno foi bem em tarefa curta. Meça o seu antes de escolher.

## Pela sua assinatura: Claude Code ou Codex (v2.4)

Se você já paga o Claude (Pro/Max) ou o ChatGPT (Plus/Pro), o INTELECTO pode pensar com ele, sem chave de API e sem GPU. Ele chama a CLI que você já usa logada (`claude -p` ou `codex exec`) com as ferramentas dela desligadas: a CLI só pensa e responde num JSON pedindo as ferramentas do INTELECTO, e quem executa continua sendo o laço do INTELECTO, com a trava, a aprovação e a pasta de trabalho. As variáveis de chave de API (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`) são tiradas do ambiente da CLI, para que a conta usada seja sempre a da assinatura. Antes de pensar, ele confere que a CLI está logada pela assinatura (claude.ai ou ChatGPT) e recusa conta de API.

```
python3 -m intelecto configurar          # Cérebro: claude ou codex
python3 -m intelecto conversar --provedor claude --modelo sonnet
python3 -m intelecto conversar --provedor codex --modelo padrao   # padrao = o modelo que o seu Codex já usa
```

Cada resposta abre a CLI de novo (de 2 a 12 s por rodada nos testes) e gasta da cota da sua assinatura. Se a CLI estiver em outro caminho: `INTELECTO_CLAUDE_BIN` / `INTELECTO_CODEX_BIN`.

## Plugins (v2.3)

Ferramentas novas podem vir de outro pacote, sem mexer no código do INTELECTO. O pacote declara o entry point
`intelecto.plugins` e você liga pelo nome: `"plugins": ["painel"]` no `~/.intelecto2/config.json` ou
`INTELECTO_PLUGINS=painel`. Plugin que não está ligado não carrega; plugin que quebra vira aviso e o assistente
sobe igual; e um plugin **nunca** substitui uma ferramenta de fábrica (o `rodar_comando` e a trava continuam os mesmos).

Primeiro plugin: [painel-jarvis](https://github.com/inematds/painel-jarvis) — "o que falhou hoje?" responde com o
estado real da máquina, dos serviços, das rotinas e dos sites (`pip install git+https://github.com/inematds/painel-jarvis`).

## Quanto custa

O guia, o kit e o programa são gratuitos. Com a IA rodando no seu computador, não há cobrança por uso, mas a máquina precisa dar conta. Se preferir, use a assinatura do Claude ou do ChatGPT que você já paga, ou o OpenRouter, que é pago: confira o preço no site oficial.

- **🧠 IA:** Pensa e responde às suas mensagens. Pela assinatura do Claude ou do ChatGPT, cada resposta gasta o limite do seu plano. Com a IA local, não gasta.
- **⚙️ Programa, sem IA:** Memória, arquivos, trava de comandos, aprovação, cofre e demonstração rodam no seu computador, sem gastar IA.
- **🔌 Serviço externo:** OpenRouter é opcional e pode cobrar por uso. O Telegram também é opcional, e o kit só o usa para trocar mensagens.

## O que vem no kit

Este kit serve para você ter um assistente de IA no seu computador, que lembra do que você conta e pede o seu OK antes de rodar comandos que não sejam só de leitura. Para isso, você recebe:

**As peças do assistente**

- **[Conversa no terminal e no Telegram](intelecto/canais/telegram.py)**: recebe suas mensagens e responde; no Telegram, só conversa com as contas que você autorizar.
- **[Escolha do cérebro](intelecto/provedores)**: liga o assistente a uma IA local (Ollama), à nuvem (OpenRouter) ou à sua assinatura do Claude Code ou do Codex.
- **[Fichas de identidade](intelecto/identidade)**: guardam, em quatro textos que você edita, o jeito de ser, as regras, os seus dados e as memórias iniciais.
- **[Memória](intelecto/memoria/store.py)**: guarda fatos no seu computador, sem repetir os iguais, e busca os que combinam com a sua pergunta.
- **[Ferramentas de arquivos e plugins](intelecto/ferramentas)**: leem, gravam e listam arquivos só na pasta de trabalho; plugins (extras instalados à parte) entram se você ligar.
- **[Trava, aprovação e registro](intelecto/seguranca/trava.py)**: libera comando que só lê dentro da pasta de trabalho, pede OK para os outros, recusa os destrutivos que reconhece e anota cada decisão.
- **[Cofre e caixa isolada](intelecto/seguranca)**: cifra suas chaves e, se você tiver Docker e ligar a opção, roda cada comando num ambiente descartável sem internet.

**O que vem junto**

- **[Medição do assistente](intelecto/avaliacao.py)**: roda 8 tarefas fixas, mostra acertos, tempo e tokens (pedaços de texto que a IA processa) e compara cérebros.
- **[Recursos avançados](intelecto/avancado)**: demonstra tarefas longas, rotinas e citações conferidas; são peças testadas, ainda não ligadas à conversa.
- **[5 exemplos de assistente](exemplos)**: trazem listas para o Claude Code ou o Codex construir: Telegram, negócio, programador, uso local e casa com voz.
- **[Modelos para ligar o bot sozinho](servico)**: iniciam o bot do Telegram com o sistema e o religam se cair, no Linux ou no macOS (este ainda não testado).
- **[Testes automáticos](tests)**: conferem memória, trava, cofre, conexões e recursos avançados; precisam do pytest, um programa de testes.

## O processo, do início ao fim

| # | Passo | Comando | Quem |
|---|---|---|---|
| 1 | Baixar | `cd ~ && git clone https://github.com/inematds/intelecto-v2 && cd intelecto-v2` | você |
| 2 | Ver funcionando sem nada instalado | `python3 -m intelecto demo` | ⚙️ script |
| 3 | Instalar o cérebro local | [ollama.com](https://ollama.com) → `ollama pull qwen3.6:35b-a3b` (ou um modelo menor, ver o guia) | você |
| 4 | Configurar | `python3 -m intelecto configurar` | você |
| 5 | Dar a sua cara | editar `~/.intelecto2/identidade/SOUL.md`, `USER.md`, `MEMORY.md` | você |
| 6 | Conferir | `python3 -m intelecto verificar` → `tudo certo` | ⚙️ script |
| 7 | Conversar | `python3 -m intelecto` | você |
| 8 | Telegram (opcional) | @BotFather → `python3 -m intelecto cofre guardar telegram` → `/id` no bot → seu id no `configurar` → `python3 -m intelecto telegram` | você |
| 9 | Ligar sozinho (opcional) | `servico/intelecto-telegram.service` (Linux) ou `servico/club.inema.intelecto.plist` (macOS) | ⚙️ serviço |
| 10 | Rodar comandos na caixa (opcional) | `configurar` → executor `caixa` (precisa de Docker) | você |
| 11 | Provar que está tudo certo | `python3 -m pytest -q` → `116 passed` | ⚙️ testes |
| 12 | Proteger o projeto com a caixa-do-agente | ver [Como a caixa-do-agente melhora o seu projeto](#como-a-caixa-do-agente-melhora-o-seu-projeto) | você |
| 13 | Ver os recursos avançados | `python3 -m intelecto avancado` | ⚙️ script |
| 13b | Medir o seu assistente (e comparar cérebros) | `python3 -m intelecto avaliar` → `--comparar` | ⚙️ script |
| 13c | Ligar um plugin (ex.: painel da máquina) | `pip install git+https://github.com/inematds/painel-jarvis` → `INTELECTO_PLUGINS=painel python3 -m intelecto` | você |
| 14 | Ir além: escolher ingredientes e gerar o `meu-assistente.md` | [mercearia](https://inematds.github.io/intelecto-v2/guia/mercearia/) ou `exemplos/*.md` → entregar ao Claude Code/Codex na pasta | você + 🤖 agente |

## Comandos

```
python3 -m intelecto conversar [--provedor ollama|openrouter|claude|codex|mock] [--modelo M] [--executor local|caixa] [--aprovacao perigosos|sempre|nunca]
python3 -m intelecto demo
python3 -m intelecto telegram
python3 -m intelecto configurar [--nao-interativo --provedor P --modelo M --nome N]
python3 -m intelecto cofre guardar|listar|apagar [nome]
python3 -m intelecto memoria [busca]
python3 -m intelecto auditoria [-n 20]
python3 -m intelecto verificar
python3 -m intelecto avancado
python3 -m intelecto avaliar [--provedor P --modelo M] [--tarefas minhas.json] [--tempo 180] [--comparar] [--nao-gravar]
```

Tudo do assistente fica em `~/.intelecto2/` (troque com `INTELECTO_HOME`): `config.json`, `memoria.db`,
`identidade/`, `area/` (a única pasta que as ferramentas enxergam), `auditoria.jsonl` e o cofre (`.cofre`).

## O que foi testado, e onde

| Item | Como foi testado (12/11/2026) |
|---|---|
| Loop, memória, ferramentas, trava, aprovação, cofre, auditoria | 68 testes automáticos (`python3 -m pytest -q`) |
| Ollama local | ao vivo com `qwen3.6:35b-a3b`: guardou "meu nome é Nei e moro em Porto Alegre" e lembrou numa execução seguinte. Com `llama3.2` (3B) quase não usa as ferramentas sozinho; desde a v2.0.1, "lembre que …" é guardado direto pelo assistente, e o llama3.2 também lembrou (13/11/2026). |
| Executor caixa | ao vivo, Docker 28: vê só a pasta de trabalho, não vê as variáveis do seu terminal, sem internet |
| OpenRouter e Telegram | contra servidores falsos locais (formato dos pedidos, chave no cabeçalho, filtro de dono, aprovação por /sim). **Não testados ao vivo**: dependem da sua chave e do seu bot. |
| claude e codex (assinatura) | ao vivo em 26/11/2026 (Claude Code 2.1.332 com sonnet, Codex 0.172.0): os dois pediram `salvar_memoria` e `listar_arquivos`, o INTELECTO executou e registrou na auditoria. Mais 15 testes contra CLIs falsas. |
| macOS | não testado (o serviço launchd e o id da máquina pelo `ioreg` estão no código) |

## Como a caixa-do-agente melhora o seu projeto

O INTELECTO protege **o que o assistente faz** (trava, aprovação, caixa por comando). A
[caixa-do-agente](https://inematds.github.io/caixa-do-agente/guia/) protege **o projeto enquanto você ou outro agente
mexe nele** (Claude Code, Codex): roda tudo numa cópia sem senhas e sem internet, e você só aplica o que aprovar.

```bash
# 1. imagem com o pytest (a caixa não tem internet para instalar nada)
docker build -t intelecto-v2-testes caixa/
# 2. os testes do INTELECTO numa cópia sem .env, sem rede, que se apaga no fim
~/caixa-do-agente/caixa.sh ~/intelecto-v2 --imagem intelecto-v2-testes -- python3 -m pytest -q -p no:cacheprovider
# 3. nota da proteção de quem programa no projeto (só lê)
python3 ~/caixa-do-agente/auditar.py ~/intelecto-v2
```

Resultado real nesta máquina: o `.env` ficou fora da cópia, `67 passed, 1 skipped` (o teste que precisa de Docker
dentro da caixa é pulado) e `0 arquivo(s) mudaram`. Os números do auditor estão no guia.

## Versões

- **v2.4.3** (25/12/2026): trava mais rígida. Até a v2.4.2, alguns comandos que pareciam só leitura rodavam sem perguntar, inclusive os que liam arquivos fora da pasta de trabalho. Agora eles pedem o seu OK, e comando com `*`, `;` ou `&` também. Já instalou? Atualize com `git pull`.
- **v2.4**: cérebro pela assinatura: provedores `claude` (Claude Code) e `codex` (ChatGPT/Codex), sem chave de API e sem GPU.
- **v2.3**: plugins pelo entry point `intelecto.plugins` (só os que você liga; nunca substituem ferramenta de fábrica). Primeiro: [painel-jarvis](https://github.com/inematds/painel-jarvis).
- **v2.2**: medição (`python3 -m intelecto avaliar`): acerto, tempo, rodadas e tokens por cérebro, com `--comparar`.
- **v2.1**: recursos avançados em `intelecto/avancado/` ([docs/RECURSOS-AVANCADOS.md](docs/RECURSOS-AVANCADOS.md)).
- **v2 (este repo)**: código completo e testado, sem dependências, Linux e macOS, caixa por comando.
- **v1**: [inematds/intelecto](https://github.com/inematds/intelecto) (a mercearia de frameworks e o plano) e o curso
  [intelecto-curso](https://inematds.github.io/intelecto-curso/) continuam no ar. O que mudou: [docs/v1-para-v2.md](docs/v1-para-v2.md).

Licença MIT · [inema.club](https://inema.club)
