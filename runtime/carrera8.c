// Online de 8 por el menú Wi-Fi: LA CARRERA (ver tools/carrera8.py).
//
// El módulo de red de la carrera del juego (0205A000-0205D400) tiene su contexto en *(0217AA14): 0x760 bytes con
// tablas por rival pensadas para 4 (fichas de 0x38 en +14, de 0x88 en +104, rejilla de eventos recibidos de 16 x 4 en
// +3E4, marcas de 16 x 4 en +6E4, u16[4] en +740, byte[4] en +74A y +74E). Como en tools/online8.py, el rival i >= 4
// va a una SOMBRA del contexto (memoria nueva), al sitio donde estaría el i - 4. Lo que el juego no puede llevar en
// el paquete (el u16 por rival de pkt+24, que es de 4) va en una cola de 8 bytes al final del paquete de estado.
// La tabla de jugadores *(0217AA18) (aid -> índice en +6, índice -> aid en +0, de 4) se reserva de 0x20 bytes: los
// aids 4-7 siguen en +10..+13 y los índices 4-7 van a +10..+13 desde +0x10.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cpu.h"
#include "wfc.h"

#define C8_SOMBRA 0x02904000u                    // sombra del contexto (0x760); en la memoria nueva (g_extra)
#define C8_EXT_RX (C8_SOMBRA + 0x800u)           // u16 [emisor 0-7][aid 4-7]: lo que llegó en la cola de cada uno
#define C8_EXT_TX (C8_SOMBRA + 0x840u)           // u16 [aid 4-7]: la cola que se manda
#define C8_BUFS   (C8_SOMBRA + 0x900u)           // búferes de 20 bytes de la rejilla de los rivales 4-7 (64 de 32)
// C8_SOMBRA + 0x1200: los empates de la votación del circuito (tools/carrera8.py, 02121BD0), hasta 64 palabras
#define CTX_TAM 0x760u

uint32_t g_c8_rx, g_c8_largo;  // quién mandó el paquete que se está leyendo (el aid de verdad, del DWC) y cuánto mide

uint32_t ds_arm9_reg(int r);  // ds.c (16 = la función traducida que se está ejecutando)
static uint32_t c8_ctx_ver(void) { uint32_t n; memcpy(&n, g_main + (0x0217AA14 & 0x3FFFFF), 4); return n; }
static void sitio(const char *que) {  // DEPURACIÓN: la primera vez de cada ayuda en cada función del juego
    static struct { const char *q; uint32_t f; } vistos[256];
    uint32_t f = ds_arm9_reg(16);
    for (int i = 0; i < 256; i++) {
        if (vistos[i].q == que && vistos[i].f == f) return;
        if (!vistos[i].q) {
            vistos[i].q = que; vistos[i].f = f;
            WT("[carrera8] %s en %08X (ctx %08X)\n", que, f, (unsigned)c8_ctx_ver());
            return;
        }
    }
}
static uint32_t c8_ctx(void) {
    uint32_t n;
    memcpy(&n, g_main + (0x0217AA14 & 0x3FFFFF), 4);
    return (n >> 23) == 4 ? n : 0;
}

// i * s + b, con b dentro del contexto: el rival i de 4 a 7 va a la sombra
uint32_t c8_mla(uint32_t i, uint32_t s, uint32_t b) {
    sitio("c8_mla");
    if (i - 4 < 4) {
        uint32_t n = c8_ctx();
        if (n && b - n < CTX_TAM) return b - n + C8_SOMBRA + (i - 4) * s;
    }
    return i * s + b;
}
// el producto i * s que se va a sumar a una dirección del contexto: para i >= 4 lleva ya el salto a la sombra
uint32_t c8_mul(uint32_t i, uint32_t s) {
    sitio("c8_mul");
    if (i - 4 < 4) {
        uint32_t n = c8_ctx();
        if (n) return i * s + C8_SOMBRA - n - 4 * s;
    }
    return i * s;
}
// *(0217AA18) + i: la lista índice -> aid (los índices 4-7, en +0x10)
uint32_t c8_lista(uint32_t base, uint32_t i) {
    sitio("c8_lista");
    return i - 4 < 4 ? base + 0x10 + (i - 4) : base + i;
}
// el u16 del aid en el paquete que se manda (pkt+24 + aid * 2); los aids 4-7, en la cola
uint32_t c8_pkt16(uint32_t b24, uint32_t aid) {
    sitio("c8_pkt16");
    return aid - 4 < 4 ? C8_EXT_TX + (aid - 4) * 2 : b24 + aid * 2;
}
// el u16 [idx] de lo último que llegó del rival aid (0205A4E8)
uint32_t c8_copia16(uint32_t aid, uint32_t idx) {
    sitio("c8_copia16");
    uint32_t n = c8_ctx();
    if (idx - 4 < 4) return C8_EXT_RX + (aid & 7) * 8 + (idx - 4) * 2;
    return c8_mla(aid, 0x88, n + 0x104) + 0x20 + idx * 2;
}

