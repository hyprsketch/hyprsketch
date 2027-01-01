#!/usr/bin/env python3
"""Testes das etapas 5 e 6, com a janela aberta.

Uso: ./testar-etapas56.py recarga | falhas | ponteiro | sobras | medir [SEGUNDOS]
Trabalha em uma cópia do shell; não altera os arquivos do projeto.
Só derruba processos descendentes da prévia que ele mesmo abriu.
"""
import os
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent, QPointF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QMouseEvent
from PySide6.QtQuick import QQuickItem  # noqa: F401  (registra o tipo para ler a propriedade area)

import previa
from janela import Editor

ORIGINAL = (previa.AQUI / "shell/shell.qml").read_text()
COR = "#1e1e2e"
LACO = "    Component.onCompleted: { while (true) {} }\n}\n"
falhas = 0


def conferir(nome, certo, detalhe=""):
    global falhas
    falhas += not certo
    print(f"{'ok    ' if certo else 'FALHOU'} {nome}  {detalhe}", flush=True)


def processos():
    tabela = {}
    for pasta in Path("/proc").glob("[0-9]*"):
        try:
            campos = (pasta / "stat").read_text().rsplit(")", 1)[1].split()
            argumentos = (pasta / "cmdline").read_bytes().split(b"\0")
            tabela[int(pasta.name)] = (int(campos[1]), [a.decode("utf-8", "replace") for a in argumentos if a])
        except (OSError, IndexError):
            pass
    return tabela


def descendentes(raiz):
    tabela, achados = processos(), {raiz}
    while True:
        novos = {pid for pid, (pai, _) in tabela.items() if pai in achados} - achados
        if not novos:
            return {pid: tabela[pid][1] for pid in achados if pid in tabela}
        achados |= novos


def do_desktop():
    """Hyprland e Quickshell fora de qualquer isolamento, com a hora em que começaram."""
    achados = {}
    for pid, (_, args) in processos().items():
        try:
            if (args and Path(args[0]).name in ("Hyprland", "qs", "quickshell")
                    and os.readlink(f"/proc/{pid}/ns/pid") == os.readlink("/proc/self/ns/pid")):
                achados[pid] = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
        except OSError:
            pass
    return achados


class Roteiro:
    """Executa um gerador dentro do laço do Qt. Cada yield é (condição, prazo)."""

    def __init__(self, passos, shell_texto=ORIGINAL):
        self.pasta = Path(tempfile.mkdtemp(prefix="hyprsketch-teste."))
        self.arquivo = self.pasta / "shell.qml"
        self.arquivo.write_text(shell_texto)
        self.app = QGuiApplication(sys.argv[:1])
        self.editor = Editor(self.pasta, "shm")
        self.imagem = None
        self.maior_pausa, self.ultimo = 0.0, time.monotonic()
        self.editor.ao_quadro = lambda imagem: setattr(self, "imagem", imagem)
        self.passos = passos(self)
        self.espera = (lambda: True, 0)
        self.limite = 0.0
        self.timer = QTimer(interval=2)
        self.timer.timeout.connect(self.tique)
        self.timer.start()
        try:
            self.app.exec()
        finally:
            self.timer.stop()
            self.editor.encerrar()
            shutil.rmtree(self.pasta)

    def tique(self):
        agora = time.monotonic()
        self.maior_pausa = max(self.maior_pausa, agora - self.ultimo)
        self.ultimo = agora
        certo = self.espera[0]()
        if certo or agora > self.limite:
            try:
                self.espera = self.passos.send(None if self.limite == 0 else certo)
                self.limite = time.monotonic() + self.espera[1]
            except StopIteration:
                self.app.quit()
            except BaseException as erro:
                conferir("roteiro", False, repr(erro))
                self.app.quit()

    def cor(self):
        return self.imagem.pixelColor(1900, 24).name() if self.imagem else ""

    def zerar_pausa(self):
        self.maior_pausa, self.ultimo = 0.0, time.monotonic()

    def salvar(self, texto, atomico=False):
        if atomico:
            novo = self.pasta / "shell.qml.novo"
            novo.write_text(texto)
            novo.replace(self.arquivo)
        else:
            self.arquivo.write_text(texto)

    def derrubar(self, teste):
        for pid, args in descendentes(self.editor.supervisor.sessao.processo.pid).items():
            if args and teste(args):
                os.kill(pid, signal.SIGKILL)
                return True
        return False


