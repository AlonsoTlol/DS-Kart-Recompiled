"""Online de 8 por el menú Wi-Fi: LA CARRERA. Parches del módulo de red de la carrera (arm9, 0205A000-0205D400).

El contexto del módulo (*(0217AA14), 0x760 bytes) tiene tablas por rival de 4. Como tools/online8.py con el control
del online, el rival i >= 4 va a una sombra del contexto en memoria nueva, al sitio donde estaría el i - 4
(runtime/carrera8.c). Aquí, sitio a sitio (todos mirados a mano, NOTAS.md del 21/11):
  - mla / mul por el tamaño de ficha (0x88, 0x38) y sumas "base + aid * tamaño": c8_mla / c8_mul.
  - Bucles "cmp rX, #4" que recorren rivales: hasta 8 (otros "cmp #4" del módulo son estados: no se tocan).
  - El paquete: la cabecera lleva el aid en 2 bits (al leer se usa el aid de verdad, el que da el DWC) y la máscara
    de rivales perdidos en 4 (ahora el byte 2 entero); el u16 por rival de pkt+24 va, para los aids 4-7, en una cola
    de 8 bytes detrás de los datos del paquete de estado (tipo 3).
  - La tabla de jugadores *(0217AA18): se reserva de 0x20 bytes; la lista índice -> aid, para los índices 4-7, en +10.
  - 0205B32C (puntos al acabar) y 0205BE0C (posiciones) ordenan arrays de 4 en la pila: reescritas en C.
  - La votación del circuito (02121AF4) guarda los empates en 4 palabras de la pila: van a memoria nueva.
  - El número de huecos de kart del modo online (02044984, 4): el de jugadores de la partida si son más.
  - Tres bucles Thumb (02029742, 020297A6, 02029802) que pasan personaje/kart/tipo de cada jugador entre la
    configuración de la carrera, *(0217B488)+20 (4 fichas de 12) y los huecos de kart: hasta 8.
Cada sitio se comprueba con la instrucción que tiene que haber: si la ROM no es la que se espera, no se parchea nada.
"""
import re


D = ("extern uint32_t c8_mla(uint32_t, uint32_t, uint32_t), c8_mul(uint32_t, uint32_t), c8_lista(uint32_t, uint32_t), "
     "c8_pkt16(uint32_t, uint32_t), c8_copia16(uint32_t, uint32_t), g_c8_rx; "
     "extern int c8_rx(uint32_t, uint32_t), c8_rx_ext(uint32_t, uint32_t), c8_tx_ext(Cpu *), c8_limpia(void), "
     "c8_inicia(void); extern void c8_puntos(Cpu *), c8_posiciones(Cpu *); extern uint32_t c8_karts_online(void), c8_b488(uint32_t, uint32_t); extern int c8_sin_memoria(uint32_t, uint32_t, uint32_t), c8_pide(uint32_t, uint32_t), o8_enviado(uint32_t, uint32_t); extern uint32_t o8_listo(uint32_t); extern int o8_elegido(uint32_t, uint32_t); extern uint32_t sombra_base(uint32_t, uint32_t, uint32_t); extern void c8_votos(Cpu *), c8_votos_ini(void), c8_votos_final(void);")


def _cambia(codigo):  # sustituye la instrucción
    return ("1", "{ " + D + " " + codigo + " }")


def _antes(llamada):  # se hace antes de la instrucción (la función devuelve 0)
    return ("({ " + D + " " + llamada + "; })", "")