static void traza_una(const char *que) {  // DEPURACIÓN: la primera vez de cada cosa
    static const char *vistos[32];
    for (int i = 0; i < 32; i++) {
        if (vistos[i] == que) return;
        if (!vistos[i]) { vistos[i] = que; WT("[carrera8] %s\n", que); return; }
    }
}

int c8_rx(uint32_t aid, uint32_t largo) {  // 0205B504: llega un paquete de la carrera
    g_c8_rx = aid & 7;
    g_c8_largo = largo;
    if (aid >= 4) traza_una("llega un paquete de un aid >= 4");
    return 0;
}
// 0205B810 (copia lo que llega en el estado del rival): la cola va detrás de los datos
int c8_rx_ext(uint32_t src, uint32_t tam) {
    if (g_c8_largo < 4 + tam + 8) { traza_una("paquete de estado sin cola"); return 0; }
    for (uint32_t k = 0; k < 8; k++) mem_wr8(C8_EXT_RX + g_c8_rx * 8 + k, mem_rd8(src + tam + k));
    return 0;
}
// 0205C434 (DWC_SendReliable del paquete): al de estado (tipo 3) se le pega la cola
int c8_tx_ext(Cpu *c) {
    if ((R[6] & 0xFF) != 3) return 0;
    for (uint32_t k = 0; k < 8; k++) mem_wr8(R[1] + R[2] + k, mem_rd8(C8_EXT_TX + k));
    R[2] += 8;
    if (R[0] >= 4) traza_una("manda el estado a un aid >= 4");
    return 0;
}
int c8_limpia(void) {  // al empezar la carrera (0205C470) y al reservar el contexto
    for (uint32_t k = 0; k < 0x48; k++) mem_wr8(C8_EXT_RX + k, 0);
    return 0;
}
// 0205CE08 (reserva del contexto, después de los búferes de la rejilla): la sombra, vacía y con sus búferes
int c8_inicia(void) {
    for (uint32_t k = 0; k < CTX_TAM; k++) mem_wr8(C8_SOMBRA + k, 0);
    for (uint32_t k = 0; k < 64 * 32; k++) mem_wr8(C8_BUFS + k, 0);
    for (uint32_t h = 0; h < 16; h++)
        for (uint32_t j = 0; j < 4; j++) mem_wr32(C8_SOMBRA + 0x3E8 + h * 48 + j * 12, C8_BUFS + (h * 4 + j) * 32);
    c8_limpia();
    traza_una("contexto de la carrera reservado (sombra lista)");
    return 0;
}
// cuántos paquetes de estado se mandan cada vez (0205C234; el juego, 1): con más de 3 rivales, más
uint32_t c8_por_vuelta(void) {
    uint32_t n = c8_ctx();
    if (!n) return 1;
    uint32_t m = mem_rd8(n + 0x749), k = 0;
    for (; m; m &= m - 1) k++;
    return k <= 4 ? 1 : (k + 1) / 3;  // yo y 3 rivales: 1; 8: 3
}

// *(0217B488)+20 + i*12 (personaje, kart y tipo de cada jugador; 4 fichas): el i >= 4, en C8_SOMBRA + 0x1300
uint32_t c8_b488(uint32_t base, uint32_t i) {
    if (i - 4 < 4) return C8_SOMBRA + 0x1300u + (i - 4) * 12 - 0x20;
    return base + i * 12;
}

// DEPURACIÓN: los montones de memoria del juego (NNS_Fnd: "EXPH" y "FRMH"), para ver cuál se va vaciando con 8.
// Cabecera común: +0 firma, +18 inicio, +1C fin; FRMH: +24 cabeza, +28 cola (libre = cola - cabeza); EXPH: +24 lista
// de bloques libres (cada uno: +4 tamaño, +C siguiente).
static uint32_t montones[16], ultimo_tam, ultimo_monton;
int c8_pide(uint32_t monton, uint32_t tam) {  // entrada de 02036B74 y 02036BEC
    ultimo_tam = tam;
    ultimo_monton = monton;
    for (int i = 0; i < 16; i++) {
        if (montones[i] == monton) break;
        if (!montones[i]) { montones[i] = monton; break; }
    }
    return 0;
}
static void c8_monton(uint32_t m) {
    uint32_t firma = mem_rd32(m), ini = mem_rd32(m + 0x18), fin = mem_rd32(m + 0x1C), libre = 0, mayor = 0, n = 0;
    if (firma == 0x46524D48u) libre = mayor = mem_rd32(m + 0x28) - mem_rd32(m + 0x24);  // FRMH
    else for (uint32_t b = mem_rd32(m + 0x24); b && n < 4096; b = mem_rd32(b + 0xC), n++) {  // EXPH
        uint32_t s = mem_rd32(b + 4);
        libre += s;
        if (s > mayor) mayor = s;
    }
    WT(" %08X %c%c%c%c (%u KB): libre %u, el mayor %u;", m, firma >> 24, (firma >> 16) & 255, (firma >> 8) & 255,
       firma & 255, (fin - ini) / 1024, libre, mayor);
}
void c8_montones(void) {  // al empezar cada carrera (wfc_servicios.c, la traza del circuito)
    WT("[carrera8] montones:");
    for (int i = 0; i < 16 && montones[i]; i++) c8_monton(montones[i]);
    WT("\n");
}
int c8_sin_memoria(uint32_t res, uint32_t desde, uint32_t tam) {  // DEPURACIÓN (02036BEC / 02036B74)
    static int veces;
    if (!res && veces++ < 50) {
        WT("[carrera8] SIN MEMORIA: %u bytes, pedido desde %08X, montón", tam ? tam : ultimo_tam, desde);
        c8_monton(ultimo_monton);
        WT("\n");
        c8_montones();
    }
    return 0;
}