def recarga(r):
    conferir("prévia abriu", (yield lambda: r.cor() == COR, 15))
    yield lambda: False, 2
    tempos = []
    for n in range(10):
        cor = f"#{20 + n * 20:02x}40{200 - n * 15:02x}"
        inicio = time.monotonic()
        r.salvar(ORIGINAL.replace(COR, cor), atomico=n % 2 == 1)
        if (yield lambda: r.cor() == cor, 5):
            tempos.append(time.monotonic() - inicio)
        yield lambda: False, 0.7
    conferir("10 recargas", len(tempos) == 10, f"{len(tempos)} de 10")
    if tempos:
        ms = [round(t * 1000) for t in tempos]
        conferir("mediana abaixo de 1 s", statistics.median(ms) < 1000,
                 f"mediana {statistics.median(ms):.0f} ms, pior {max(ms)} ms, todas {ms}")
    boa = r.cor()
    sessao = r.editor.supervisor.numero
    r.salvar(ORIGINAL.replace(COR, "#ff0000") + "}}\n")
    conferir("erro de sintaxe aparece na janela", (yield lambda: "Syntax error" in r.editor.erro, 5),
             r.editor.erro.replace("\n", " | "))
    yield lambda: False, 2
    conferir("última imagem boa continua", r.cor() == boa and r.editor.supervisor.numero == sessao, r.cor())
    r.salvar(ORIGINAL)
    conferir("corrigir limpa o erro", (yield lambda: r.cor() == COR and not r.editor.erro, 5))


def falhas_previa(r):
    desktop = do_desktop()
    sup = r.editor.supervisor
    conferir("prévia abriu", (yield lambda: r.cor() == COR and not sup.mensagem, 15))
    alvos = (("shell", lambda a: "/shell/shell.qml" in a and Path(a[0]).name == "qs"),
             ("Hyprland isolado", lambda a: a[0] == "Hyprland"))
    for nome, teste in alvos:
        numero, r.imagem = sup.numero, None
        r.zerar_pausa()
        inicio = time.monotonic()
        conferir(f"derrubar {nome}", r.derrubar(teste))
        voltou = yield lambda: sup.numero > numero and r.cor() == COR, 15
        conferir(f"  prévia reinicia sozinha após queda do {nome}", voltou,
                 f"{time.monotonic() - inicio:.1f} s; maior pausa do editor {r.maior_pausa * 1000:.0f} ms")
        yield lambda: not sup.mensagem, 5

    numero, antes = sup.numero, len(sup.historico)
    r.zerar_pausa()
    inicio = time.monotonic()
    r.salvar(ORIGINAL.rstrip()[:-1] + LACO)
    percebeu = yield lambda: len(sup.historico) > antes, 15
    conferir("laço infinito percebido", percebeu and sup.historico[-1][1] == "travou",
             f"em {time.monotonic() - inicio:.1f} s")
    conferir("  desiste após os reinícios automáticos", (yield lambda: sup.parada, 50), sup.mensagem)
    conferir("  editor respondeu o tempo todo", r.maior_pausa < 0.5, f"maior pausa {r.maior_pausa * 1000:.0f} ms")
    r.imagem = None
    inicio = time.monotonic()
    r.salvar(ORIGINAL)
    conferir("  salvar a correção reinicia", (yield lambda: r.cor() == COR, 15), f"{time.monotonic() - inicio:.1f} s")
    yield lambda: not sup.mensagem, 5
    numero, r.imagem = sup.numero, None
    r.editor.reiniciar()
    conferir("botão Reiniciar", (yield lambda: sup.numero > numero and r.cor() == COR, 15))
    conferir("desktop intacto", len(desktop) >= 1 and do_desktop() == desktop, f"processos {sorted(desktop)}")


ALVO = """import QtQuick
import Quickshell
import Quickshell.Wayland
ShellRoot {
    PanelWindow {
        anchors { top: true; bottom: true; left: true; right: true }
        exclusionMode: ExclusionMode.Ignore
        color: "#1e1e2e"
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onPressed: m => console.log("APERTOU", Math.floor(m.x), Math.floor(m.y), m.button)
            onReleased: m => console.log("SOLTOU", Math.floor(m.x), Math.floor(m.y))
            onWheel: w => console.log("RODA", w.angleDelta.y)
        }
    }
}
"""


