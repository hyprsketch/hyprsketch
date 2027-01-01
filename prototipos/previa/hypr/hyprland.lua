-- Configuração do Hyprland isolado. Não usa nada de ~/.config.
-- Só existe dentro do bwrap montado por isolado.sh.

hl.monitor({
    output   = "",
    mode     = os.getenv("PREVIA_MODO") or "preferred",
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
    hl.exec_cmd("bash /previa/inicio.sh > /saida/inicio.log 2>&1")
end)
