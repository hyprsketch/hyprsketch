// Captura contínua da saída do Hyprland isolado para um arquivo em memória.
// Roda DENTRO do isolamento. Uso: captura ARQUIVO
//
// O arquivo já existe, criado pelo editor. Formato: cabeçalho de 64 bytes e 3 quadros.
// O compositor escreve direto nos quadros; "sequencia" diz qual é o mais novo:
// quadro = sequencia % 3. Com 3 quadros, o leitor tem tempo de copiar sem rasgo.
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#include <wayland-client.h>
#include "wlr-screencopy-unstable-v1-client-protocol.h"

enum { QUADROS = 3, CABECALHO = 64 };

struct cabecalho {
    char marca[8];
    uint32_t largura, altura, passo, formato;
    _Atomic uint64_t sequencia;
    char sobra[32];
};
_Static_assert(sizeof(struct cabecalho) == CABECALHO, "tamanho do cabeçalho");

static const char *caminho;
static struct wl_shm *shm;
static struct wl_output *saida;
static struct zwlr_screencopy_manager_v1 *gerente;
static struct cabecalho *memoria;
static struct wl_buffer *buffers[QUADROS];
static uint32_t largura, altura, passo, formato;
static uint64_t sequencia;
static int terminou;

static void morrer(const char *motivo) {
    perror(motivo);
    exit(1);
}

static void preparar(void) {
    if (memoria) {
        if (memoria->largura != largura || memoria->altura != altura ||
            memoria->passo != passo || memoria->formato != formato) {
            fprintf(stderr, "o tamanho da saída mudou; não suportado no protótipo\n");
            exit(1);
        }
        return;
    }
    size_t quadro = (size_t)passo * altura, total = CABECALHO + quadro * QUADROS;
    int fd = open(caminho, O_RDWR | O_CLOEXEC);
    if (fd < 0 || ftruncate(fd, (off_t)total) < 0) morrer(caminho);
    memoria = mmap(NULL, total, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (memoria == MAP_FAILED) morrer("mmap");
    struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, (int32_t)total);
    for (int i = 0; i < QUADROS; i++)
        buffers[i] = wl_shm_pool_create_buffer(pool, (int32_t)(CABECALHO + quadro * i),
                                               (int32_t)largura, (int32_t)altura,
                                               (int32_t)passo, formato);
    wl_shm_pool_destroy(pool);
    close(fd);
    memcpy(memoria->marca, "HSKPREV1", 8);
    memoria->largura = largura;
    memoria->altura = altura;
    memoria->passo = passo;
    memoria->formato = formato;
}

static void ao_buffer(void *d, struct zwlr_screencopy_frame_v1 *q, uint32_t f,
                      uint32_t l, uint32_t a, uint32_t p) {
    (void)d; (void)q;
    formato = f; largura = l; altura = a; passo = p;
}
static void ao_buffer_done(void *d, struct zwlr_screencopy_frame_v1 *q) {
    (void)d;
    preparar();
    struct wl_buffer *alvo = buffers[(sequencia + 1) % QUADROS];
    // Depois do primeiro quadro, espera algo mudar na tela: parado não gasta nada.
    if (sequencia) zwlr_screencopy_frame_v1_copy_with_damage(q, alvo);
    else zwlr_screencopy_frame_v1_copy(q, alvo);
}
static void ao_ready(void *d, struct zwlr_screencopy_frame_v1 *q, uint32_t a, uint32_t b, uint32_t c) {
    (void)d; (void)q; (void)a; (void)b; (void)c;
    atomic_store_explicit(&memoria->sequencia, ++sequencia, memory_order_release);
    terminou = 1;
}
static void ao_failed(void *d, struct zwlr_screencopy_frame_v1 *q) {
    (void)d; (void)q;
    fprintf(stderr, "o compositor recusou a captura\n");
    exit(1);
}
static void ao_flags(void *d, struct zwlr_screencopy_frame_v1 *q, uint32_t f) { (void)d; (void)q; (void)f; }
static void ao_damage(void *d, struct zwlr_screencopy_frame_v1 *q, uint32_t x, uint32_t y,
                      uint32_t l, uint32_t a) { (void)d; (void)q; (void)x; (void)y; (void)l; (void)a; }
static void ao_dmabuf(void *d, struct zwlr_screencopy_frame_v1 *q, uint32_t f, uint32_t l,
                      uint32_t a) { (void)d; (void)q; (void)f; (void)l; (void)a; }

static const struct zwlr_screencopy_frame_v1_listener ouvinte_quadro = {
    .buffer = ao_buffer, .flags = ao_flags, .ready = ao_ready, .failed = ao_failed,
    .damage = ao_damage, .linux_dmabuf = ao_dmabuf, .buffer_done = ao_buffer_done,
};

static void ao_global(void *d, struct wl_registry *r, uint32_t nome, const char *tipo, uint32_t versao) {
    (void)d;
    if (!strcmp(tipo, wl_shm_interface.name))
        shm = wl_registry_bind(r, nome, &wl_shm_interface, 1);
    else if (!strcmp(tipo, wl_output_interface.name) && !saida)
        saida = wl_registry_bind(r, nome, &wl_output_interface, 1);
    else if (!strcmp(tipo, zwlr_screencopy_manager_v1_interface.name) && versao >= 3)
        gerente = wl_registry_bind(r, nome, &zwlr_screencopy_manager_v1_interface, 3);
}
static void ao_global_remove(void *d, struct wl_registry *r, uint32_t n) { (void)d; (void)r; (void)n; }
static const struct wl_registry_listener ouvinte_registro = {ao_global, ao_global_remove};

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "uso: captura ARQUIVO\n"); return 2; }
    caminho = argv[1];
    struct wl_display *tela = wl_display_connect(NULL);
    if (!tela) morrer("wayland");
    wl_registry_add_listener(wl_display_get_registry(tela), &ouvinte_registro, NULL);
    if (wl_display_roundtrip(tela) < 0 || !shm || !saida || !gerente) {
        fprintf(stderr, "faltam protocolos de captura no compositor\n");
        return 1;
    }
    for (;;) {
        terminou = 0;
        struct zwlr_screencopy_frame_v1 *q = zwlr_screencopy_manager_v1_capture_output(gerente, 0, saida);
        zwlr_screencopy_frame_v1_add_listener(q, &ouvinte_quadro, NULL);
        while (!terminou)
            if (wl_display_dispatch(tela) < 0) return 0;  // o compositor fechou
        zwlr_screencopy_frame_v1_destroy(q);
    }
}