// 02044984: huecos de kart del modo online (el juego, 4): los jugadores de la partida (Net+1F53) si son más
uint32_t c8_karts_online(void) {
    uint32_t net;
    memcpy(&net, g_main + (0x0217D384 & 0x3FFFFF), 4);
    uint32_t n = (net >> 23) == 4 ? mem_rd8(net + 0x1F53) : 0;
    if (n > 4 && n <= 8) { traza_una("más de 4 huecos de kart en la carrera"); return n; }
    return 4;
}

static void llama(Cpu *c, uint32_t f) {  // una función del juego (ARM salvo que f lleve el bit 0)
    R[14] = 0x0205D400u;
    cpu_llama(c, f);
}
static uint32_t lista_aid(uint32_t aid) {  // *(0217AA18)[+6 + aid]: el índice del jugador (-1 si no está)
    uint32_t l;
    memcpy(&l, g_main + (0x0217AA18 & 0x3FFFFF), 4);
    return mem_rd8(l + 6 + aid);
}

// 0205B32C para 8: los puntos (VR) al acabar. El juego guarda los de cada uno en s16 [4] en la pila.
void c8_puntos(Cpu *c) {
    int16_t vr[8], nuevo[8];
    int8_t d = 0;
    for (uint32_t a = 0; a < 8; a++) {
        if ((int8_t)lista_aid(a) == -1) { vr[a] = 5000; continue; }
        R[0] = a;
        llama(c, 0x02120220);
        vr[a] = (int16_t)R[0];
    }
    for (uint32_t a = 0; a < 8; a++) {
        int8_t k = (int8_t)lista_aid(a);
        if (k == -1) continue;
        nuevo[a] = vr[a];
        for (uint32_t b = 0; b < 8; b++) {
            int8_t kb = (int8_t)lista_aid(b);
            if (kb == -1 || kb == k) continue;
            R[0] = (uint16_t)k;
            llama(c, 0x0203C8DC);
            uint32_t pa = R[0];
            R[0] = (uint16_t)kb;
            llama(c, 0x0203C8DC);
            int gano = !(pa > R[0]);
            int16_t dif = (int16_t)(vr[b] - vr[a]);
            for (uint32_t t = 0; t < 9; t++)
                if (dif > (int16_t)mem_rd16(0x021548E0 + t * 4)) { d = (int8_t)mem_rd8(0x021548E0 + t * 4 + (gano ? 2 : 3)); break; }
            nuevo[a] = (int16_t)(nuevo[a] + d);
            if (nuevo[a] < 0) nuevo[a] = 0;
            else if (nuevo[a] > 10000) nuevo[a] = 10000;
        }
        R[0] = a;
        R[1] = (uint32_t)(int32_t)nuevo[a];
        llama(c, 0x02120200);
        WT("[carrera8] puntos: aid %u (jugador %d): %d -> %d\n", a, k, vr[a], nuevo[a]);  // DEPURACIÓN
    }
}

