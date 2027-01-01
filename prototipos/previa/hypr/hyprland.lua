-- Configuração do Hyprland isolado. Não usa nada de ~/.config.
-- Só existe dentro do bwrap montado por isolado.sh.

hl.monitor({
    output   = "",
    mode     = "preferred",
    position = "0x0",
    scale    = 1,
})

hl.config({
    xwayland = { enabled = false },
    ecosystem = {
        no_update_news  = true,
        no_donation_nag = true,
    },
    misc = {
        disable_hyprland_logo             = true,
        disable_splash_rendering          = true,
        disable_hyprland_guiutils_check   = true,
        disable_watchdog_warning          = true,
    },
})

hl.on("hyprland.start", function ()
    -- O Fedora desliga os console.log do QML por padrão; a regra religa.
    hl.exec_cmd("qs --no-color --log-times --log-rules qml.debug=true -p /previa/shell/shell.qml > /saida/shell.log 2>&1")
    if os.getenv("PREVIA_TESTE") == "1" then
        hl.exec_cmd("bash /previa/teste-interno.sh > /saida/teste.log 2>&1")
    end
end)
