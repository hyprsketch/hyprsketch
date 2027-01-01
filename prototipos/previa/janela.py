#!/usr/bin/env python3
"""Etapa 4: mostra o Hyprland isolado dentro de uma janela Qt Quick.

Uso: ./janela.py [--captura shm|grim] [--print ARQUIVO.png] [--segundos N]

Tudo que vem do isolamento é tratado como não confiável: a memória é lida por
cópia (um mmap derrubaria o editor se o arquivo fosse encurtado lá dentro), e
tamanho e formato são conferidos antes do uso.

Os quadros vão para um VideoOutput. Assim nenhum código Python roda na thread de
desenho do Qt: um QQuickItem com updatePaintNode em Python travou e perdeu texturas.
"""
import argparse
import os
import signal
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QObject, Property, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtMultimedia import QVideoFrame
from PySide6.QtQml import QQmlApplicationEngine

AQUI = Path(__file__).resolve().parent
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


class LeitorShm:
    def __init__(self, pasta):
        # O editor cria e mantém aberto o arquivo; lá dentro só se escreve nele.
        self.fd = os.open(pasta / "quadros.shm", os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
        self.ultima = 0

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


class Estado(QObject):
    mudou = Signal()
    fotografar = Signal(str)

    def __init__(self):
        super().__init__()
        self._texto = "Abrindo a prévia…"
        self.desenhados = 0

    @Property(str, notify=mudou)
    def texto(self):
        return self._texto

    @Slot()
    def contar_desenho(self):
        self.desenhados += 1

    def definir(self, texto):
        self._texto = texto
        self.mudou.emit()


def main():
    opcoes = argparse.ArgumentParser(description="Prévia isolada em uma janela Qt Quick")
    opcoes.add_argument("--captura", choices=("shm", "grim"), default="shm")
    opcoes.add_argument("--print", dest="foto", help="salva um print desta janela antes de sair")
    opcoes.add_argument("--segundos", type=float, help="fecha sozinha depois deste tempo")
    args = opcoes.parse_args()

    if args.captura == "shm":
        subprocess.run([AQUI / "construir.sh"], check=True)

    app = QGuiApplication(sys.argv[:1])
    # O sinal só é tratado quando o Python roda; o timer de leitura garante isso.
    for sinal in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sinal, lambda *_: app.quit())

    with tempfile.TemporaryDirectory(prefix="hyprsketch-janela.") as pasta:
        pasta = Path(pasta)
        leitor = LeitorShm(pasta) if args.captura == "shm" else LeitorGrim(pasta)
        ambiente = {**os.environ, "PREVIA_SAIDA": str(pasta), "PREVIA_CAPTURA": args.captura}
        ambiente.pop("WAYLAND_DISPLAY", None)
        previa = subprocess.Popen([AQUI / "isolado.sh", "--sem-janela"], env=ambiente,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        try:
            motor = QQmlApplicationEngine()
            estado = Estado()
            motor.rootContext().setContextProperty("estado", estado)
            motor.load(QUrl.fromLocalFile(str(AQUI / "janela.qml")))
            if not motor.rootObjects():
                return 1
            janela = motor.rootObjects()[0]
            janela.frameSwapped.connect(estado.contar_desenho, Qt.ConnectionType.QueuedConnection)
            tela = janela.property("tela")
            contagem = {"quadros": 0, "total": 0, "desde": time.monotonic(), "taxas": [], "desenhos": []}

            def ler():
                imagem = leitor.ler()
                if imagem is not None:
                    tela.setVideoFrame(QVideoFrame(imagem))
                    contagem["quadros"] += 1
                    contagem["total"] += 1

            def medir():
                agora = time.monotonic()
                taxa = contagem["quadros"] / (agora - contagem["desde"])
                desenho = estado.desenhados / (agora - contagem["desde"])
                contagem.update(quadros=0, desde=agora)
                estado.desenhados = 0
                if previa.poll() is not None:
                    estado.definir("A prévia parou. O editor continua aberto.")
                elif contagem["total"]:
                    contagem["taxas"].append(round(taxa))
                    contagem["desenhos"].append(round(desenho))
                    estado.definir(f"Captura: {args.captura}   {taxa:.0f} quadros novos por segundo")

            leitura = QTimer(interval=4)
            leitura.timeout.connect(ler)
            leitura.start()
            medicao = QTimer(interval=1000)
            medicao.timeout.connect(medir)
            medicao.start()

            def encerrar():
                # O print é feito no QML, de forma assíncrona. QQuickWindow.grabWindow()
                # trava: segura a trava do Python enquanto espera o updatePaintNode.
                if args.foto:
                    estado.fotografar.emit(os.path.abspath(args.foto))
                else:
                    app.quit()

            if args.segundos:
                QTimer.singleShot(int(args.segundos * 1000), encerrar)
            codigo = app.exec()
            print(f"captura={args.captura} quadros={contagem['total']} novos/s={contagem['taxas']} desenhados/s={contagem['desenhos']}")
            del tela, janela, motor
            return codigo
        finally:
            # Só o processo que esta janela abriu; com ele cai todo o isolamento.
            previa.terminate()
            try:
                previa.wait(5)
            except subprocess.TimeoutExpired:
                previa.kill()
                previa.wait()


if __name__ == "__main__":
    sys.exit(main())