// 0205BE0C para 8: el avance de cada uno y las posiciones de la carrera (ordena en la pila arrays de 4)
void c8_posiciones(Cpu *c) {
    uint32_t n = c8_ctx();
    if (!n) return;
    uint32_t prog[8];
    uint8_t orden[8];
    uint32_t todos = 0xFF;  // lo que dicen todos de +73E (el juego: 15)
    llama(c, 0x0219BB51);   // DWC_GetMyAID
    uint32_t yo = R[0];
    for (uint32_t a = 0; a < 8; a++) {
        prog[a] = 0xFFFFFFFFu;
        orden[a] = (uint8_t)a;
        uint32_t bit = 1u << a;
        if (!(mem_rd8(n + 0x749) & bit)) continue;
        uint32_t v, m;
        if (a == yo) {
            llama(c, 0x0205AFA8);
            v = R[0];
            m = mem_rd8(n + 0x73E);
        } else {
            v = mem_rd32(c8_mla(a, 0x88, n) + 0x108);
            m = (v & 0x7F800000u) >> 23 & 0xFF;
        }
        todos &= m;
        if (v == 0) {
            llama(c, 0x02061FEC);
            if (R[0] == 0) {
                int8_t k = (int8_t)lista_aid(a);
                if (k != -1) {
                    R[0] = (uint16_t)k;
                    llama(c, 0x0205D27C);
                    v = (R[0] - 1) | 0x700000;
                }
            }
        }
        if (v == 0) continue;
        if (!(v & 0x400000)) mem_wr8(n + 0x73E, mem_rd8(n + 0x73E) | bit);
        uint32_t e = c8_mla(a, 0x88, n);
        mem_wr32(e + 0x184, v);
        prog[a] = mem_rd32(e + 0x184) & 0x3FFFFF;
    }
    for (uint32_t a = 0; a < 8; a++) {
        uint32_t bit = 1u << a, v = mem_rd32(c8_mla(a, 0x88, n) + 0x184), k = lista_aid(a);
        if (!(mem_rd8(n + 0x749) & bit) || !(todos & bit)) continue;
        R[0] = k;
        llama(c, 0x0203C880);
        if (R[0]) continue;
        R[0] = k;
        R[1] = (v & 0x7FFFF) != 0x7FFFF;
        llama(c, 0x0203E4C4);
    }
    for (int i = 1; i < 8; i++) {  // de menor a mayor (sin signo), como el juego
        uint32_t v = prog[i];
        uint8_t o = orden[i];
        int j = i;
        while (j > 0 && prog[j - 1] > v) { prog[j] = prog[j - 1]; orden[j] = orden[j - 1]; j--; }
        prog[j] = v;
        orden[j] = o;
    }
    uint32_t karts;
    memcpy(&karts, g_main + (0x0217561C & 0x3FFFFF), 4);
    for (int p = 0; p < 8; p++) {
        uint32_t a = orden[p], pos = 0, fc = mem_rd8(n + 0xFC);
        if (fc & (1u << a)) {
            if (!(mem_rd32(c8_mla(a, 0x88, n) + 0x184) & 0x400000)) {  // sin acabar: delante de los que acabaron
                pos = (uint32_t)p + 1;
                for (int k = p; k >= 0; k--)
                    if (mem_rd32(c8_mla(orden[k], 0x88, n) + 0x184) & 0x400000) pos = (pos - 1) & 0xFF;
            } else {  // acabó: según el puesto con el que llegó
                int8_t ka = (int8_t)lista_aid(a);
                uint32_t mio = mem_rd16(karts + (uint16_t)ka * 140 + 80) & 0xF;
                pos = mio;
                for (uint32_t b = 0; b < 8; b++) {
                    int sin_acabar = !(mem_rd32(c8_mla(b, 0x88, n) + 0x184) & 0x400000);
                    if (!(fc & (1u << b))) continue;
                    int8_t kb = (int8_t)lista_aid(b);
                    uint32_t eb = karts + (uint16_t)kb * 140;
                    if (mem_rd32(eb + 0x14) == 4 || !sin_acabar) continue;
                    if ((mem_rd16(eb + 80) & 0xF) > mio) pos = (pos + 1) & 0xFF;
                }
            }
        }
        uint32_t e = c8_mla(a, 0x88, n) + 0x18A;
        mem_wr8(e, (mem_rd8(e) & 1u) | ((pos & 127) << 1));
    }
    static uint32_t veces;  // DEPURACIÓN: cada ~2 s, los puestos
    if (wfc_traza > 0 && (++veces % 120 == 0 || veces < 4)) {
        char t[200];
        int k = 0;
        for (uint32_t a = 0; a < 8 && k < 180; a++) {
            if (!(mem_rd8(n + 0xFC) & (1u << a))) continue;
            uint32_t e = c8_mla(a, 0x88, n);
            int8_t ka = (int8_t)lista_aid(a);
            k += snprintf(t + k, sizeof t - k, " aid%u(k%d): v=%06X p=%u k80=%u", a, ka,
                          mem_rd32(e + 0x184) & 0x7FFFFF, mem_rd8(e + 0x18A) >> 1,
                          ka >= 0 ? mem_rd16(karts + (uint32_t)ka * 140 + 80) & 0xF : 99);
        }
        WT("[carrera8] puestos:%s\n", t);
        k = 0;
        for (uint32_t i = 0; i < 8; i++) {  // la tabla de karts: estado +14, avance +40, vuelta +4E
            uint32_t e = karts + i * 140;
            k += snprintf(t + k, sizeof t - k, " k%u:%u/%X/%d", i, mem_rd32(e + 0x14), mem_rd32(e + 0x40),
                          (int16_t)mem_rd16(e + 78));
        }
        uint32_t g;
        memcpy(&g, g_main + (0x021759C0 & 0x3FFFFF), 4);
        WT("[carrera8] karts (%u en carrera):%s\n", (g >> 24) == 2 ? mem_rd8(g + 0x3D0) : 99, t);
        uint32_t m;  // la tabla de modelos de los karts: *(*(0217AD00)), fichas de 180, cuántas en +8
        memcpy(&m, g_main + (0x0217AD00 & 0x3FFFFF), 4);
        if ((m >> 24) == 2) {
            uint32_t base = mem_rd32(m), cuantas = mem_rd16(m + 8);
            k = 0;
            for (uint32_t i = 0; i < 8 && i < cuantas + 1; i++)
                k += snprintf(t + k, sizeof t - k, " %u:%08X", i, mem_rd32(base + i * 180 + 0x14));
            WT("[carrera8] modelos (%u):%s\n", cuantas, t);
        }
    }
}