# (dirección, instrucción que tiene que haber) -> parche
MLA = [  # rd = c8_mla(ri, tamaño, rb)
    (0x0205A320, "mla r1, r0, r1, r3", 1, 0, 0x88, 3),
    (0x0205A38C, "mla r4, r5, r6, r1", 4, 5, 0x88, 1),
    (0x0205A5C8, "mla r3, r0, r1, r2", 3, 0, 0x88, 2),
    (0x0205A970, "mla r0, sl, r0, r2", 0, 10, 0x88, 2),
    (0x0205AEF8, "mla r6, r2, sb, r4", 6, 2, 0x88, 4),
    (0x0205B140, "mla r0, r8, sb, r2", 0, 8, 0x38, 2),
    (0x0205B960, "mla r1, r0, r1, r2", 1, 0, 0x88, 2),
    (0x0205C568, "mla r0, r5, r6, r1", 0, 5, 0x88, 1),
    (0x0205C624, "mla r1, r4, r0, ip", 1, 4, 0x88, 12),
    (0x0205C9B4, "mla r0, r5, r6, r0", 0, 5, 0x38, 0),
    (0x0203C90C, "mla r0, r1, r0, r2", 0, 1, 0x88, 2),      # fuera del módulo: el puesto (+18A) de cada kart
    (0x0203D2C0, "mla r0, r1, r0, r3", 0, 1, 0x88, 3),
    # sumas "base + aid * tamaño" con el aid en otro registro
    (0x0205A9A4, "add r8, r0, r5", 8, 10, 12, 0),       # rejilla de eventos recibidos: +3E4 + hueco*48 + aid*12
    (0x0205A9B8, "add r7, r0, sl", 7, 10, 1, 0),        # marcas: +6E4 + hueco*4 + aid
    (0x0205AAF4, "add r6, r2, r5", 6, 10, 12, 2),
    (0x0205ADCC, "add r2, r0, r7", 2, 9, 12, 0),
    (0x0205AE00, "add r0, sb, r0", 0, 9, 1, 0),
    (0x0205B150, "add r0, r2, r8, lsl #1", 0, 8, 2, 2),  # u16 +740 (tiempo sin paquetes)
    (0x0205B16C, "add r2, r0, r8, lsl #1", 2, 8, 2, 0),
    (0x0205B550, "add r5, ip, r7, lsl #1", 5, 7, 2, 12),
    (0x0205BAC8, "add r0, r0, r6", 0, 6, 1, 0),         # byte +74E (fase que dice cada uno)
    (0x0205BB20, "add r0, r4, r8", 0, 8, 1, 4),
    (0x0205C8FC, "add r1, r7, sb", 1, 10, 0x38, 7),     # 0205C898 avanza punteros: se usa el índice (r10)
    (0x0205C958, "add r1, r7, r8", 1, 10, 0x88, 7),
]
MLA_EQ = [  # lo mismo con condición eq
    (0x0205B1D8, "addeq r0, r1, r6", 0, 6, 1, 1),       # byte +74A (rivales perdidos que dice cada uno)
    (0x0205C910, "addeq r0, r7, r8", 0, 10, 0x88, 7),
]
MUL = [  # rd = c8_mul(ri, tamaño): todos sus usos se suman a una dirección del contexto (mirado uno a uno)
    (0x0205A2B8, "mul ip, r0, r1", 12, 0, 0x88),
    (0x0205A550, "mul lr, r0, r3", 14, 0, 0x88),
    (0x0205A64C, "mul r4, r0, r1", 4, 0, 0x88),
    (0x0205A6D0, "mul lr, r5, r0", 14, 5, 0x88),
    (0x0205A764, "mul r3, r0, r1", 3, 0, 0x88),
    (0x0205AAA8, "mul r2, sl, r1", 2, 10, 0x88),
    (0x0205AEAC, "mul ip, r2, sb", 12, 2, 0x88),
    (0x0205B620, "mul r4, r6, r0", 4, 6, 0x38),
    (0x0205B794, "mul r3, ip, r0", 3, 12, 0x88),
    (0x0205B834, "mul r4, r7, r1", 4, 7, 0x38),
    (0x0205B97C, "mul r3, r0, r2", 3, 0, 0x88),
    (0x0205C6CC, "mul r4, r6, r0", 4, 6, 0x38),
    (0x0205CA28, "mul r4, r6, r0", 4, 6, 0x38),
    (0x0205CB00, "mul r4, r5, r0", 4, 5, 0x38),
    (0x0205CBF8, "mul lr, r4, r1", 14, 4, 0x38),
    (0x0205CF30, "mul r6, r7, sb", 6, 7, 0x88),
]
BUCLES = [  # cmp rX, #4 de bucles de rivales -> 8
    (0x0205A498, 5), (0x0205A704, 5), (0x0205AA40, 10), (0x0205AB60, 10), (0x0205AE0C, 9), (0x0205B190, 8),
    (0x0205B1F4, 6), (0x0205B274, 10), (0x0205B60C, 1), (0x0205BAEC, 6), (0x0205BB3C, 8), (0x0205C2DC, 9),
    (0x0205C2F4, 9), (0x0205C308, 9), (0x0205C57C, 5), (0x0205C74C, 6), (0x0205C828, 6), (0x0205C86C, 8),
    (0x0205C968, 10), (0x0205C9D8, 5), (0x0205CAAC, 6), (0x0205CAD0, 0), (0x0205CC4C, 4), (0x0205CF94, 7),
    (0x0205D02C, 5), (0x0205D038, 1), (0x0205D064, 1), (0x0205D0A0, 3),
]
LISTA = [  # lecturas y escrituras de la lista índice -> aid de *(0217AA18) con el índice en un registro
    0x0205AEA0, 0x0205AEF4, 0x0205D010, 0x0205D05C, 0x0205D08C,
    0x0203C900, 0x0203D2B0, 0x0204550C, 0x02066ADC, 0x02066B20, 0x020F8570, 0x020F8588, 0x02100898, 0x02100F1C,
    0x02101120,
]
OTROS = {
    0x0205A4E8: ("ldr r3, [pc, #0x18]", _cambia("R[0] = c8_copia16(R[0], R[1]); return;")),
    0x0205A7CC: ("add r0, r3, r0, lsl #1", _cambia("R[0] = c8_pkt16(R[3], R[0]);")),
    0x0205A804: ("lsl r0, r0, #1", _cambia("R[0] = c8_pkt16(R[2], R[0]) - R[2];")),
    0x0205ADD4: ("str r6, [r0, r7]", _cambia("wr32(c8_mla(R[9], 12u, R[0]), R[6]);")),
    0x0205B32C: ("push {r4, r5, r6, r7, r8, sb, sl, fp, lr}", _cambia("c8_puntos(c); return;")),
    # Rival sin noticias (0205B0F4, cada fotograma): se le da por perdido a los 300 fotogramas (5 s) o, si aún no ha
    # mandado nada (al empezar la carrera), a los 600 (10 s). En la DS todos cargan el circuito a la vez; un PC que
    # se atasca al cargar (prueba del 22/11: 15,5 s en vez de 3,3) llegaba tarde y lo echaban. Esa espera, a 30 s.
    0x0205B100: ("mov r4, #0x258", _cambia("R[4] = 1800u;")),
    # recepción (0205B504: aid de verdad, datos, largo)
    0x0205B504: ("push {r4, r5, r6, r7, lr}", _antes("c8_rx(R[0], R[2])")),
    0x0205B538: ("lsr r7, r5, #0x1e", _cambia("R[7] = g_c8_rx;")),
    0x0205B56C: ("lsl ip, ip, #0x1c", _cambia("R[12] &= 0xFFu;")),   # la máscara de rivales perdidos: el byte
    0x0205B574: ("lsr ip, ip, #0x1c", _cambia("R[12] &= 0xFFu;")),
    0x0205B578: ("add r5, r6, r5, lsr #30", _cambia("R[5] = c8_mla(g_c8_rx, 1u, R[6]);")),
    0x0205B590: ("add r5, ip, r5, lsr #30", _cambia("R[5] = c8_mla(g_c8_rx, 1u, R[12]);")),
    0x0205B5D4: ("lsr r6, r0, #0x1e", _cambia("R[6] = g_c8_rx;")),
    0x0205B684: ("lsr r0, r0, #0x1e", _cambia("R[0] = g_c8_rx;")),
    0x0205B6EC: ("lsr r1, r1, #0x1e", _cambia("R[1] = g_c8_rx;")),
    0x0205B78C: ("lsr ip, r0, #0x1e", _cambia("R[12] = g_c8_rx;")),
    0x0205B810: ("bl #0x214d1fc", _antes("c8_rx_ext(R[0], R[2])")),
    # el paquete de estado: la máscara de +73E (quién no ha acabado) en 8 bits (23-30 en vez de 23-26)
    0x0205BA30: ("and r1, r1, #0x7800000", _cambia("R[1] &= 0x7F800000u;")),
    0x0205BC90: ("and r1, r1, #0x7800000", _cambia("R[1] &= 0x7F800000u;")),
    0x0205BE0C: ("push {r4, r5, r6, r7, r8, sb, sl, fp, lr}", _cambia("c8_posiciones(c); return;")),
    0x0205C27C: ("addmi r0, r8, #4", _cambia("if (c->n) R[0] = R[8] + 8;")),
    # envío: la máscara de perdidos, el byte 2 entero; al de estado se le pega la cola
    0x0205C410: ("bic r3, r3, #0xf", _cambia("R[3] = 0;")),
    0x0205C414: ("and r2, r2, #0xf", _cambia("R[2] &= 0xFFu;")),
    0x0205C434: ("bl #0x2120340", _antes("c8_tx_ext(c)")),
    0x0205C50C: ("bl #0x214d168", _antes("c8_limpia()")),
    0x0205C82C: ("subhs r0, r6, #4", _cambia("if (c->c) R[0] = R[6] - 8;")),
    0x0205CD58: ("mov r1, #0x6c", _cambia("R[1] = 0x80;")),              # búfer del paquete: cabe la cola
    0x0205CE08: ("ldr r0, [pc, #0x1b8]", _antes("c8_inicia()")),
    0x0205D0C4: ("mov r1, #0xa", _cambia("R[1] = 0x20;")),               # tabla de jugadores *(0217AA18)
    # DEPURACIÓN: avisar cuando el juego pide memoria y no la hay (02036BEC y 02036B74 devuelven 0)
    0x02036C34: ("mov r0, ip", _antes("c8_sin_memoria(R[12], rd32(R[13] + 4), 0)")),
    0x02036BEC: ("stmdb sp!, {lr}", _antes("c8_pide(R[0], R[1])")),
    # Al empezar cada ronda (02123D6C) se pone a 0 el voto (+1E48) y +1D38 de cada jugador con "mul r2, r8, r6" y la
    # constante 0x44 cargada antes del bucle (online8.py no la vio): para los aids 4-7 se escribía detrás de las 4
    # fichas, fuera del control (memoria del montón de al lado), y su voto no se borraba nunca. Con el voto viejo,
    # las consolas que lo recibían antes de que votara de verdad elegían otro circuito y el grupo se partía.
    0x02123DE0: ("add r0, r0, r2", _cambia("R[0] = sombra_base(R[8], 0x44u, R[0]) + R[2];")),
    0x02123DF4: ("add r0, r0, r2", _cambia("R[0] = sombra_base(R[8], 0x44u, R[0]) + R[2];")),
    # Sala del online (pasos 5-10): cada jugador manda el mensaje de su paso a UN rival cada 3 fotogramas, por turnos,
    # y pasa al siguiente en cuanto le han llegado los de todos (02121580), aunque él no haya terminado su vuelta.
    # Con 4 la vuelta son 150 ms; con 8, 350: el rápido pasaba de paso sin mandar el suyo a algunos, que se
    # quedaban esperándolo (el grupo se partía: cada uno con otro circuito, o los echaban). Ahora, con más de 4,
    # no se pasa hasta haberlo mandado a todos (o8_enviado y o8_listo, wfc_servicios.c).
    0x02122C84: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02122E10: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02122FD4: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02123134: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x021232F4: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02123430: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x0212348C: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02123628: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02123690: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02123880: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02123970: ("blx #0x21a32a0", _antes("o8_enviado(R[0], R[1])")),
    0x02122E18: ("cmp r0, #0", _cambia("sub_f(c, o8_listo(R[0]), 0u);")),
    0x02122FDC: ("cmp r0, #0", _cambia("sub_f(c, o8_listo(R[0]), 0u);")),
    0x0212313C: ("cmp r0, #0", _cambia("sub_f(c, o8_listo(R[0]), 0u);")),
    0x021232FC: ("cmp r0, #0", _cambia("sub_f(c, o8_listo(R[0]), 0u);")),
    0x02123494: ("cmp r0, #0", _cambia("sub_f(c, o8_listo(R[0]), 0u);")),
    0x02123698: ("cmp r0, #0", _cambia("sub_f(c, o8_listo(R[0]), 0u);")),
    0x02123888: ("cmp r0, #0", _cambia("sub_f(c, o8_listo(R[0]), 0u);")),
    0x02123978: ("cmp r0, #0", _cambia("sub_f(c, o8_listo(R[0]), 0u);")),
    0x02036B74: ("push {r4, r5, r6, r7, r8, lr}", _antes("c8_pide(R[0], R[1])")),
    0x02036BD8: ("mov r0, r8", _antes("c8_sin_memoria(R[8], rd32(R[13] + 20), R[5])")),
    # votación del circuito (02121AF4): los empates van en 4 palabras de la pila; con 8 votos distintos se salía
    0x02121BD0: ("streq r5, [r1, r3, lsl #2]", _cambia("if (c->z) wr32(0x02905200u + R[3] * 4, R[5]);")),
    0x02121C58: ("ldr r4, [r1, r0, lsl #2]", _cambia("R[4] = rd32(0x02905200u + R[0] * 4);")),
    0x02121C60: ("str r4, [r0, #0xd0]", _antes("o8_elegido(R[4], R[3])")),  # DEPURACIÓN: los votos que se ven
    # huecos de kart de la carrera según el modo (02044940): el online (modo 5) tiene 4 (el Gran Premio, 8); de ahí
    # sale cuántos karts hay en carrera (021759C0+3D0, 02046968) y con eso las vueltas, los puestos y el marcador
    0x02044984: ("mov ip, #4", _cambia("R[12] = c8_karts_online();")),
}
THUMB_BUCLES = [(0x0202987A, 4),  # cmp r4, #4: la máscara de conectados que se pasa a 0205CFD4
                (0x02029742, 5),  # 020296F4: configuración de la carrera <- *(0217B488)+20 (personaje, kart...)
                (0x020297A6, 5),  # 02029758: *(0217B488)+20 <- configuración
                (0x02029802, 5)]  # 020297BC: huecos de kart desde la configuración (los que sobran, ausentes)
