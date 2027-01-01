"""Motor da prévia isolada: abre, lê, vigia e reinicia o Hyprland isolado.

Tudo que vem do isolamento é tratado como não confiável: arquivos são lidos por
cópia (um mmap derrubaria o editor se o arquivo fosse encurtado lá dentro), sem
seguir links, e tamanho e formato são conferidos antes do uso.
"""
import fcntl
import os
import re
import shutil
import stat
import struct
import subprocess
import tempfile
import time
from pathlib import Path

from PySide6.QtGui import QImage

AQUI = Path(__file__).resolve().parent
PREFIXO = "hyprsketch-janela."
MARCA = "dono"
ASSINATURA = b"hyprsketch-previa 1\n"

CABECALHO = struct.Struct("<8s4IQ")
TAMANHO_CABECALHO = 64
LADO_MAXIMO = 8192
# Códigos de wl_shm: ARGB8888 e XRGB8888 são 0 e 1; os demais usam fourcc.
FORMATOS = {
    0: QImage.Format.Format_RGB32,
    1: QImage.Format.Format_RGB32,
    0x34324258: QImage.Format.Format_RGBX8888,  # XB24
    0x34324241: QImage.Format.Format_RGBX8888,  # AB24
}


# ---- pasta temporária e limpeza de sobras ----