// ---- La votación del circuito con más de 4 (escena *(02174E28)) ----------------------------------------------
// El juego solo tiene 4 franjas (sus dibujos y textos salen de un banco de la ROM con 4 huecos), así que hace las
// de los 4 primeros jugadores como siempre (+B8 como mucho 4, 0202ABB8) y aquí se hacen las de los jugadores 5-8:
// cada fotograma de la votación (al acabar 0202B100) se mira el voto de cada uno y, si ha cambiado, se escribe el
// nombre del circuito con la misma función del juego (0212426C) en un lienzo copiado del de la franja 1, con su
// búfer y sus baldosas propias (las 44 de cada franja, por debajo de las del juego). Al dibujar la pantalla
// (video.c, c8_votos_oam) se ponen las 8 franjas en dos columnas de 4. Al salir el circuito elegido (0202B2BC) el
// juego quita sus franjas y aquí también.
#define V8_BASE   0x029C0000u   // memoria nueva: lienzos (0x100 cada uno) y registros falsos
#define V8_REG    (V8_BASE + 0x400u)   // 8 registros de 64 bytes: +0x3C el lienzo
#define V8_P      (V8_BASE + 0x3F0u)   // lo que el juego lee como "base" (u16 en +6 = 0)
#define V8_BUF    (V8_BASE + 0x1000u)  // búferes de texto, 0x800 cada uno
volatile uint32_t c8_v8_marca;           // sube cada fotograma de la votación con más de 4
volatile int c8_v8_final;                // ya ha salido el circuito elegido
volatile uint32_t c8_v8_baldosa0;        // primera baldosa del texto de la franja 1 (las demás, 44 menos cada una)
volatile int c8_v8_ve[8];                // franjas 5-8 con texto
volatile uint32_t c8_v8_desde[8];        // marca en la que apareció cada una (para que entre deslizándose)
static uint32_t v8_voto[8];

static uint32_t v8_huella[8];
void c8_votos_ini(void) {  // 0202AB2C: empieza la votación
    c8_v8_final = 0;
    memset(v8_huella, 0, sizeof v8_huella);
    for (int k = 0; k < 8; k++) { v8_voto[k] = 0; c8_v8_ve[k] = 0; }
}
void c8_votos_final(void) { c8_v8_final = 1; }  // 0202B2BC: sale el circuito elegido

void c8_votos(Cpu *c) {  // al acabar 0202B100 (cada fotograma de la votación)
    uint32_t r[16], f[5] = {c->n, c->z, c->c, c->v, c->q}, ctl = c->ctl;
    memcpy(r, c->r, sizeof r);
    llama(c, 0x020295D1);  // los jugadores (lo que el juego guarda en +B8)
    uint32_t n = R[0];
    if (n > 4 && n <= 8 && !c8_v8_final) {
        c8_v8_marca++;
        uint32_t s = mem_rd32(0x02174E28), d = s + 0x48;
        uint32_t regs = mem_rd32(d + 0x18), base = mem_rd16(mem_rd32(d + 0xC) + 6);
        uint32_t lienzo0 = mem_rd32(regs + (base + (uint32_t)(int16_t)mem_rd16(0x021539F4)) * 64 + 0x3C);
        c8_v8_baldosa0 = mem_rd32(lienzo0 + 0x38);
        for (uint32_t k = 4; k < n; k++) {
            R[0] = k;
            llama(c, 0x02122734);  // el aid del jugador k (negativo si no hay)
            if ((int32_t)R[0] < 0) continue;
            R[0] &= 0xFF;
            llama(c, 0x02121E24);  // su voto (0: aún no)
            uint32_t v = R[0];
            if (!v || v == v8_voto[k]) continue;
            v8_voto[k] = v;
            // el lienzo de la franja k: copia del de la franja 1 con otro búfer y otras baldosas
            uint32_t l = V8_BASE + (k - 4) * 0x100, b = V8_BUF + (k - 4) * 0x800, b0 = mem_rd32(lienzo0 + 0x30);
            if (mem_rd32(lienzo0 + 0x34) > 0x800) continue;
            for (uint32_t i = 0; i < 0x100; i += 4) {
                uint32_t w = mem_rd32(lienzo0 + i);
                mem_wr32(l + i, w == b0 ? b : w == lienzo0 ? l : w);  // su búfer, y él mismo (+0x20 apunta al lienzo)
            }
            mem_wr32(l + 0x38, c8_v8_baldosa0 - 44 * k);
            // su registro: copia entera del de la franja 1 (lleva los colores del texto: sin ellos las letras salían
            // huecas, solo el borde) con su lienzo
            uint32_t reg0 = regs + (base + (uint32_t)(int16_t)mem_rd16(0x021539F4)) * 64;
            for (uint32_t i = 0; i < 64; i += 4) mem_wr32(V8_REG + k * 64 + i, mem_rd32(reg0 + i));
            mem_wr32(V8_REG + k * 64 + 0x3C, l);
            mem_wr16(V8_P + 6, 0);
            R[0] = v;
            llama(c, 0x02025D8D);  // el número del texto de ese circuito
            R[1] = R[0];
            R[0] = mem_rd32(s + 0x88);
            llama(c, 0x020B3F7D);  // el texto
            uint32_t txt = R[0];
            // r1 es a la vez el registro (registros + r1 * 64) y el estilo del texto (colores, alineación) en el
            // banco +0x14: el 0, el de la franja 1, con "registros" apuntando al nuestro (con 4-7 salían otros
            // estilos: letras huecas)
            R[0] = 0; R[1] = 0; R[2] = mem_rd32(d + 0x14); R[3] = txt;
            R[13] -= 8;
            mem_wr32(R[13], V8_P);
            mem_wr32(R[13] + 4, V8_REG + k * 64);
            llama(c, 0x0212426D);  // lo escribe en el lienzo y lo pasa a sus baldosas
            R[13] += 8;
            if (!c8_v8_ve[k]) { c8_v8_ve[k] = 1; c8_v8_desde[k] = c8_v8_marca; }
        }
    }
    memcpy(c->r, r, sizeof r);
    c->n = f[0]; c->z = f[1]; c->c = f[2]; c->v = f[3]; c->q = f[4]; c->ctl = ctl;
}

