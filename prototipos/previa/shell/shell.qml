// Shell de teste da prévia isolada. Descartável.
// Os console.log permitem conferir pelo log se cliques e notificações chegaram.
import QtQuick
import Quickshell
import Quickshell.Services.Notifications

ShellRoot {
    id: root

    property string ultimaNotificacao: "nenhuma notificação"

    SystemClock {
        id: relogio
        precision: SystemClock.Seconds
    }

    NotificationServer {
        onNotification: notification => {
            root.ultimaNotificacao = notification.summary + ": " + notification.body;
            console.log("NOTIFICACAO", root.ultimaNotificacao);
        }
    }

    PanelWindow {
        id: barra

        anchors {
            top: true
            left: true
            right: true
        }
        implicitHeight: 48
        color: "#1e1e2e"

        Row {
            anchors.fill: parent
            anchors.leftMargin: 12
            spacing: 16

            Text {
                anchors.verticalCenter: parent.verticalCenter
                color: "white"
                font.pixelSize: 18
                text: Qt.formatDateTime(relogio.date, "HH:mm:ss")
            }

            // Animação contínua: o quadrado vai e volta sem parar.
            Rectangle {
                id: trilho

                anchors.verticalCenter: parent.verticalCenter
                width: 200
                height: 24
                radius: 4
                color: "#313244"

                Rectangle {
                    width: 24
                    height: 24
                    radius: 4
                    color: "#a6e3a1"

                    SequentialAnimation on x {
                        loops: Animation.Infinite

                        NumberAnimation {
                            from: 0
                            to: trilho.width - 24
                            duration: 1000
                        }
                        NumberAnimation {
                            from: trilho.width - 24
                            to: 0
                            duration: 1000
                        }
                    }
                }
            }

            Rectangle {
                id: botao

                property int cliques: 0

                anchors.verticalCenter: parent.verticalCenter
                width: 140
                height: 32
                radius: 6
                color: mouse.containsMouse ? "#f38ba8" : "#585b70"

                Text {
                    anchors.centerIn: parent
                    color: "white"
                    text: "Cliques: " + botao.cliques
                }

                MouseArea {
                    id: mouse

                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: {
                        botao.cliques += 1;
                        console.log("CLIQUE", botao.cliques);
                    }
                }
            }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                color: "#cdd6f4"
                textFormat: Text.PlainText
                text: root.ultimaNotificacao
            }
        }
    }
}
