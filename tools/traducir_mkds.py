"""Traduce el código de Mario Kart DS (lo extraído con nds_rom.py) a C.

    python tools/traducir_mkds.py   -> generado/mkds/*.c (ARM9) y generado/mkds7/*.c (ARM7)

De momento solo el código fijo. Los overlays del ARM9 van después:
comparten direcciones entre sí y necesitan su propio nombre por overlay.
"""

import json
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import recomp  # noqa: E402
from recomp import Image, Recomp  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def entradas_extra(nombre):
    out = []
    ruta = os.path.join(RAIZ, nombre)
    if os.path.exists(ruta):
        for l in open(ruta):
            l = l.strip()
            if l:
                out.append((int(l[2:], 16), True) if l.startswith("T:") else (int(l, 16), False))
    return out


def traduce(nombre, img, entries, hooks, carpeta, escribir=True, **kw):
    t0 = time.time()
    print(f"{nombre}:")
    parches = kw.pop("parches", None)
    rc = Recomp(img, entries, hooks, **kw)
    if parches:
        rc.parches = parches
    rc.discover(log=lambda m: print("  " + m), prologos=True)
    thumb = sum(1 for k in rc.funcs if k[1])
    print(f"  ARM: {len(rc.funcs) - thumb} funciones, Thumb: {thumb}")
    if escribir:
        files = rc.write(os.path.join(RAIZ, "generado", carpeta))
        print(f"  {len(files)} archivos C en generado/{carpeta} ({time.time() - t0:.0f} s)")
    return rc


def puentes(d, ram):
    """Funciones puente ARM sin push lr (ldr ip,=destino ... bx ip) que solo se llaman por puntero.
    Las de las Misiones (overlay 1) no las encontraba ninguna búsqueda. Solo cuentan si van justo
    detrás de datos o de otro salto, para no partir una función más grande."""
    res = set()
    for o in range(4, len(d) - 16, 4):
        if struct.unpack_from("<I", d, o)[0] & 0xFFFFF000 != 0xE59FC000:
            continue
        antes = struct.unpack_from("<I", d, o - 4)[0]
        if antes >> 28 == 0xE and antes & 0x0FFFFFF0 != 0x012FFF10:
            continue
        sig = struct.unpack_from("<3I", d, o + 4)
        if 0xE12FFF1C in sig and all(w >> 28 == 0xE for w in sig[:sig.index(0xE12FFF1C)]):
            res.add((ram + o, False))
    return res


# Conexión Wi-Fi de Nintendo (overlay 0)
PARCHES_O0 = {
    0x021A32A2: ("traza_o8(1, R[0], R[1], R[2])", ""),  # DEPURACIÓN online de 8: DWC_SendReliable(aid, datos, largo)
    0x021A3266: ("traza_o8(2, R[0], R[1], R[2])", ""),  # DEPURACIÓN: DWC_SetRecvBuffer(aid, búfer, largo)
    0x0218E424: ("traza_soc(1, R[0], R[1], R[2])", ""),  # traza: los envíos que fallan (wfc_servicios.c)
    0x0218E428: ("traza_soc(0, R[0], R[1], R[2])", ""),  # traza: lo que devuelve
    # SOC_SendTo con un socket que no espera: si el hilo de envío del socket aún está con lo anterior (su mutex,
    # OS_TryLockMutex), devuelve -6 y lo que se quería mandar se pierde. GameSpy manda cada mensaje al servidor de
    # listas en dos trozos (cabecera de 9 bytes y datos) y no mira si el segundo falla: la conexión se queda con una
    # cabecera sin datos y todo lo que viene detrás se lee mal. Con 4 jugadores el anfitrión manda 3 mensajes seguidos
    # y casi nunca choca; con 5 o más, el 4.º se pierde siempre y el grupo se deshace a los 36 s. Aquí espera al mutex
    # (OS_LockMutex), como haría un socket que sí espera.
    0x021A82FA: ("1", "R[14] = 0x021A82FFu; A_0200ED34(c); c->func = 0x021A8269u; R[0] = 1;"),
    # Y si en el búfer de envío no cabe (021A813C), sin esperar también devuelve -6: que espere a que haya sitio y lo
    # mande todo, como con un socket que espera (r1 = 1 es lo que pone ese camino, en 021A831A).
    0x021A830E: ("1", "R[1] = 1;"),
    # Y la orden al hilo del socket va a una cola (OS_SendMessage en 021A701C, sin esperar si la orden no lo pide): si
    # la cola está llena la orden se tira y también da -6. Que espere a que haya hueco en la cola (no a que se mande).
    0x021A701A: ("1", "R[1] = R[4]; R[2] = 1;"),
    0x0219BDCA: ("1", "R[0] = 7;"),  # hasta 8 jugadores: el DWC recibe los demás que caben (el juego pide 3)
    # La búsqueda de partida puede empezar con el servidor de listas aún ocupado por un mensaje a otra DS: da el error
    # 3 (sbe_connecterror), que cierra la partida. Con 4 jugadores casi no pasa porque el anfitrión termina antes;
    # no hace daño: se vuelve a buscar en la siguiente vuelta.
    0x021A1016: ("R[0] == 3", "R[0] = 0; R[13] += 0x1B4;"),
    0x0219E596: ("R[0] == 3", "R[4] = 0;"),
    # La sala de espera con más de 4 (runtime/carrera8.c, c8_sala): la escena se queda con 3 rivales (con 7 escribía la
    # lista de aids y sus marcas fuera de sitio y pisaba el número de rivales, +30), y al llenar sus fichas se hacen
    # las demás (la tuya y las de los rivales 4-7), que video.c pone en dos columnas de 4.
    0x02183D50: ("1", "{ extern void c8_sala_cuenta(uint32_t, uint32_t); c8_sala_cuenta(R[0], R[1]); }"),  # str r1, [r0, #0x30]
    0x02183D70: ("1", "{ extern void c8_sala_aid(uint32_t, uint32_t, uint32_t); c8_sala_aid(R[4], R[5], R[0]); }"),  # strb r5, [r0]
    0x02183D78: ("1", "if (R[4] < 3u) wr32(R[1] + 0x24u, R[0]);"),  # str r0, [r1, #0x24]
    0x02183E98: ("1", "{ extern void c8_sala(Cpu *); c8_sala(c); } R[1] = 0; c->n = 0; c->z = 1;"),  # movs r1, #0
    0x02183B82: ("1", "{ extern void c8_sala_cuenta_marca(void); c8_sala_cuenta_marca(); } R[13] -= 0x6Cu;"),  # sub sp, #0x6c
}


