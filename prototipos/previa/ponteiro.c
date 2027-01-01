// Mouse virtual permanente do Hyprland isolado. Roda DENTRO do isolamento.
// Uso: ponteiro NOME_DA_SAIDA < comandos
//   m X Y   move para o ponto X,Y da saída, em pixels
//   b C E   botão C (código do kernel, 272 = esquerdo), E = 1 aperta, 0 solta
//   r V     rolagem vertical
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <wayland-client.h>
#include "wlr-virtual-pointer-unstable-v1-client-protocol.h"

enum { MAXIMO = 8 };
static struct { struct wl_output *objeto; char nome[64]; int largura, altura; } saidas[MAXIMO];
static int quantas;
static struct zwlr_virtual_pointer_manager_v1 *gerente;
static struct wl_seat *assento;

static void ao_geometry(void *d, struct wl_output *o, int32_t x, int32_t y, int32_t l, int32_t a,
                        int32_t s, const char *f, const char *m, int32_t t) {
    (void)d; (void)o; (void)x; (void)y; (void)l; (void)a; (void)s; (void)f; (void)m; (void)t;
}
static void ao_mode(void *d, struct wl_output *o, uint32_t f, int32_t l, int32_t a, int32_t r) {
    (void)o; (void)r;
    intptr_t i = (intptr_t)d;
    if (f & WL_OUTPUT_MODE_CURRENT) { saidas[i].largura = l; saidas[i].altura = a; }
}
static void ao_done(void *d, struct wl_output *o) { (void)d; (void)o; }
static void ao_scale(void *d, struct wl_output *o, int32_t e) { (void)d; (void)o; (void)e; }
static void ao_name(void *d, struct wl_output *o, const char *nome) {
    (void)o;
    snprintf(saidas[(intptr_t)d].nome, sizeof saidas[0].nome, "%s", nome);
}
static void ao_description(void *d, struct wl_output *o, const char *t) { (void)d; (void)o; (void)t; }
static const struct wl_output_listener ouvinte_saida = {
    .geometry = ao_geometry, .mode = ao_mode, .done = ao_done,
    .scale = ao_scale, .name = ao_name, .description = ao_description,
};

static void ao_global(void *d, struct wl_registry *r, uint32_t nome, const char *tipo, uint32_t versao) {
    (void)d;
    if (!strcmp(tipo, wl_output_interface.name) && versao >= 4 && quantas < MAXIMO) {
        saidas[quantas].objeto = wl_registry_bind(r, nome, &wl_output_interface, 4);
        wl_output_add_listener(saidas[quantas].objeto, &ouvinte_saida, (void *)(intptr_t)quantas);
        quantas++;
    } else if (!strcmp(tipo, wl_seat_interface.name) && !assento)
        assento = wl_registry_bind(r, nome, &wl_seat_interface, 1);
    else if (!strcmp(tipo, zwlr_virtual_pointer_manager_v1_interface.name) && versao >= 2)
        gerente = wl_registry_bind(r, nome, &zwlr_virtual_pointer_manager_v1_interface, 2);
}
static void ao_global_remove(void *d, struct wl_registry *r, uint32_t n) { (void)d; (void)r; (void)n; }
static const struct wl_registry_listener ouvinte_registro = {ao_global, ao_global_remove};

static uint32_t agora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint32_t)(t.tv_sec * 1000 + t.tv_nsec / 1000000);
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "uso: ponteiro SAIDA < comandos\n"); return 2; }
    struct wl_display *tela = wl_display_connect(NULL);
    if (!tela) { perror("wayland"); return 1; }
    wl_registry_add_listener(wl_display_get_registry(tela), &ouvinte_registro, NULL);
    if (wl_display_roundtrip(tela) < 0 || wl_display_roundtrip(tela) < 0 || !gerente || !assento) {
        fprintf(stderr, "falta o protocolo de ponteiro virtual\n");
        return 1;
    }
    int alvo = -1;
    for (int i = 0; i < quantas; i++)
        if (!strcmp(saidas[i].nome, argv[1])) alvo = i;
    if (alvo < 0 || saidas[alvo].largura <= 0) { fprintf(stderr, "não achei a saída %s\n", argv[1]); return 1; }
    uint32_t largura = (uint32_t)saidas[alvo].largura, altura = (uint32_t)saidas[alvo].altura;
    // Preso a uma saída: as coordenadas absolutas valem só dentro dela.
    struct zwlr_virtual_pointer_v1 *mouse = zwlr_virtual_pointer_manager_v1_create_virtual_pointer_with_output(
        gerente, assento, saidas[alvo].objeto);
    fprintf(stderr, "mouse preso a %s, %ux%u, entre %d saída(s)\n", argv[1], largura, altura, quantas);

    // O Hyprland só anuncia o mouse aos programas no primeiro evento. Sem este
    // movimento inicial, o primeiro clique chegaria ao shell fora de posição.
    zwlr_virtual_pointer_v1_motion_absolute(mouse, agora(), largura / 2, altura / 2, largura, altura);
    zwlr_virtual_pointer_v1_frame(mouse);
    if (wl_display_roundtrip(tela) < 0) return 0;

    char linha[64];
    while (fgets(linha, sizeof linha, stdin)) {
        unsigned a, b;
        int v;
        if (sscanf(linha, "m %u %u", &a, &b) == 2 && a < largura && b < altura)
            zwlr_virtual_pointer_v1_motion_absolute(mouse, agora(), a, b, largura, altura);
        else if (sscanf(linha, "b %u %u", &a, &b) == 2 && b < 2)
            zwlr_virtual_pointer_v1_button(mouse, agora(), a, b);
        else if (sscanf(linha, "r %d", &v) == 1) {
            zwlr_virtual_pointer_v1_axis_source(mouse, WL_POINTER_AXIS_SOURCE_WHEEL);
            zwlr_virtual_pointer_v1_axis(mouse, agora(), WL_POINTER_AXIS_VERTICAL_SCROLL, wl_fixed_from_int(v));
        } else continue;
        zwlr_virtual_pointer_v1_frame(mouse);
        if (wl_display_roundtrip(tela) < 0) return 0;  // o compositor fechou
    }
    return 0;
}
