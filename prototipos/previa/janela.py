#!/usr/bin/env python3
"""Mostra o Hyprland isolado dentro de uma janela Qt Quick.

Uso: ./janela.py [--shell PASTA] [--captura shm|grim] [--print ARQUIVO.png] [--segundos N]

Os quadros vão para um VideoOutput. Assim nenhum código Python roda na thread de
desenho do Qt: um QQuickItem com updatePaintNode em Python travou e perdeu texturas.
"""
import argparse
import os
import signal
import subprocess
import sys
import time

from PySide6.QtCore import QObject, Property, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtMultimedia import QVideoFrame
from PySide6.QtQml import QQmlApplicationEngine

from previa import AQUI, Supervisor


class Editor(QObject):
    mudou = Signal()
    fotografar = Signal(str)

    def __init__(self, shell, captura):
        super().__init__()
        self._texto, self._erro = "Abrindo a prévia…", ""
        self.captura = captura
        self.quadros = self.desenhados = self.total = 0
        self.taxas, self.desenhos = [], []
        self.desde = time.monotonic()
        self.ao_quadro = None  # usado pelos testes
        self.supervisor = Supervisor(shell, captura)

        self.motor = QQmlApplicationEngine()
        self.motor.rootContext().setContextProperty("editor", self)
        self.motor.load(QUrl.fromLocalFile(str(AQUI / "janela.qml")))
        if not self.motor.rootObjects():
            self.supervisor.encerrar()
            raise SystemExit("não consegui abrir janela.qml")
        self.janela = self.motor.rootObjects()[0]
        self.janela.frameSwapped.connect(self.contar_desenho, Qt.ConnectionType.QueuedConnection)
        self.tela = self.janela.property("tela")

        self.timers = []
        for intervalo, acao in ((4, self.ler), (500, self.verificar), (1000, self.medir)):
            timer = QTimer(self, interval=intervalo)
            timer.timeout.connect(acao)
            timer.start()
            self.timers.append(timer)

    @Property(str, notify=mudou)
    def texto(self):
        return self._texto

    @Property(str, notify=mudou)
    def erro(self):
        return self._erro

    @Slot()
    def contar_desenho(self):
        self.desenhados += 1

    @Slot()
    def reiniciar(self):
        self.supervisor.reiniciar()
        self.verificar()

    # Mouse: coordenadas já em pixels da saída virtual.
    @Slot(int, int)
    def mover(self, x, y):
        self.supervisor.enviar(f"m {x} {y}")

    @Slot(int, bool)
    def botao(self, codigo, apertado):
        self.supervisor.enviar(f"b {codigo} {int(apertado)}")

    @Slot(int)
    def rolar(self, valor):
        self.supervisor.enviar(f"r {valor}")

    def ler(self):
        imagem = self.supervisor.ler_quadro()
        if imagem is not None:
            self.tela.setVideoFrame(QVideoFrame(imagem))
            self.quadros += 1
            self.total += 1
            if self.ao_quadro:
                self.ao_quadro(imagem)

    def verificar(self):
        self.supervisor.verificar()
        texto = self.supervisor.mensagem or self._texto_taxa()
        erro = "\n".join(self.supervisor.erros)
        if (texto, erro) != (self._texto, self._erro):
            self._texto, self._erro = texto, erro
            self.mudou.emit()

    def _texto_taxa(self):
        taxa = self.taxas[-1] if self.taxas else 0
        return f"Captura: {self.captura}   {taxa} quadros novos por segundo"

    def medir(self):
        agora = time.monotonic()
        passou = agora - self.desde
        if self.total:
            self.taxas.append(round(self.quadros / passou))
            self.desenhos.append(round(self.desenhados / passou))
        self.quadros = self.desenhados = 0
        self.desde = agora

    def encerrar(self):
        for timer in self.timers:
            timer.stop()
        self.supervisor.encerrar()
        self.tela = self.janela = None
        self.motor.deleteLater()


def main():
    opcoes = argparse.ArgumentParser(description="Prévia isolada em uma janela Qt Quick")
    opcoes.add_argument("--shell", default=AQUI / "shell", help="pasta com o shell.qml")
    opcoes.add_argument("--captura", choices=("shm", "grim"), default="shm")
    opcoes.add_argument("--print", dest="foto", help="salva um print desta janela antes de sair")
    opcoes.add_argument("--segundos", type=float, help="fecha sozinha depois deste tempo")
    args = opcoes.parse_args()

    subprocess.run([AQUI / "construir.sh"], check=True)
    app = QGuiApplication(sys.argv[:1])
    # O sinal só é tratado quando o Python roda; o timer de leitura garante isso.
    for sinal in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sinal, lambda *_: app.quit())

    editor = Editor(args.shell, args.captura)
    try:
        if editor.supervisor.limpas:
            print("sobras apagadas:", *editor.supervisor.limpas)

        def encerrar():
            # O print é feito no QML, de forma assíncrona. QQuickWindow.grabWindow()
            # trava: segura a trava do Python enquanto espera a thread de desenho.
            if args.foto:
                editor.fotografar.emit(os.path.abspath(args.foto))
            else:
                app.quit()

        if args.segundos:
            QTimer.singleShot(int(args.segundos * 1000), encerrar)
        codigo = app.exec()
        print(f"captura={args.captura} quadros={editor.total} novos/s={editor.taxas} desenhados/s={editor.desenhos}")
        return codigo
    finally:
        editor.encerrar()


if __name__ == "__main__":
    sys.exit(main())