def overlays(ext, info, fijas, img9=None, escribir=True):
    """Cada overlay se traduce aparte (nombres A_o0_..., tabla con firmas). Devuelve los destinos de sus llamadas
    que caen en el código fijo (img9) y que no son funciones suyas (fijas)."""
    ovs = [ov for ov in info["overlays9"]]
    datos = {}
    for ov in ovs:
        with open(os.path.join(ext, f"overlay9_{ov['id']}.bin"), "rb") as f:
            datos[ov["id"]] = f.read()
    faltan = entradas_extra("faltan.txt")
    cruzadas = {ov["id"]: set() for ov in ovs}
    for pasada in range(2):
        rcs = {}
        for ov in ovs:
            n, ram, d = ov["id"], ov["ram"], datos[ov["id"]]
            img = Image()
            img.add(ram, d)
            entries = set(cruzadas[n])
            # tabla de inicializadores estáticos (punteros a función)
            for a in range(ov["sinit_start"], ov["sinit_end"], 4):
                if ram <= a < ram + len(d) - 3:
                    v = struct.unpack_from("<I", d, a - ram)[0]
                    entries.add((v & ~1, True) if v & 1 else (v, False))
            entries |= puentes(d, ram)
            debiles = {k for k in faltan if ram <= k[0] < ram + len(d) and img.has(k[0], 2)}
            entries = {k for k in entries if img.has(k[0], 2)}
            # Misiones (overlay 1): 0219F3A4 calcula hasta qué nivel está abierto (9 misiones superadas abren el
            # siguiente); con todo desbloqueado, todos
            # y 021A0E34 si el jefe del nivel está abierto (las 8 misiones superadas)
            ganchos = {(0x0219F3A4, True): ("truco_niveles_mision", False, "si"),
                       (0x021A0E34, True): ("truco_jefe_mision", False, "si")} if n == 1 else None
            if n == 0:  # Conexión Wi-Fi de Nintendo: cada cambio de fase del WCM (021A57FC), para depurar
                ganchos = {(0x021A57FC, True): ("traza_wcm_fase", False, "si")}
                # DEPURA_O0="021A6974,021A6ABC": apuntar cada llamada a esas funciones Thumb (MKDS_WIFI_LOG)
                for x in os.environ.get("DEPURA_O0", "").split(","):
                    if x:
                        ganchos[(int(x, 16), True)] = ("traza_llamada", False, "si")
            rcs[n] = traduce(f"overlay {n}", img, sorted(entries), ganchos, f"mkds_o{n}", escribir=False,
                             prefix=f"_o{n}", disp="dispatch", external=fijas, firmas=True,
                             debiles=debiles, parches=PARCHES_O0 if n == 0 else None)
        # llamadas de un overlay a otro: entradas para el destino en la segunda pasada
        nuevas = False
        for n, rc in rcs.items():
            for k in rc.fuera:
                for ov in ovs:
                    if ov["id"] != n and ov["ram"] <= k[0] < ov["ram"] + len(datos[ov["id"]]):
                        if k not in cruzadas[ov["id"]]:
                            cruzadas[ov["id"]].add(k)
                            nuevas = True
        if not nuevas:
            break
    hacia_fijo = {k for rc in rcs.values() for k in rc.fuera if img9 and img9.has(k[0], 2) and k not in fijas}
    if not escribir:
        return hacia_fijo
    usados = []
    for n, rc in rcs.items():
        if not rc.funcs:
            continue
        rc.write(os.path.join(RAIZ, "generado", f"mkds_o{n}"))
        usados.append(n)
    # registro para el runtime (cpu.c: buscar_ov)
    lineas = ['#include "cpu.h"\n']
    for n in usados:
        lineas.append(f"extern const FuncEntryOv g_funcs_o{n}[];\nextern const size_t g_nfuncs_o{n};\n")
    lineas.append("\nconst TablaOv g_overlays[] = {\n")
    for n in usados:
        lineas.append(f"    {{g_funcs_o{n}, &g_nfuncs_o{n}}},\n")
    if not usados:
        lineas.append("    {0, 0},\n")
    lineas.append(f"}};\nconst size_t g_noverlays = {len(usados)};\n")
    Recomp._save(os.path.join(RAIZ, "generado", "mkds", "overlays.c"), "".join(lineas))
    print(f"overlays traducidos: {usados}")
    return hacia_fijo


