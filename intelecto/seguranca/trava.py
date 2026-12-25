"""Trava de comandos: classifica cada comando ANTES de rodar.

Três resultados:
  livre     — só lê, e só dentro da pasta de trabalho (ls, cat, grep…): roda sem perguntar
  aprovar   — qualquer outro: precisa do OK do dono (ver aprovacao.py)
  bloqueado — destrutivo conhecido: nunca roda, nem com OK

O padrão é "precisa aprovar". Para passar direto, o comando tem de cumprir tudo: programa da lista,
opção conhecida, caminho dentro da pasta de trabalho e nenhum recurso do shell além do `|` entre
comandos também livres. A lista de bloqueio é a segunda rede, não a primeira. A rede de verdade é
a caixa (executor="caixa").
"""
import os
import re
import shlex
from dataclasses import dataclass

LIVRE, APROVAR, BLOQUEADO = "livre", "aprovar", "bloqueado"

# programa → letras aceitas nas opções curtas, opções longas aceitas. Fora disso, pergunta.
# Ficam de fora de propósito: env (roda outro programa), printenv (mostra senha), tee, xargs, awk, sed.
_N = "0123456789"
LEEM = {
    "ls": ("lahtrS1RAFd", {"--all", "--human-readable"}),
    "cat": ("nb", {"--number"}),
    "head": ("nc" + _N, set()),
    "tail": ("nc" + _N, set()),                      # sem -f, que não termina
    "wc": ("lwcm", {"--lines", "--words"}),
    "grep": ("invcwEFrlHhoeABC" + _N, {"--ignore-case", "--count"}),   # sem -f e -R, que leem fora da pasta
    "sort": ("nrufbhkt,;:" + _N, set()),                # sem -o, que grava
    "cut": ("dfcbs,:;-| " + _N, set()),
    "nl": ("ba", set()),
    "file": ("bi", set()),
    "stat": ("", set()),
    "du": ("shacd" + _N, {"--summarize", "--human-readable"}),
    "tree": ("adL" + _N, set()),                     # sem -o, que grava
}
# programa → letras aceitas. Não recebem nome de arquivo (uniq a b grava em b).
SEM_ARQUIVO = {"pwd": "", "whoami": "", "date": "uR", "uptime": "p", "free": "hmg", "df": "hT",
               "uname": "amrs", "id": "ugn", "uniq": "cdui"}
# programa → só mexe com o texto que recebe, nunca com arquivo.
SO_TEXTO = {"echo", "basename", "dirname", "tr", "true"}
FIND_OK = {"-name", "-iname", "-type", "-maxdepth", "-mindepth", "-size", "-mtime", "-mmin", "-empty", "-print", "-o", "-a", "-not"}
# Caractere que faz o shell fazer mais do que rodar o programa. O `|` é tratado à parte.
SHELL = re.compile(r"[;&<>$`(){}\[\]*?~!#\\\n\r]")

# Padrões destrutivos: bloqueados sempre (texto normalizado, minúsculo).
PADROES_BLOQUEIO = [
    (r"\bmkfs(\.\w+)?\b", "formatar disco"),
    (r"\bdd\b.*\bof=/dev/", "escrever direto no disco"),
    (r">\s*/dev/(sd|nvme|hd|mmcblk)", "escrever direto no disco"),
    (r"\b(shutdown|reboot|halt|poweroff)\b", "desligar a máquina"),
    (r":\(\)\s*\{\s*:\|:&\s*\};:", "fork bomb"),
    (r"\bchmod\b.*-r.*\b777\b\s+/(\s|$)", "abrir permissão do sistema inteiro"),
    (r"\b(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", "baixar e executar script"),
    (r"\b(sudo|doas|pkexec)\b", "comando como administrador"),
    (r"shutil\.rmtree\(\s*['\"](/|~)", "apagar a raiz por código"),
    (r"\bfind\s+(/|~|\$home)/?\s+-(delete|(exec|execdir)\s+rm)\b", "apagar o sistema ou a pasta pessoal"),
    (r"\bos\.system\(.*rm\s+-", "apagar por código"),
]
RAIZ = re.compile(r"/|/\.?\*|/\.|/[^/\s]+|(/(home|users)/[^/\s]+|~|\$home|\$\{home[^}]*\}|\.\.)(/\.\.)*(/\.?\*?)?")
RM = re.compile(r"\brm\b([^;&|\n]*)")


@dataclass
class Veredito:
    classe: str
    motivo: str = ""


