import QtQuick
import QtQuick.Window
import QtMultimedia

Window {
    // janela.py entrega os quadros aqui.
    property alias tela: video.videoSink

    width: 1280
    height: 780
    visible: true
    title: "Hyprsketch: prévia isolada"

    Connections {
        target: estado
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
            height: 36
            color: "#313244"

            Text {
                anchors.centerIn: parent
                color: "#cdd6f4"
                font.pixelSize: 14
                text: estado.texto
            }
        }

        VideoOutput {
            id: video

            anchors.top: topo.bottom
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.margins: 12
        }
    }
}