def ponteiro(r):
    sup = r.editor.supervisor
    conferir("prévia abriu", (yield lambda: r.cor() == COR and not sup.mensagem, 15))
    log = lambda: (sup.sessao.pasta / "shell.log").read_text()
    conferir("ponteiro preso à saída PREVIA", "mouse preso a PREVIA, 1920x1080" in
             (sup.sessao.pasta / "ponteiro.log").read_text(), (sup.sessao.pasta / "ponteiro.log").read_text().strip())
    area, janela = r.editor.janela.property("area"), r.editor.janela

    def evento(tipo, x, y, botao, botoes):
        # Evento do Qt entregue só a esta janela; o mouse do desktop não se mexe.
        cena = area.mapToScene(QPointF((x + 0.5) * area.width() / 1920, (y + 0.5) * area.height() / 1080))
        QCoreApplication.postEvent(janela, QMouseEvent(tipo, cena, janela.mapToGlobal(cena), botao, botoes,
                                                       Qt.KeyboardModifier.NoModifier))

    pior, certos, perdidos = 0, 0, []
    pontos = [(0, 0), (1919, 0), (0, 1079), (1919, 1079), (960, 540), (385, 24), (1500, 900)]
    for x, y in pontos:
        antes = log().count("SOLTOU")
        evento(QEvent.Type.MouseMove, x, y, Qt.MouseButton.NoButton, Qt.MouseButton.NoButton)
        evento(QEvent.Type.MouseButtonPress, x, y, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton)
        evento(QEvent.Type.MouseButtonRelease, x, y, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton)
        if (yield lambda: log().count("SOLTOU") > antes, 2):
            linha = [l for l in log().splitlines() if "APERTOU" in l][-1].split("APERTOU")[1].split()
            erro = max(abs(int(linha[0]) - x), abs(int(linha[1]) - y))
            pior, certos = max(pior, erro), certos + 1
        else:
            perdidos.append((x, y))
    conferir("cliques chegam ao shell", certos == len(pontos), f"{certos} de {len(pontos)}, perdidos {perdidos}")
    conferir("no ponto certo", certos and pior <= 2, f"maior desvio {pior} px")
    r.editor.rolar(15)
    conferir("rolagem chega", (yield lambda: "RODA" in log(), 2))
    r.salvar(ORIGINAL)
    yield lambda: False, 1.5
    for n in (1, 2, 3):
        evento(QEvent.Type.MouseMove, 385, 24, Qt.MouseButton.NoButton, Qt.MouseButton.NoButton)
        evento(QEvent.Type.MouseButtonPress, 385, 24, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton)
        evento(QEvent.Type.MouseButtonRelease, 385, 24, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton)
        yield lambda: f"CLIQUE {n}" in log(), 2
    conferir("botão do shell de teste conta 3 cliques", "CLIQUE 3" in log())


