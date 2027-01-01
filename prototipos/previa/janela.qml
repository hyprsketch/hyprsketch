import QtQuick
import QtQuick.Window
import QtMultimedia

Window {
    id: janela

    // janela.py entrega os quadros aqui.
    property alias tela: video.videoSink
    // Área da imagem; os testes usam para saber onde clicar.
    property Item area: areaMouse

    width: 1280
    height: 820
    visible: true
    title: "Hyprsketch: prévia isolada"

    Connections {
        target: editor
        function onFotografar(caminho) {
            fundo.grabToImage(foto => {
                if (!foto.saveToFile(caminho))
                    console.warn("não consegui salvar", caminho);
                Qt.quit();
            });
        }
    }

    Rectangle {
        id: fundo

        anchors.fill: parent
        color: "#181825"

        Rectangle {
            id: topo

            width: parent.width
            height: 40
            color: "#313244"

            Text {
                anchors.centerIn: parent
                color: "#cdd6f4"
                font.pixelSize: 14
                textFormat: Text.PlainText
                text: editor.texto
            }

            Rectangle {
                anchors.right: parent.right
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                width: 90
                height: 28
                radius: 6
                color: areaReiniciar.pressed ? "#45475a" : "#585b70"

                Text {
                    anchors.centerIn: parent
                    color: "white"
                    text: "Reiniciar"
                }

                MouseArea {
                    id: areaReiniciar

                    anchors.fill: parent
                    onClicked: editor.reiniciar()
                }
            }
        }

        VideoOutput {
            id: video

            anchors.top: topo.bottom
            anchors.bottom: faixaErro.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.margins: 12

            MouseArea {
                id: areaMouse

                readonly property var codigos: ({ [Qt.LeftButton]: 272, [Qt.RightButton]: 273, [Qt.MiddleButton]: 274 })

                // Converte o ponto da imagem na janela para pixels da saída virtual.
                function enviarPosicao(mouse) {
                    const r = video.sourceRect;
                    if (r.width <= 0 || width <= 0)
                        return;
                    const px = Math.floor(mouse.x * r.width / width);
                    const py = Math.floor(mouse.y * r.height / height);
                    editor.mover(Math.max(0, Math.min(r.width - 1, px)), Math.max(0, Math.min(r.height - 1, py)));
                }

                x: video.contentRect.x
                y: video.contentRect.y
                width: video.contentRect.width
                height: video.contentRect.height
                hoverEnabled: true
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                onPositionChanged: mouse => enviarPosicao(mouse)
                onPressed: mouse => { enviarPosicao(mouse); editor.botao(codigos[mouse.button], true); }
                onReleased: mouse => { enviarPosicao(mouse); editor.botao(codigos[mouse.button], false); }
                onWheel: roda => editor.rolar(Math.round(-roda.angleDelta.y / 8))
            }
        }

        Rectangle {
            id: faixaErro

            anchors.bottom: parent.bottom
            width: parent.width
            height: editor.erro ? textoErro.implicitHeight + 20 : 0
            clip: true
            color: "#f38ba8"

            Text {
                id: textoErro

                anchors.fill: parent
                anchors.margins: 10
                color: "#11111b"
                font.pixelSize: 14
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                maximumLineCount: 8
                text: editor.erro
            }
        }
    }
}