def criar_pasta():
    """Cria a pasta deste editor. Devolve (pasta, trava); a trava vale até ser fechada."""
    pasta = Path(tempfile.mkdtemp(prefix=PREFIXO))
    provisoria = pasta / (MARCA + ".novo")
    trava = os.open(provisoria, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
    fcntl.flock(trava, fcntl.LOCK_EX | fcntl.LOCK_NB)
    os.write(trava, ASSINATURA)
    # Só ganha o nome definitivo já travada: a limpeza nunca vê uma marca solta.
    provisoria.rename(pasta / MARCA)
    return pasta, trava


def limpar_sobras(base=None):
    """Apaga pastas deixadas por um editor que caiu. Devolve os nomes apagados.

    Só apaga se for pasta de verdade, deste usuário, com a marca deste programa
    e sem nenhum editor segurando a trava. Na dúvida, não mexe.
    """
    apagadas = []
    for pasta in Path(base or tempfile.gettempdir()).glob(PREFIXO + "*"):
        try:
            info = pasta.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
                continue
            fd = os.open(pasta / MARCA, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        except OSError:
            continue
        try:
            if os.read(fd, 64) != ASSINATURA:
                continue
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            shutil.rmtree(pasta)
            apagadas.append(pasta.name)
        except OSError:
            continue
        finally:
            os.close(fd)
    return apagadas


def ler_pequeno(caminho, limite=256):
    try:
        fd = os.open(caminho, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        return ""
    try:
        return os.read(fd, limite).decode("utf-8", "replace")
    except OSError:
        return ""
    finally:
        os.close(fd)


# ---- leitura de quadros ----

class LeitorShm:
    def __init__(self, pasta):
        # O editor cria e mantém aberto o arquivo; lá dentro só se escreve nele.
        self.fd = os.open(pasta / "quadros.shm", os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
        self.ultima = 0

    def fechar(self):
        os.close(self.fd)

    def cabecalho(self):
        dados = os.pread(self.fd, CABECALHO.size, 0)
        return CABECALHO.unpack(dados) if len(dados) == CABECALHO.size else None

    def ler(self):
        for _ in range(3):
            cab = self.cabecalho()
            if not cab or cab[0] != b"HSKPREV1" or cab[5] == self.ultima:
                return None
            _, largura, altura, passo, formato, sequencia = cab
            if (not 0 < largura <= LADO_MAXIMO or not 0 < altura <= LADO_MAXIMO
                    or not largura * 4 <= passo <= LADO_MAXIMO * 4 or formato not in FORMATOS):
                return None
            quadro = bytearray(passo * altura)
            if os.preadv(self.fd, [quadro], TAMANHO_CABECALHO + sequencia % 3 * len(quadro)) != len(quadro):
                return None
            depois = self.cabecalho()
            # O quadro copiado só volta a ser escrito depois de mais 2 publicados.
            if depois and depois[5] - sequencia < 2:
                self.ultima = sequencia
                return QImage(quadro, largura, altura, passo, FORMATOS[formato]).copy()
        return None


class LeitorGrim:
    def __init__(self, pasta):
        self.arquivo = pasta / "quadro.ppm"
        self.ultima = None

    def fechar(self):
        pass

    def ler(self):
        try:
            fd = os.open(self.arquivo, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        except OSError:
            return None
        with open(fd, "rb") as arquivo:
            estado = os.fstat(fd)
            versao = (estado.st_ino, estado.st_mtime_ns)
            if versao == self.ultima or estado.st_size > LADO_MAXIMO * LADO_MAXIMO * 3:
                return None
            self.ultima = versao
            imagem = QImage.fromData(arquivo.read(), "PPM")
        return None if imagem.isNull() else imagem


class LeitorErros:
    """Acompanha o log do shell e guarda os erros da última carga."""
    PASSO = 65536

    def __init__(self, arquivo):
        self.arquivo = arquivo
        self.posicao = 0
        self.resto = ""
        self.erros = []
        self.carregou = False

    def ler(self):
        try:
            fd = os.open(self.arquivo, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        except OSError:
            return
        try:
            # Se o shell inundar o log, pula para o fim em vez de travar o editor.
            tamanho = os.fstat(fd).st_size
            if tamanho - self.posicao > 4 * self.PASSO:
                self.posicao, self.resto = tamanho - self.PASSO, ""
            dados = os.pread(fd, self.PASSO, self.posicao)
        finally:
            os.close(fd)
        self.posicao += len(dados)
        *linhas, self.resto = (self.resto + dados.decode("utf-8", "replace")).split("\n")
        self.resto = self.resto[-4096:]
        for linha in linhas:
            if "Configuration Loaded" in linha:
                self.erros, self.carregou = [], True
            elif "Reloading configuration" in linha or "Launching config" in linha:
                self.erros = []
            elif re.search(r"\bERROR\b", linha) and len(self.erros) < 6:
                self.erros.append(re.sub(r"^.*?\bERROR\b[^:]*:\s*", "", linha)[:300])


# ---- sessão e supervisão ----

class Sessao:
    """Uma execução do isolamento. Reiniciar é descartar esta e abrir outra."""

    def __init__(self, pasta, shell, captura):
        self.pasta = pasta
        pasta.mkdir(mode=0o700)
        self.leitor = LeitorShm(pasta) if captura == "shm" else LeitorGrim(pasta)
        self.erros = LeitorErros(pasta / "shell.log")
        os.mkfifo(pasta / "ponteiro", 0o600)
        # Leitura e escrita: a abertura não espera o outro lado, e ele nunca vê fim de arquivo.
        self.ponteiro = os.open(pasta / "ponteiro", os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC)
        ambiente = {**os.environ, "PREVIA_SAIDA": str(pasta), "PREVIA_CAPTURA": captura,
                    "PREVIA_SHELL": str(shell)}
        ambiente.pop("WAYLAND_DISPLAY", None)
        self.processo = subprocess.Popen([AQUI / "isolado.sh", "--sem-janela"], env=ambiente,
                                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        self.inicio = self.ultimo_pulso = time.monotonic()
        self.pulso = ""
        self.travados = 0

    def enviar(self, comando):
        try:
            os.write(self.ponteiro, comando.encode() + b"\n")
        except OSError:
            pass  # a prévia parou de ler; perder um movimento do mouse não importa

    def situacao(self):
        """abrindo, viva, travada ou caiu"""
        agora = time.monotonic()
        if self.processo.poll() is not None:
            return "caiu"
        pulso = ler_pequeno(self.pasta / "pulso").strip()
        if pulso != self.pulso:
            self.pulso, self.ultimo_pulso = pulso, agora
            self.travados = self.travados + 1 if pulso.endswith("travado") else 0
        if self.pulso.endswith("caiu"):
            return "caiu"
        # Dois pulsos sem resposta, ou o vigia inteiro parado.
        if self.travados >= 2 or agora - self.ultimo_pulso > 10:
            return "travada"
        return "viva" if self.pulso.endswith("vivo") else "abrindo"

    def encerrar(self):
        # Só o processo que esta sessão abriu; com ele cai todo o isolamento.
        if self.processo.poll() is None:
            self.processo.terminate()
            try:
                self.processo.wait(2)
            except subprocess.TimeoutExpired:
                self.processo.kill()
                self.processo.wait()
        self.leitor.fechar()
        os.close(self.ponteiro)
        shutil.rmtree(self.pasta, ignore_errors=True)


class Supervisor:
    """Mantém a prévia de pé sem entrar em laço de reinícios."""
    LIMITE = 3        # reinícios automáticos seguidos
    SAUDAVEL = 10     # segundos viva para zerar a conta

    def __init__(self, shell, captura="shm"):
        self.shell, self.captura = Path(shell).resolve(), captura
        self.limpas = limpar_sobras()
        self.pasta, self.trava = criar_pasta()
        self.numero = self.tentativas = 0
        self.sessao = None
        self.parada = False
        self.erros = []
        self.mensagem = ""
        self.historico = []
        self.abrir()

    def abrir(self):
        self.numero += 1
        self.versao = self.versao_dos_arquivos()
        self.sessao = Sessao(self.pasta / f"sessao-{self.numero}", self.shell, self.captura)
        self.parada = False

    def versao_dos_arquivos(self):
        versoes = []
        for arquivo in self.shell.rglob("*.qml"):
            try:
                versoes.append((str(arquivo), arquivo.stat().st_mtime_ns))
            except OSError:
                pass
        return sorted(versoes)

    def reiniciar(self, manual=True):
        if manual:
            self.tentativas = 0
        if self.sessao:
            self.sessao.encerrar()
        self.abrir()

    def verificar(self):
        """Chamar cerca de duas vezes por segundo."""
        if self.parada:
            # Desistiu de reiniciar sozinho: volta quando o usuário salvar uma correção.
            if self.versao_dos_arquivos() != self.versao:
                self.reiniciar()
            return
        sessao = self.sessao
        sessao.erros.ler()
        self.erros = list(sessao.erros.erros)
        situacao = sessao.situacao()
        if situacao in ("abrindo", "viva"):
            self.mensagem = "Abrindo a prévia…" if situacao == "abrindo" else ""
            if situacao == "viva" and time.monotonic() - sessao.inicio > self.SAUDAVEL:
                self.tentativas = 0
            return
        motivo = "travou" if situacao == "travada" else "parou"
        self.historico.append((time.monotonic(), motivo))
        # Sem nunca ter carregado, reiniciar só repetiria o mesmo erro.
        if self.tentativas >= self.LIMITE or (self.erros and not sessao.erros.carregou):
            sessao.encerrar()
            self.sessao, self.parada = None, True
            self.mensagem = f"A prévia {motivo}. Corrija e salve o arquivo, ou clique em Reiniciar."
            return
        self.tentativas += 1
        self.reiniciar(manual=False)
        self.mensagem = f"A prévia {motivo}. Reiniciando ({self.tentativas} de {self.LIMITE})…"

    def ler_quadro(self):
        return self.sessao.leitor.ler() if self.sessao else None

    def enviar(self, comando):
        if self.sessao:
            self.sessao.enviar(comando)

    def encerrar(self):
        if self.sessao:
            self.sessao.encerrar()
            self.sessao = None
        shutil.rmtree(self.pasta, ignore_errors=True)
        os.close(self.trava)
