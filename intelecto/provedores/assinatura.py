"""Assinatura: o cérebro é o Claude Code (`claude -p`) ou o Codex (`codex exec`) que você já usa logado.

Sem chave de API e sem GPU: a conta é a sua assinatura (Claude Pro/Max ou ChatGPT Plus/Pro).
A CLI só PENSA: as ferramentas dela ficam desligadas e ela responde num JSON com o texto
e as ferramentas do INTELECTO que quer chamar. Quem executa continua sendo o laço do
INTELECTO, com a trava, a aprovação e a pasta de trabalho de sempre.

Para garantir que é a assinatura (e não a API), as variáveis de chave de API são tiradas
do ambiente da CLI. Caminho da CLI: `claude`/`codex` no PATH, ou INTELECTO_CLAUDE_BIN /
INTELECTO_CODEX_BIN.
"""
import asyncio
import json
import os
import shutil
import tempfile
import uuid

from .base import ErroProvedor, Provedor, Resposta, args_dict

SEM_MODELO = ("", "padrao", "padrão", "default")

PROTOCOLO = """Você é o cérebro de um assistente pessoal chamado pelo programa INTELECTO.
Você NÃO executa nada: não use ferramentas próprias, não leia arquivos, não rode comandos.
Quando precisar agir, peça uma das ferramentas do INTELECTO listadas abaixo; ele executa e
devolve o resultado na próxima rodada.

Responda SEMPRE com um único objeto JSON, sem texto antes ou depois e sem cercas de código:
{"texto": "<o que dizer ao usuário (pode ser vazio se for chamar ferramenta)>",
 "chamadas": [{"nome": "<ferramenta>", "args": {<argumentos>}}]}
Sem ferramenta a chamar, use "chamadas": []."""


def _ferramentas(ferramentas) -> str:
    if not ferramentas:
        return "Ferramentas do INTELECTO: nenhuma nesta rodada (responda só com texto)."
    linhas = ["Ferramentas do INTELECTO (nome, o que faz, parâmetros em JSON Schema):"]
    for f in ferramentas:
        linhas.append(f"- {f.nome}: {f.descricao}\n  parâmetros: {json.dumps(f.parametros, ensure_ascii=False)}")
    return "\n".join(linhas)


def montar(mensagens, ferramentas) -> tuple:
    """Devolve (sistema, conversa) em texto: as instruções e a conversa até agora."""
    sistema = [PROTOCOLO, _ferramentas(ferramentas)]
    conversa = []
    for m in mensagens:
        if m.papel == "system":
            sistema.append(m.texto or "")
        elif m.papel == "user":
            conversa.append(f"[usuário]\n{m.texto or ''}")
        elif m.papel == "assistant":
            bloco = f"[você]\n{m.texto or ''}"
            if m.chamadas:
                pedidos = [{"nome": c["nome"], "args": c.get("args", {})} for c in m.chamadas]
                bloco += f"\n(pediu as ferramentas: {json.dumps(pedidos, ensure_ascii=False)})"
            conversa.append(bloco)
        elif m.papel == "tool":
            conversa.append(f"[resultado da ferramenta {m.nome or ''}]\n{m.texto or ''}")
    conversa.append("Agora responda à última mensagem, só com o objeto JSON.")
    return "\n\n".join(sistema), "\n\n".join(conversa)


def ler_resposta(bruto: str) -> Resposta:
    """Extrai o JSON da resposta. Se não vier JSON, o texto inteiro vira a resposta (sem ferramenta)."""
    t = (bruto or "").strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("\n") + 1:] if "\n" in t else t
    ini, fim = t.find("{"), t.rfind("}")
    dados = None
    if ini != -1 and fim > ini:
        try:
            dados = json.loads(t[ini:fim + 1])
        except json.JSONDecodeError:
            dados = None
    if not isinstance(dados, dict) or not ({"texto", "chamadas"} & dados.keys()):
        return Resposta(texto=(bruto or "").strip())
    chamadas = []
    for c in dados.get("chamadas") or []:
        if isinstance(c, dict) and c.get("nome"):
            chamadas.append({"id": uuid.uuid4().hex[:8], "nome": str(c["nome"]), "args": args_dict(c.get("args"))})
    return Resposta(texto=str(dados.get("texto") or ""), chamadas=chamadas)