// Al montar la pantalla de arriba (video.c): si la votación con más de 4 está en marcha, la OAM con las 8 franjas
// en dos columnas de 4 (la maqueta que aprobó el usuario el 28/11): cada franja de media anchura (la punta
// estrechada a la mitad, la barra y el final), con el nombre del circuito encogido si no cabe. Las 4 del juego se
// sacan de su OAM (dónde está el texto: si se ve y cuánto le falta por entrar); las otras 4 entran como ellas.
// obj(baldosa) da los 32 bytes de esa baldosa de los sprites. Devuelve 0 si no hay que cambiar nada.
static uint32_t v8_visto, v8_quieto;
static void v8_pon(uint16_t *o, int *n, uint16_t a0, uint16_t a1, uint16_t a2) {
    if (*n >= 128) return;
    o[*n * 4] = a0; o[*n * 4 + 1] = a1; o[*n * 4 + 2] = a2;
    (*n)++;
}
// El nombre que no cabe, encogido a lo ancho a V8_SITIO puntos (con la escala de los sprites de la DS se saltaban
// columnas y no se leía). Se escribe en baldosas
// libres de los sprites (V8_ENC: 24 por franja, 3 trozos de 32x16), en cada imagen.
#define V8_SITIO 86
#define V8_ENC   300u
static int v8_encoge(int i, uint32_t tb, int w, const uint8_t *(*obj)(uint32_t), const uint16_t *pal) {
    uint8_t src[16][176];
    uint32_t h = 2166136261u;
    for (int p = 0; p < 6; p++) {
        int wt = p < 5 ? 4 : 2;
        for (int ty = 0; ty < 2; ty++)
            for (int tx = 0; tx < wt; tx++) {
                const uint8_t *b = obj(tb + p * 8 + ty * wt + tx);
                for (int y = 0; y < 8; y++)
                    for (int x = 0; x < 8; x++) {
                        uint8_t v = b ? (b[y * 4 + x / 2] >> ((x & 1) * 4)) & 15 : 0;
                        src[ty * 8 + y][p * 32 + tx * 8 + x] = v;
                        h = (h ^ v) * 16777619u;
                    }
            }
    }
    h ^= (uint32_t)w;  // (se rehace siempre: se pinta sobre una copia de la VRAM de cada imagen)
    // La paleta del texto solo tiene blanco (las letras) y negro (el borde): promediando salía gris y el más cercano
    // era negro (manchas). Se encoge solo lo blanco (un punto es letra si al menos la mitad de lo que le cae es
    // letra) y luego se le vuelve a poner el borde negro de un punto alrededor, como el original.
    const uint16_t *pl = pal + 15 * 16;
    uint8_t blanco = 0, negro = 0;
    for (int k = 1; k < 16; k++) {
        int claro = (pl[k] & 31) + ((pl[k] >> 5) & 31) + ((pl[k] >> 10) & 31) >= 48;
        if (claro && !blanco) blanco = (uint8_t)k;
        if (!claro && !negro) negro = (uint8_t)k;
    }
    if (!blanco || !negro) return 0;
    uint8_t letra[16][96], dst[16][96];
    memset(letra, 0, sizeof letra);
    memset(dst, 0, sizeof dst);
    for (int y = 0; y < 16; y++)
        for (int x = 0; x < V8_SITIO; x++) {
            int x0 = x * w * 256 / V8_SITIO, x1 = (x + 1) * w * 256 / V8_SITIO;  // en 1/256 de punto
            int total = 0, claro = 0;
            for (int sx = x0 >> 8; sx <= (x1 - 1) >> 8 && sx < 176; sx++) {
                int a = sx * 256 > x0 ? sx * 256 : x0, z = (sx + 1) * 256 < x1 ? (sx + 1) * 256 : x1;
                if (z <= a) continue;
                total += z - a;
                uint16_t c = pl[src[y][sx]];
                if (src[y][sx] && (c & 31) + ((c >> 5) & 31) + ((c >> 10) & 31) >= 48) claro += z - a;
            }
            letra[y][x] = total && claro * 2 >= total;
        }
    for (int y = 0; y < 16; y++)
        for (int x = 0; x < V8_SITIO; x++) {
            if (letra[y][x]) { dst[y][x] = blanco; continue; }
            for (int dy = -1; dy <= 1; dy++)
                for (int dx = -1; dx <= 1; dx++) {
                    int yy = y + dy, xx = x + dx;
                    if (yy >= 0 && yy < 16 && xx >= 0 && xx < V8_SITIO && letra[yy][xx]) dst[y][x] = negro;
                }
        }
    for (int p = 0; p < 3; p++)
        for (int ty = 0; ty < 2; ty++)
            for (int tx = 0; tx < 4; tx++) {
                uint8_t *b = (uint8_t *)obj(V8_ENC + 24 * i + p * 8 + ty * 4 + tx);
                if (!b) return 0;
                for (int y = 0; y < 8; y++)
                    for (int x = 0; x < 8; x += 2)
                        b[y * 4 + x / 2] = (uint8_t)(dst[ty * 8 + y][p * 32 + tx * 8 + x] |
                                                     dst[ty * 8 + y][p * 32 + tx * 8 + x + 1] << 4);
            }
    v8_huella[i] = h;
    return 1;
}