def arm9(ext, info, extra=(), escribir=True):
    with open(os.path.join(ext, "arm9.bin"), "rb") as f:
        arm9 = f.read()
    ram = info["arm9_ram"]
    img = Image()
    img.add(ram, arm9[:info["module_params"]["autoload_start"] - ram])
    for a in info["autoloads"]:  # ITCM y DTCM, en la dirección donde se ejecutan
        img.add(a["ram"], arm9[a["offset"]:a["offset"] + a["size"]])
    hooks = {  # funciones del SDK que se sustituyen por versiones del runtime
        (0x0200E6EC, False): ("hle_save_context", False),  # OS_SaveContext
        (0x0200E738, False): ("hle_load_context", False),  # OS_LoadContext
        (0x0200E688, False): ("hle_init_context", False, "antes"),  # OS_InitContext
        # truco TODO_DESBLOQUEADO (lo mismo que los códigos Action Replay de desbloqueo)
        (0x02056DEC, True): ("truco_desbloqueado", False, "si"),   # ¿está desbloqueado X?
        (0x02056DAC, True): ("truco_cilindradas", False, "si"),    # cilindrada más alta (4 = espejo)
        # multijugador: el intercambio de cada fotograma en carrera, con adelanto (runtime/wifi.c)
        (0x021450EC, False): ("gancho_ds_empieza", False, "si"),   # WM_StartDataSharing
        (0x02144C6C, False): ("gancho_ds_paso", False, "si"),      # WM_StepDataSharing
    }
    entries = [(info["arm9_entry"], False)]
    parches = {
        0x021189D6: ("g_trucos & 1", "R[0] = 1;"),  # estado de cada copa: desbloqueada
        # Online: el montón de 256 KB del DWC (T_0212055C) no da para 8 jugadores y no se puede agrandar porque lo que se
        # le quita a la RAM lo necesita la carrera. Lo que se pide al buscar partida (sockets, GameSpy, lo que crece con
        # los jugadores; g_dwc_extra, wfc_servicios.c) va a un montón aparte en la memoria nueva (memoria.c); lo de antes
        # sigue en la RAM de la DS, porque el Wi-Fi y la conexión no funcionan con sus búferes fuera.
        0x02120580: ("!g_monton_gs",
                     "R[0] = 0x02800000u; R[1] = 0x100000u; R[2] = 1; R[14] = 0x02120581u; A_02017988(c); "
                     "c->func = 0x0212055Du; g_monton_gs = R[0]; R[1] = 0x0217D384u; R[2] = 1;"),
        0x0212001C: ("g_dwc_extra && g_monton_gs", "R[0] = g_monton_gs;"),
        0x0211FFDC: ("R[5] >= 0x02800000u", "R[0] = g_monton_gs;"),
    }
    p8 = parches8(img)
    parches = {**p8, **parches}
    return traduce("ARM9", img, entries, hooks, "mkds", escribir=escribir, parches=parches,
                   debiles=set(entradas_extra("faltan.txt")) | set(extra))


