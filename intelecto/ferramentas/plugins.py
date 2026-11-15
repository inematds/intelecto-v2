"""Plugins: ferramentas de pacotes instalados à parte (ex.: painel-jarvis), achados pelo entry point `intelecto.plugins`.

Só carrega o que o dono ligou: `plugins` no config.json ou INTELECTO_PLUGINS=painel,outro.
Cada entry point aponta para uma função `f(pecas) -> [Ferramenta, ...]`.
Regras: plugin que quebra vira aviso (o assistente sobe igual); plugin NUNCA substitui uma ferramenta que já existe
(senão um pacote poderia trocar o rodar_comando e escapar da trava).
"""
import os
from importlib.metadata import entry_points

GRUPO = "intelecto.plugins"


def ligados(config) -> list:
    nomes = list(getattr(config, "plugins", []) or [])
    for n in os.environ.get("INTELECTO_PLUGINS", "").split(","):
        if n.strip() and n.strip() not in nomes:
            nomes.append(n.strip())
    return nomes


def carregar(config, pecas, registro, eps=None) -> list:
    """Põe no registro as ferramentas dos plugins ligados; devolve avisos (texto) do que não deu."""
    avisos = []
    nomes = ligados(config)
    if not nomes:
        return avisos
    achados = {ep.name: ep for ep in (eps if eps is not None else entry_points(group=GRUPO))}
    for nome in nomes:
        ep = achados.get(nome)
        if ep is None:
            avisos.append(f"plugin '{nome}' não está instalado (pip install do pacote dele)")
            continue
        try:
            novas = list(ep.load()(pecas))
        except Exception as e:
            avisos.append(f"plugin '{nome}' falhou ao carregar: {e}")
            continue
        for f in novas:
            if registro.pegar(f.nome) is not None:
                avisos.append(f"plugin '{nome}': ferramenta '{f.nome}' já existe, ignorada")
                continue
            registro.adicionar(f)
    return avisos