def _rm_perigoso(baixo: str) -> bool:
    """Acha o rm em qualquer posição (env rm, bash -c 'rm …', depois de & ou |)."""
    limpo = re.sub(r"[()`]", " ", re.sub(r"['\"\\]", "", baixo))       # 'r'm e r\\m também são rm
    for m in RM.finditer(limpo):
        partes = [re.sub(r"/{2,}", "/", p) for p in m[1].split()]
        recursivo = any(re.fullmatch(r"--r[a-z]*|-[a-z]*r[a-z]*", p) for p in partes)
        alvos = [p for p in partes if not p.startswith("-")]
        if recursivo and any(RAIZ.fullmatch(a) or RAIZ.fullmatch(a.rstrip("/")) for a in alvos):
            return True
    return False


def _dentro(area: str, caminho: str, montada: str = "") -> bool:
    raiz = os.path.realpath(area)
    if montada and (caminho + "/").startswith(montada + "/"):   # na caixa, a pasta de trabalho aparece como /trabalho
        caminho = raiz + caminho[len(montada):]
    alvo = os.path.realpath(os.path.join(raiz, caminho))      # segue atalho (link) antes de comparar
    return alvo == raiz or alvo.startswith(raiz + os.sep)


def _mascara(texto: str) -> str:
    """Mesmo tamanho do comando, com 'x' no que as aspas deixam literal. Sobra à vista só o que o shell interpreta."""
    saida, aspas = [], ""
    for c in texto:
        if aspas:
            fecha = c == aspas
            saida.append("x" if fecha or aspas == "'" or c not in '$`\\!' else c)
            aspas = "" if fecha else aspas
        else:
            aspas = c if c in "'\"" else ""
            saida.append("x" if aspas else c)
    return "".join(saida)


def _so_le(trecho: str, area: str, montada: str) -> str:
    """Motivo para perguntar, ou "" se o comando simples só lê dentro da pasta."""
    try:
        argv = shlex.split(trecho)
    except ValueError:
        return "aspas sem fechar"
    if not argv:
        return "não entendi o comando"
    prog, args = argv[0], argv[1:]
    if prog in SO_TEXTO:
        return ""
    if "--" in args:                 # muda o sentido do que vem depois, e o find ainda lê -exec e -delete
        return f"{prog} com --"
    if prog == "date" and len(args) == 1 and re.fullmatch(r"\+[\w%:/., -]+", args[0]):
        return ""
    if prog in SEM_ARQUIVO:
        ok = all(len(a) > 1 and a[0] == "-" and set(a[1:]) <= set(SEM_ARQUIVO[prog]) for a in args)
        return "" if ok else f"{prog} com opção que não conheço"
    if prog != "find" and prog not in LEEM:
        return f"'{prog}' não é só leitura"
    curtas, longas = LEEM.get(prog, ("", FIND_OK))
    for a in args:
        if a.startswith("-") and len(a) > 1:
            if a in longas or (prog == "find" and re.fullmatch(r"-\d+", a)):
                continue
            if a.startswith("--") or prog == "find" or not set(a[1:]) <= set(curtas):
                return f"{prog} com opção que não conheço ({a})"
        elif not _dentro(area, a, montada):
            return "lê fora da pasta de trabalho"
    return ""


def _pergunta(bruto: str, area: str, montada: str) -> str:
    """Motivo para perguntar sobre o comando inteiro, ou "" se cada trecho entre | só lê dentro da pasta."""
    mascara = _mascara(bruto)
    if SHELL.search(mascara):
        return "usa recurso do shell (juntar comandos, redirecionar, substituir, * ou ~)"
    inicio = 0
    for fim in [i for i, c in enumerate(mascara) if c == "|"] + [len(bruto)]:
        motivo = _so_le(bruto[inicio:fim], area, montada)
        if motivo:
            return motivo
        inicio = fim + 1
    return ""


def classificar(comando: str, area: str = ".", montada: str = "") -> Veredito:
    """`area` é a pasta de trabalho, onde o comando vai rodar; `montada`, o nome dela dentro da caixa."""
    bruto = (comando or "").strip()
    if not bruto:
        return Veredito(BLOQUEADO, "comando vazio")
    if "\0" in bruto:
        return Veredito(BLOQUEADO, "caractere inválido")
    pergunta = _pergunta(bruto, area, montada)
    if not pergunta:                 # antes dos bloqueios: "grep sudo notas.txt" só procura a palavra
        return Veredito(LIVRE)
    baixo = " ".join(bruto.lower().split())
    for padrao, motivo in PADROES_BLOQUEIO:
        if re.search(padrao, baixo):
            return Veredito(BLOQUEADO, motivo)
    if _rm_perigoso(baixo):
        return Veredito(BLOQUEADO, "apagar pasta do sistema ou a pasta pessoal")
    return Veredito(APROVAR, pergunta)