# *(0217B488)+20 + i*12 (i de 0 a 3; detrás hay otros campos): el i >= 4, a memoria nueva (c8_b488)
THUMB_OTROS = {
    0x0202971C: (0x1880, "R[0] = c8_b488(R[0], R[5]);"),        # adds r0, r0, r2 (r2 = aid * 12)
    0x02029726: (0x1880, "R[0] = c8_b488(R[0], R[5]);"),
    0x02029732: (0x1880, "R[0] = c8_b488(R[0], R[5]);"),
    0x02029784: (0x189B, "R[3] = c8_b488(R[3], R[2] / 12u);"),  # adds r3, r3, r2 (r2 = orden * 12)
    0x02029790: (0x189B, "R[3] = c8_b488(R[3], R[2] / 12u);"),
    0x0202979C: (0x1889, "R[1] = c8_b488(R[1], R[2] / 12u);"),  # adds r1, r1, r2
    # pantalla de votación del circuito (escena *(02174E28)): tiene 4 huecos para los votos (0202AC08) y guarda en
    # +B8 el número de jugadores, que recorren 0202B100 y 0202B3F4 con fichas de la escena y tablas fijas de 4: con
    # más, se pisaba la escena y a veces ese jugador no llegaba a votar. Se enseñan los 4 primeros.
    0x0202ABB8: (0x6008, "wr32(R[1], R[0] < 4u ? R[0] : 4u);"),  # str r0, [r1]
    # Pantalla final (VICTORIA / DERROTA, 02033530: una ficha por jugador; estructura *(02174E60): +D8 jugadores,
    # +E0 modo (3 = online), 12 bytes por jugador desde +E0: +E8 puntos, +EC puesto). En el online se salta la
    # ficha del que tiene 0 puntos: con 4 jugadores el último siempre suma algo, pero con 8 el último de cada carrera
    # se lleva 0 y su ficha no salía. Con más de 4 jugadores salen todas.
    0x0203356C: (0x2800, "sub_f(c, R[0] | (rd32(R[2] - 8u) > 4u ? 1u : 0u), 0u);"),  # cmp r0, #0 (r2 = +E0)
    # La votación con más de 4: las franjas de los jugadores 5-8 (runtime/carrera8.c). Al empezar la escena
    # (0202AB2C), cada fotograma al acabar 0202B100 y al salir el circuito elegido (0202B2BC).
    0x0202AB2E: (0xB093, "c8_votos_ini(); R[13] -= 0x4Cu;"),    # sub sp, #0x4c
    0x0202B246: (0xB00D, "c8_votos(c); R[13] += 0x34u;"),       # add sp, #0x34
    0x0202B2BE: (0xB089, "c8_votos_final(); R[13] -= 0x24u;"),  # sub sp, #0x24
}