def parches8(img):
    """Los parches del online de 8 (tools/online8.py: la sombra del control del online; tools/carrera8.py: la carrera).
    Para encontrar y comprobar los sitios desensamblan con capstone, que el launcher no instala: donde está, se sacan y
    se guardan en tools/parches8.json (solo nuestro código C y una huella del ARM9, nada del juego); donde no, se usan
    los guardados si la huella es la misma (la misma ROM). Si no cuadra, el online se queda en 4."""
    import hashlib
    h = hashlib.sha256()
    for s, d in sorted(img.segs):
        h.update(s.to_bytes(4, "little") + d)
    huella = h.hexdigest()
    ruta = os.path.join(RAIZ, "tools", "parches8.json")
    try:
        import capstone  # noqa: F401
    except ImportError:
        try:
            with open(ruta, encoding="utf-8") as f:
                g = json.load(f)
        except OSError:
            g = {}
        if g.get("huella") != huella:
            print("  online de 8: sin capstone ni parches guardados para esta ROM; el online se queda en 4")
            return {}
        print(f"  online de 8 y carrera de 8: {len(g['parches'])} parches guardados (tools/parches8.json)")
        return {int(a, 16): tuple(v) for a, v in g["parches"].items()}
    import online8
    import carrera8
    p8, cuenta8 = online8.parches(img)
    print(f"  online de 8: {cuenta8}")
    pc8, cuentac8 = carrera8.parches(img)
    print(f"  carrera de 8: {cuentac8}")
    todos = {**p8, **pc8}
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"huella": huella, "parches": {f"{a:08X}": list(v) for a, v in sorted(todos.items())}}, f,
                  ensure_ascii=False, indent=0)
    return todos


def arm7(ext, info):
    with open(os.path.join(ext, "arm7.bin"), "rb") as f:
        arm7 = f.read()
    ram = info["arm7_ram"]
    img = Image()
    img.add(ram, arm7)
    # El arranque del ARM7 copia trozos a su WRAM, a la VRAM que le presta el
    # ARM9 y a 0x027E0000. La tabla (inicio lista, fin lista, datos) está en
    # el literal que usa la rutina de copia (0x02380198 en MKDS).
    lista, fin, datos = struct.unpack_from("<3I", arm7, 0x198)
    while lista < fin:
        dest, tam, bss = struct.unpack_from("<3I", arm7, lista - ram)
        img.add(dest, arm7[datos - ram:datos - ram + tam])
        print(f"  ARM7: {tam} bytes de código/datos en {dest:08X}")
        datos += tam
        lista += 12
    hooks = {
        (0x037F96DC, False): ("hle_save_context", False),  # OS_SaveContext
        (0x037F9710, False): ("hle_load_context", False),  # OS_LoadContext
        (0x037F9678, False): ("hle_init_context", False, "antes"),  # OS_InitContext
    }
    entries = [(info["arm7_entry"], False)]
    recomp.VIEJO = set(x for x in os.environ.get("VIEJO7", "").split(",") if x)
    if recomp.VIEJO:
        print(f"  (ARM7 con lo de antes en: {sorted(recomp.VIEJO)})")
    traduce("ARM7", img, entries, hooks, "mkds7", prefix="7", armv4=True, debiles=entradas_extra("faltan7.txt"))


def main():
    ext = os.path.join(RAIZ, "extraido")
    with open(os.path.join(ext, "info.json")) as f:
        info = json.load(f)
    # Funciones del código fijo a las que solo llama un overlay (BL de un overlay al código fijo): la traducción
    # del código fijo no las ve. Antes faltaban y cerraban el juego al usarlas (el editor de escudo al guardar,
    # 020CA688). Se traducen los overlays para saber cuáles son y el código fijo otra vez con ellas, hasta que no
    # salga ninguna nueva (al añadir una, otra que antes era función puede quedar dentro de ella)
    extra = set()
    rc9 = arm9(ext, info, escribir=False)
    for _ in range(4):
        nuevas = overlays(ext, info, set(rc9.funcs), rc9.img, escribir=False) - extra
        if not nuevas:
            break
        extra |= nuevas
        print(f"  {len(extra)} funciones del código fijo que solo llaman los overlays: otra vez el ARM9 "
              f"({', '.join(('T:' if t else '') + f'{a:08X}' for a, t in sorted(extra))})")
        rc9 = arm9(ext, info, extra=extra, escribir=False)
    rc9.write(os.path.join(RAIZ, "generado", "mkds"))
    falta = overlays(ext, info, set(rc9.funcs), rc9.img)
    if falta:
        print(f"  (aún sin traducir, llamadas desde overlays: {sorted(falta)})")
    arm7(ext, info)


if __name__ == "__main__":
    main()
