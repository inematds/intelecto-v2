"""Provedores pela assinatura (claude / codex): testados contra CLIs falsas, nunca a de verdade."""
import asyncio
import json
import os
import stat
import sys

import pytest

from intelecto import config as cfg
from intelecto.provedores import criar
from intelecto.provedores.assinatura import ClaudeAssinatura, CodexAssinatura, ler_resposta, montar
from intelecto.provedores.base import DefFerramenta, ErroProvedor, Mensagem

from test_cli import roda


def _cli_falsa(tmp_path, nome, corpo):
    """Escreve um executável Python que grava argv/env/stdin em <nome>.log e roda `corpo`."""
    log = tmp_path / f"{nome}.log"
    script = tmp_path / nome
    script.write_text(f"""#!{sys.executable}
import json, os, sys
entrada = sys.stdin.read()
json.dump({{"argv": sys.argv[1:], "env": sorted(os.environ), "stdin": entrada, "cwd": os.getcwd()}}, open({str(log)!r}, "w"))
{corpo}
""")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script, log


FERR = [DefFerramenta("hora", "diz a hora", {"type": "object", "properties": {}})]
MSGS = [Mensagem("system", "Seja breve."), Mensagem("user", "que horas são?")]


def test_claude_formato_trava_e_chave_fora(tmp_path, monkeypatch):
    resposta = {"type": "result", "subtype": "success", "is_error": False,
                "result": '{"texto": "", "chamadas": [{"nome": "hora", "args": {}}]}',
                "usage": {"input_tokens": 3, "cache_read_input_tokens": 7, "output_tokens": 5}}
    bin_, log = _cli_falsa(tmp_path, "claude", f"print(json.dumps({resposta!r}))")
    monkeypatch.setenv("INTELECTO_CLAUDE_BIN", str(bin_))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "nao-pode-passar")
    r = asyncio.run(ClaudeAssinatura("sonnet").conversar(MSGS, FERR))
    assert r.chamadas and r.chamadas[0]["nome"] == "hora" and r.chamadas[0]["id"]
    assert r.uso == {"entrada": 10, "saida": 5}
    visto = json.load(open(log))
    a = visto["argv"]
    assert a[a.index("--tools") + 1] == ""                 # ferramentas da CLI desligadas
    assert "--strict-mcp-config" in a and "--no-session-persistence" in a
    assert a[a.index("--model") + 1] == "sonnet"
    sistema = a[a.index("--system-prompt") + 1]
    assert "hora" in sistema and "Seja breve." in sistema
    assert "que horas são?" in visto["stdin"]
    assert "ANTHROPIC_API_KEY" not in visto["env"]        # assinatura, nunca a API
    assert not os.path.exists(visto["cwd"])                # rodou numa pasta temporária, já apagada


def test_claude_modelo_padrao_nao_passa_flag(tmp_path, monkeypatch):
    bin_, log = _cli_falsa(tmp_path, "claude", 'print(json.dumps({"is_error": False, "result": "oi sem json"}))')
    monkeypatch.setenv("INTELECTO_CLAUDE_BIN", str(bin_))
    r = asyncio.run(ClaudeAssinatura("padrao").conversar(MSGS))
    assert r.texto == "oi sem json" and r.chamadas == []
    assert "--model" not in json.load(open(log))["argv"]


def test_claude_erro_vira_mensagem(tmp_path, monkeypatch):
    bin_, _ = _cli_falsa(tmp_path, "claude",
                         'print(json.dumps({"is_error": True, "subtype": "error", "result": "limite"})); sys.exit(1)')
    monkeypatch.setenv("INTELECTO_CLAUDE_BIN", str(bin_))
    with pytest.raises(ErroProvedor, match="limite"):
        asyncio.run(ClaudeAssinatura().conversar(MSGS))


def test_codex_formato_e_chave_fora(tmp_path, monkeypatch):
    corpo = """saida = sys.argv[sys.argv.index("-o") + 1]
open(saida, "w").write('```json\\n{"texto": "são 10h", "chamadas": []}\\n```')"""
    bin_, log = _cli_falsa(tmp_path, "codex", corpo)
    monkeypatch.setenv("INTELECTO_CODEX_BIN", str(bin_))
    monkeypatch.setenv("OPENAI_API_KEY", "nao-pode-passar")
    r = asyncio.run(CodexAssinatura("gpt-teste").conversar(MSGS, FERR))
    assert r.texto == "são 10h" and r.chamadas == []
    visto = json.load(open(log))
    a = visto["argv"]
    assert a[0] == "exec" and a[a.index("-s") + 1] == "read-only" and "--ephemeral" in a
    assert a[a.index("-m") + 1] == "gpt-teste" and a[-1] == "-"
    assert "hora" in visto["stdin"] and "que horas são?" in visto["stdin"]
    assert "OPENAI_API_KEY" not in visto["env"]


def test_codex_sem_resposta_e_erro(tmp_path, monkeypatch):
    bin_, log = _cli_falsa(tmp_path, "codex", 'sys.stderr.write("not logged in"); sys.exit(2)')
    monkeypatch.setenv("INTELECTO_CODEX_BIN", str(bin_))
    with pytest.raises(ErroProvedor, match="not logged in"):
        asyncio.run(CodexAssinatura("padrao").conversar(MSGS))
    assert "-m" not in json.load(open(log))["argv"]


def test_cli_ausente(monkeypatch):
    monkeypatch.delenv("INTELECTO_CODEX_BIN", raising=False)
    monkeypatch.setenv("PATH", "/caminho/que/nao/existe")
    with pytest.raises(ErroProvedor, match="codex login"):
        CodexAssinatura()


def test_ler_resposta_e_montar():
    r = ler_resposta('antes {"texto": "x", "chamadas": [{"nome": "ler", "args": "{\\"a\\": 1}"}, {"sem": "nome"}]} depois')
    assert r.texto == "x" and [c["nome"] for c in r.chamadas] == ["ler"] and r.chamadas[0]["args"] == {"a": 1}
    assert ler_resposta('{"outra": 1}').texto == '{"outra": 1}'      # JSON que não é o combinado vira texto
    hist = [Mensagem("user", "oi"), Mensagem("assistant", "", chamadas=[{"id": "1", "nome": "hora", "args": {}}]),
            Mensagem("tool", "10h", id_chamada="1", nome="hora")]
    sistema, conversa = montar(hist, None)
    assert "nenhuma nesta rodada" in sistema
    assert conversa.index("[usuário]") < conversa.index("pediu as ferramentas") < conversa.index("resultado da ferramenta hora")


def test_fabrica_e_configurar(tmp_path, monkeypatch):
    bin_, _ = _cli_falsa(tmp_path, "claude", 'print("{}")')
    monkeypatch.setenv("INTELECTO_CLAUDE_BIN", str(bin_))
    assert criar(cfg.Config(provedor="claude", modelo="sonnet")).nome == "claude"
    assert "claude" in cfg.PROVEDORES and "codex" in cfg.PROVEDORES
    home = tmp_path / "h"
    assert roda(["configurar", "--nao-interativo", "--provedor", "codex"], home).returncode == 0
    assert json.load(open(home / "config.json"))["modelo"] == "padrao"