def _ambiente(tirar) -> dict:
    env = dict(os.environ)
    for k in tirar:
        env.pop(k, None)
    return env


async def _rodar(cmd: list, entrada: str, env: dict, cwd: str, tempo: int) -> tuple:
    try:
        p = await asyncio.create_subprocess_exec(*cmd, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.PIPE, env=env, cwd=cwd)
    except OSError as e:
        raise ErroProvedor(f"não consegui abrir {cmd[0]}: {e}") from e
    try:
        out, err = await asyncio.wait_for(p.communicate(entrada.encode()), timeout=tempo)
    except asyncio.TimeoutError as e:
        p.kill()
        await p.wait()
        raise ErroProvedor(f"{os.path.basename(cmd[0])} não respondeu em {tempo} s") from e
    return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


class _PelaAssinatura(Provedor):
    variavel_bin = ""
    programa = ""
    chaves_api = ()
    como_logar = ""

    def __init__(self, modelo: str = "", tempo: int = 300):
        self.modelo = (modelo or "").strip()
        self.tempo = tempo
        self.bin = os.environ.get(self.variavel_bin) or shutil.which(self.programa)
        if not self.bin:
            raise ErroProvedor(f"não achei o `{self.programa}` no PATH: instale e faça login ({self.como_logar})")

    def _modelo(self) -> list:
        return [] if self.modelo.lower() in SEM_MODELO else ["--model", self.modelo]


class ClaudeAssinatura(_PelaAssinatura):
    """Claude Code em modo `-p`, ferramentas dele desligadas, sem MCP, sem hooks, sem gravar sessão."""
    nome = "claude"
    variavel_bin = "INTELECTO_CLAUDE_BIN"
    programa = "claude"
    chaves_api = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
    como_logar = "rode `claude` uma vez e entre com a sua conta"

    async def conversar(self, mensagens, ferramentas=None) -> Resposta:
        sistema, conversa = montar(mensagens, ferramentas)
        cmd = [self.bin, "-p", "--output-format", "json", "--tools", "", "--strict-mcp-config",
               "--no-session-persistence", "--setting-sources", "", "--system-prompt", sistema, *self._modelo()]
        with tempfile.TemporaryDirectory(prefix="intelecto-claude-") as pasta:
            rc, out, err = await _rodar(cmd, conversa, _ambiente(self.chaves_api), pasta, self.tempo)
        try:
            d = json.loads(out)
        except json.JSONDecodeError:
            raise ErroProvedor(f"claude saiu com código {rc} sem JSON: {(err or out).strip()[:300]}")
        if rc != 0 or d.get("is_error"):
            raise ErroProvedor(f"claude falhou ({d.get('subtype') or rc}): {str(d.get('result') or err)[:300]}")
        r = ler_resposta(d.get("result") or "")
        u = d.get("usage") or {}
        r.uso = {"entrada": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                 + (u.get("cache_creation_input_tokens") or 0), "saida": u.get("output_tokens") or 0}
        return r


class CodexAssinatura(_PelaAssinatura):
    """Codex em `exec`, caixa só de leitura numa pasta vazia, sem gravar sessão."""
    nome = "codex"
    variavel_bin = "INTELECTO_CODEX_BIN"
    programa = "codex"
    chaves_api = ("OPENAI_API_KEY", "CODEX_API_KEY")
    como_logar = "rode `codex login` e entre com a sua conta do ChatGPT"

    async def conversar(self, mensagens, ferramentas=None) -> Resposta:
        sistema, conversa = montar(mensagens, ferramentas)
        with tempfile.TemporaryDirectory(prefix="intelecto-codex-") as pasta:
            saida = os.path.join(pasta, "resposta.txt")
            cmd = [self.bin, "exec", "-s", "read-only", "--skip-git-repo-check", "--ephemeral", "--color", "never",
                   "-o", saida, *(["-m", self.modelo] if self._modelo() else []), "-"]
            rc, out, err = await _rodar(cmd, f"{sistema}\n\n---\n\n{conversa}", _ambiente(self.chaves_api), pasta, self.tempo)
            texto = open(saida, encoding="utf-8").read() if os.path.isfile(saida) else ""
        if rc != 0 or not texto.strip():
            raise ErroProvedor(f"codex saiu com código {rc}: {(err or out).strip()[-300:]}")
        return ler_resposta(texto)