def _texto(i):
    return (i.mnemonic + " " + i.op_str).strip()


def parches(img):
    """img: recomp.Image con el arm9. Devuelve ({dirección: (condición, código)}, cuenta)."""
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM  # solo aquí: sin ella se usa tools/parches8.json
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

    def ins(a):
        if not img.has(a, 4):
            return None
        r = list(md.disasm(img.u32(a).to_bytes(4, "little"), a))
        return r[0] if r else None

    res, mal = {}, []

    def mira(a, esperado):
        i = ins(a)
        t = _texto(i) if i else "?"
        if t != esperado:
            mal.append(f"{a:08X}: '{t}' (se esperaba '{esperado}')")
            return False
        return True

    for a, txt, d, i, s, b in MLA:
        if mira(a, txt):
            res[a] = _cambia(f"R[{d}] = c8_mla(R[{i}], 0x{s:X}u, R[{b}]);")
    for a, txt, d, i, s, b in MLA_EQ:
        if mira(a, txt):
            res[a] = _cambia(f"if (c->z) R[{d}] = c8_mla(R[{i}], 0x{s:X}u, R[{b}]);")
    for a, txt, d, i, s in MUL:
        if mira(a, txt):
            res[a] = _cambia(f"R[{d}] = c8_mul(R[{i}], 0x{s:X}u);")
    for a, r in BUCLES:
        if mira(a, f"cmp {['r0','r1','r2','r3','r4','r5','r6','r7','r8','sb','sl','fp','ip'][r]}, #4"):
            res[a] = ("1", f"sub_f(c, R[{r}], 8u);")
    regs = {f"r{k}": k for k in range(13)}
    regs.update({"sb": 9, "sl": 10, "fp": 11, "ip": 12})
    for a in LISTA:
        i = ins(a)
        m = i and re.match(r"(ldrsb|ldrb|strb) (\w+), \[(\w+), (\w+)\]$", _texto(i))
        if not m or m.group(2) not in regs or m.group(3) not in regs or m.group(4) not in regs:
            mal.append(f"{a:08X}: '{_texto(i) if i else '?'}' (se esperaba ldrb/ldrsb/strb rX, [rB, rI])")
            continue
        t, b, x = regs[m.group(2)], regs[m.group(3)], regs[m.group(4)]
        ad = f"c8_lista(R[{b}], R[{x}])"
        res[a] = _cambia({"ldrsb": f"R[{t}] = (uint32_t)(int32_t)(int8_t)rd8({ad});",
                          "ldrb": f"R[{t}] = rd8({ad});", "strb": f"wr8({ad}, R[{t}]);"}[m.group(1)])
    for a, (txt, p) in OTROS.items():
        if mira(a, txt):
            res[a] = p
    for a, r in THUMB_BUCLES:
        if img.has(a, 2) and img.u16(a) == 0x2800 | (r << 8) | 4:
            res[a] = ("1", f"sub_f(c, R[{r}], 8u);")
        else:
            mal.append(f"{a:08X}: no es 'cmp r{r}, #4' (Thumb)")
    for a, (h, codigo) in THUMB_OTROS.items():
        if img.has(a, 2) and img.u16(a) == h:
            res[a] = _cambia(codigo)
        else:
            mal.append(f"{a:08X}: no es {h:04X} (Thumb)")
    if mal:  # otra ROM u otra versión: mejor nada que la mitad
        return {}, {"mal": mal}
    return res, {"sitios": len(res)}


if __name__ == "__main__":
    import json, os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from recomp import Image
    ext = sys.argv[1]
    info = json.load(open(os.path.join(ext, "info.json")))
    a9 = open(os.path.join(ext, "arm9.bin"), "rb").read()
    img = Image()
    img.add(info["arm9_ram"], a9[:info["module_params"]["autoload_start"] - info["arm9_ram"]])
    p, c = parches(img)
    print(c)
