"""Plugins pelo entry point intelecto.plugins: só os ligados, sem substituir ferramenta de fábrica."""
from intelecto.config import Config
from intelecto.ferramentas import plugins
from intelecto.ferramentas.base import Ferramenta, Registro, Resultado


class Eco(Ferramenta):
    def __init__(self, nome):
        self.nome, self.descricao, self.parametros = nome, "teste", {"type": "object", "properties": {}}

    async def executar(self, **a):
        return Resultado(True, self.nome)


class EP:
    def __init__(self, name, fn):
        self.name, self._fn = name, fn

    def load(self):
        return self._fn


def quebra(pecas):
    raise RuntimeError("bug do plugin")


EPS = [EP("painel", lambda p: [Eco("painel_resumo"), Eco("rodar_comando")]), EP("ruim", quebra)]


def test_sem_plugin_ligado_nao_carrega_nada(monkeypatch):
    monkeypatch.delenv("INTELECTO_PLUGINS", raising=False)
    r = Registro([Eco("rodar_comando")])
    assert plugins.carregar(Config(), None, r, EPS) == []
    assert [f.nome for f in r.todas()] == ["rodar_comando"]


def test_liga_pela_config_e_nao_troca_ferramenta_de_fabrica(monkeypatch):
    monkeypatch.delenv("INTELECTO_PLUGINS", raising=False)
    fabrica = Eco("rodar_comando")
    r = Registro([fabrica])
    avisos = plugins.carregar(Config(plugins=["painel"]), None, r, EPS)
    assert r.pegar("painel_resumo") is not None
    assert r.pegar("rodar_comando") is fabrica  # a trava continua sendo a de fábrica
    assert any("já existe" in a for a in avisos)


def test_liga_pela_variavel_e_avisa_quebrado_e_ausente(monkeypatch):
    monkeypatch.setenv("INTELECTO_PLUGINS", "ruim, nao-instalado")
    r = Registro([])
    avisos = plugins.carregar(Config(), None, r, EPS)
    assert r.todas() == []
    assert any("bug do plugin" in a for a in avisos) and any("não está instalado" in a for a in avisos)