int c8_votos_oam(const uint8_t *oam, uint8_t *sal, const uint8_t *(*obj)(uint32_t baldosa), const uint16_t *pal) {
    uint32_t m = c8_v8_marca;
    if (m != v8_visto) { v8_visto = m; v8_quieto = 0; }
    else if (++v8_quieto > 8) return 0;  // la votación de más de 4 no está en marcha
    if (!m || c8_v8_final) return 0;
    const uint16_t *e = (const uint16_t *)oam;
    uint16_t *o = (uint16_t *)sal;
    uint32_t t0 = c8_v8_baldosa0;
    int x8[8], ve[8], ancho[8], n = 0;
    for (int i = 0; i < 8; i++) ve[i] = 0;
    // las del juego: el primer trozo de texto de cada una (en su sitio, x = 48)
    for (int k = 0; k < 128; k++) {
        uint16_t a0 = e[k * 4], a1 = e[k * 4 + 1], a2 = e[k * 4 + 2];
        if ((a0 & 0x300) == 0x200) continue;
        uint32_t t = a2 & 0x3FF;
        for (int i = 0; i < 4; i++)
            if (t == t0 - 44 * i && (a2 >> 12) == 15) {
                int x = a1 & 0x1FF; if (x >= 256) x -= 512;
                ve[i] = 1; x8[i] = 48 - x;  // las de la izquierda entran por la izquierda (en el juego, por la derecha)
            }
    }
    for (int i = 4; i < 8; i++) {
        if (!c8_v8_ve[i]) continue;
        uint32_t f = m - c8_v8_desde[i];  // entra desde la derecha en 10 fotogramas, como las del juego
        ve[i] = 1; x8[i] = f >= 10 ? 0 : (int)(252 * (10 - f) / 10);
    }
    // lo que mide cada texto: la última columna con algo en las 44 baldosas (5 trozos de 32x16 y uno de 16x16)
    for (int i = 0; i < 8; i++) {
        ancho[i] = 0;
        if (!ve[i]) continue;
        uint32_t tb = t0 - 44 * i;
        for (int p = 0; p < 6; p++) {
            int wt = p < 5 ? 4 : 2;  // baldosas de ancho
            for (int ty = 0; ty < 2; ty++)
                for (int tx = 0; tx < wt; tx++) {
                    const uint8_t *b = obj(tb + p * 8 + ty * wt + tx);
                    if (!b) continue;
                    for (int y = 0; y < 8; y++)
                        for (int x = 0; x < 8; x++)
                            if ((b[y * 4 + x / 2] >> ((x & 1) * 4)) & 15) {
                                int px = p * 32 + tx * 8 + x + 1;
                                if (px > ancho[i]) ancho[i] = px;
                            }
                }
        }
    }
    // lo que no es de las franjas se queda (el tiempo, el icono de la conexión...)
    for (int k = 0; k < 128; k++) {
        uint16_t a0 = e[k * 4], a1 = e[k * 4 + 1], a2 = e[k * 4 + 2];
        if ((a0 & 0x300) == 0x200) continue;
        uint32_t t = a2 & 0x3FF, pal = a2 >> 12;
        int y = a0 & 0xFF;
        int fondo = pal == 0 && ((a2 >> 10) & 3) == 2 && y >= 30 && y < 200 &&
                    (t == 60 || t == 28 || t == 12 || t == 0 || t == 8);
        int texto = pal == 15 && t + 44 * 3 >= t0 && t < t0 + 44;
        if (fondo || texto) continue;
        // los que el juego tiene aparcados fuera de la pantalla (y 192-224: no asoman por arriba) no hacen falta, y
        // son unos 70: con ellos no cabían las 8 franjas en los 128 sprites y las últimas no salían
        if (y >= 192 && y <= 224) continue;
        if (a0 & 0x100) { a0 &= ~0x0300; a1 &= ~0x3E00; }  // sin rotar (los grupos de rotación son nuestros)
        v8_pon(o, &n, a0, a1, a2);
    }
    // los grupos de rotación: 0-7 el texto de cada franja, 8 la punta (la mitad de ancha)
    uint16_t pa[9];
    for (int i = 0; i < 8; i++) {
        int esp = 72;  // sitio para el texto
        pa[i] = ancho[i] > esp ? (uint16_t)((ancho[i] * 256 + esp / 2) / esp) : 256;
    }
    pa[8] = 512;
    for (int i = 0; i < 8; i++) {
        if (!ve[i]) continue;
        int x0 = (i / 4) * 128 + x8[i], y0 = 46 + (i % 4) * 34;
        if (x0 >= 256 || x0 < -130) continue;
        uint32_t tb = t0 - 44 * i;
        // el texto (prioridad 1, encima de la barra): tal cual si cabe; si no, el encogido (v8_encoge), en 3
        // trozos de 32x16 a partir de la baldosa V8_ENC + 24 * i
        int xt = x0 + 24, w = ancho[i];
        if (w <= V8_SITIO) {
            for (int p = 0; p < 6 && p * 32 < w; p++) {
                uint16_t forma = p < 5 ? (1 << 14) : 0, tam = p < 5 ? (2 << 14) : (1 << 14);
                uint16_t a2 = (uint16_t)((tb + p * 8) | (1 << 10) | (15 << 12));
                v8_pon(o, &n, (uint16_t)(forma | ((y0 + 10) & 0xFF)), (uint16_t)(tam | ((xt + p * 32) & 0x1FF)), a2);
            }
        } else if (v8_encoge(i, tb, w, obj, pal)) {
            for (int p = 0; p < 3; p++)
                v8_pon(o, &n, (uint16_t)((1 << 14) | ((y0 + 10) & 0xFF)), (uint16_t)((2 << 14) | ((xt + p * 32) & 0x1FF)),
                       (uint16_t)((V8_ENC + 24 * i + p * 8) | (1 << 10) | (15 << 12)));
        }
        // el fondo (prioridad 2): la punta estrechada, la barra, el trozo del final y los dos remates
        uint16_t pr = 2 << 10;
        v8_pon(o, &n, (uint16_t)((1 << 14) | 0x100 | (y0 & 0xFF)), (uint16_t)((3 << 14) | (8 << 9) | ((x0 - 16) & 0x1FF)), (uint16_t)(60 | pr));
        v8_pon(o, &n, (uint16_t)((1 << 14) | (y0 & 0xFF)), (uint16_t)((3 << 14) | ((x0 + 28) & 0x1FF)), (uint16_t)(28 | pr));
        v8_pon(o, &n, (uint16_t)(y0 & 0xFF), (uint16_t)((2 << 14) | ((x0 + 68) & 0x1FF)), (uint16_t)(12 | pr));
        v8_pon(o, &n, (uint16_t)((2 << 14) | (y0 & 0xFF)), (uint16_t)((2 << 14) | ((x0 + 100) & 0x1FF)), (uint16_t)(0 | pr));
        v8_pon(o, &n, (uint16_t)((2 << 14) | (y0 & 0xFF)), (uint16_t)((1 << 14) | ((x0 + 116) & 0x1FF)), (uint16_t)(8 | pr));
    }
    for (int k = n; k < 128; k++) { o[k * 4] = 0x0200; o[k * 4 + 1] = 0; o[k * 4 + 2] = 0; }
    for (int k = 0; k < 128; k++) o[k * 4 + 3] = 0;
    for (int g = 0; g < 9; g++) {  // PA, PB, PC, PD de cada grupo
        o[(g * 4 + 0) * 4 + 3] = pa[g];
        o[(g * 4 + 3) * 4 + 3] = g == 8 ? 256 : pa[g];
    }
    return 1;
}