def sobras():
    with tempfile.TemporaryDirectory(prefix="hyprsketch-teste.") as base:
        base = Path(base)
        tempfile.tempdir = str(base)
        # Queda de verdade: um processo cria a pasta e morre sem limpar.
        codigo = "import os,previa; p,t=previa.criar_pasta(); (p/'sessao-1').mkdir(); (p/'sessao-1'/'quadros.shm').touch(); print(p, flush=True); os.kill(os.getpid(), 9)"
        ambiente = {**os.environ, "TMPDIR": str(base), "PYTHONPATH": str(previa.AQUI)}
        saida = subprocess.run([sys.executable, "-c", codigo], env=ambiente, capture_output=True, text=True)
        morta = Path(saida.stdout.strip())
        em_uso, trava = previa.criar_pasta()
        vivo = subprocess.Popen([sys.executable, "-c", "import previa; p,t=previa.criar_pasta(); print(p, flush=True); input()"],
                                env=ambiente, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        outro = Path(vivo.stdout.readline().strip())
        sem_marca = base / "hyprsketch-janela.semmarca"; sem_marca.mkdir(); (sem_marca / "x").touch()
        marca_falsa = base / "hyprsketch-janela.falsa"; marca_falsa.mkdir(); (marca_falsa / "dono").write_text("outro programa\n")
        fora = base / "importante"; fora.mkdir(); (fora / "dono").write_bytes(previa.ASSINATURA); (fora / "dado").touch()
        link = base / "hyprsketch-janela.link"; link.symlink_to(fora)
        # Link dentro de uma sobra: apaga o link, nunca o destino.
        (morta / "atalho").symlink_to(fora)
        alheia = base / "outra-coisa"; alheia.mkdir()
        conferir("sobra existe antes", morta.is_dir())
        apagadas = previa.limpar_sobras()
        conferir("apaga só a sobra da queda", apagadas == [morta.name] and not morta.exists(), str(apagadas))
        conferir("preserva as em uso", em_uso.is_dir() and outro.is_dir())
        conferir("preserva sem marca, com marca alheia, link e outras pastas",
                 (sem_marca / "x").exists() and marca_falsa.is_dir() and link.is_symlink()
                 and (fora / "dado").exists() and alheia.is_dir())
        vivo.communicate("\n")
        os.close(trava)
        tempfile.tempdir = None


def amostra(pids):
    """Memória (PSS, sem contar duas vezes o que é dividido), CPU e GPU de um grupo."""
    pss = cpu = 0
    gpu, vram = {}, {}
    for pid in pids:
        pasta = Path("/proc") / str(pid)
        try:
            for linha in (pasta / "smaps_rollup").read_text().splitlines():
                if linha.startswith("Pss:"):
                    pss += int(linha.split()[1])
            campos = (pasta / "stat").read_text().rsplit(")", 1)[1].split()
            # Inclui filhos já encerrados, como as consultas do vigia.
            cpu += sum(map(int, campos[11:15]))
            for fd in (pasta / "fdinfo").iterdir():
                texto = fd.read_text()
                if "drm-client-id" not in texto:
                    continue
                dados = dict(l.split(":", 1) for l in texto.splitlines() if ":" in l)
                cliente = dados["drm-client-id"].strip()
                gpu[cliente] = sum(int(v.split()[0]) for c, v in dados.items() if c.startswith("drm-engine-") and v.strip().endswith("ns"))
                vram[cliente] = int(dados.get("drm-memory-vram", "0").split()[0])
        except (OSError, ValueError, KeyError):
            pass
    return pss / 1024, cpu / os.sysconf("SC_CLK_TCK"), sum(gpu.values()) / 1e9, sum(vram.values()) / 1024


def medir(segundos):
    def passos(r):
        conferir("prévia abriu", (yield lambda: r.cor() == COR and not r.editor.supervisor.mensagem, 15))
        yield lambda: False, 5
        series = []
        fim = time.monotonic() + segundos
        r.zerar_pausa()
        while True:
            filhos = descendentes(r.editor.supervisor.sessao.processo.pid)
            series.append((time.monotonic(), amostra([os.getpid()]), amostra(filhos)))
            if time.monotonic() >= fim:
                break
            yield lambda: False, 5
        duracao = series[-1][0] - series[0][0]
        print(f"duração {duracao:.0f} s, {len(series)} amostras, maior pausa do editor {r.maior_pausa * 1000:.0f} ms")
        for indice, nome in ((1, "editor"), (2, "isolamento")):
            pss = [s[indice][0] for s in series]
            vram = [s[indice][3] for s in series]
            um = max(1, len(pss) // 5)
            cpu, gpu = (100 * (series[-1][indice][i] - series[0][indice][i]) / duracao for i in (1, 2))
            inicio, final = statistics.mean(pss[:um]), statistics.mean(pss[-um:])
            print(f"{nome}: CPU {cpu:.1f}% de um núcleo, GPU {gpu:.1f}%, memória {inicio:.0f} -> {final:.0f} MB "
                  f"(pico {max(pss):.0f}), VRAM {vram[0]:.0f} -> {vram[-1]:.0f} MB")
            print("  memória a cada ~30 s:", [round(v) for v in pss[::6]])
        taxas = r.editor.taxas[5:]
        print(f"quadros novos/s: mediana {statistics.median(taxas)}, menor {min(taxas)}; "
              f"desenhados/s: mediana {statistics.median(r.editor.desenhos[5:])}, menor {min(r.editor.desenhos[5:])}")
        conferir("nenhum reinício durante a medição", r.editor.supervisor.numero == 1)
    return passos


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else ""
    subprocess.run([previa.AQUI / "construir.sh"], check=True)
    if modo == "recarga":
        Roteiro(recarga)
    elif modo == "falhas":
        Roteiro(falhas_previa)
    elif modo == "ponteiro":
        Roteiro(ponteiro, ALVO)
    elif modo == "sobras":
        sobras()
    elif modo == "medir":
        Roteiro(medir(int(sys.argv[2]) if len(sys.argv) > 2 else 300))
    else:
        sys.exit(__doc__)
    sys.exit(1 if falhas else 0)
