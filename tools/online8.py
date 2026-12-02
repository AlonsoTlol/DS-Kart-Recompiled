"""Online de 8 por el menú Wi-Fi: parches para el código del online del juego (arm9, 0211F000-02125000).

El control del online (*(0217D384), "Net") tiene varias tablas por jugador pensadas para 4 (fichas de 0x244 en +21C,
de 0x44 en +1D30 y +1E40, de 0x18...): con un 5.º jugador se pisan los campos de detrás. En vez de mover cada tabla,
hay una copia "sombra" del control en memoria nueva (SOMBRA, wfc_servicios.c): el jugador i >= 4 va a la sombra, al
sitio donde estaría el jugador i - 4. Así las tablas de 8 caben sin tocar la forma del control.

Lo que se parchea (todo con comprobación al ejecutar, sombra_* en wfc_servicios.c):
  - mla rd, ri, rs, rb (ri * tamaño + base): si la base está dentro del control y ri va de 4 a 7, a la sombra.
  - mul rd, ri, rs con un tamaño fijo: el producto se ajusta en las instrucciones de después que lo suman a algo del
    control (add con dos registros, o ldr/str con registro de desplazamiento).
  - Los borrados (MI_CpuFill8, 0214D168) de trozos del control: borran también lo mismo en la sombra.
"""
import re
import sys


DESDE, HASTA = 0x0211F000, 0x02125000
REGS = {f"r{i}": i for i in range(13)}
REGS.update({"sb": 9, "sl": 10, "fp": 11, "ip": 12, "sp": 13, "lr": 14})
CONDS = {"": "1", "eq": "c->z", "ne": "!c->z"}
MEMSET = 0x0214D168


def _r(x):
    return REGS.get(x.strip())


def parches(img):
    """img: recomp.Image con el arm9. Devuelve {dirección: (condición, código)} y un resumen."""
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM  # solo aquí: sin ella se usa tools/parches8.json
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    ins = []
    for a in range(DESDE, HASTA, 4):
        if not img.has(a, 4):
            ins.append((a, None, ""))
            continue
        b = img.u32(a).to_bytes(4, "little")
        r = list(md.disasm(b, a))
        ins.append((a, r[0].mnemonic if r else None, r[0].op_str if r else ""))
    res, cuenta = {}, {"mla": 0, "mul": 0, "uso": 0, "borrado": 0, "sin": 0}

    def cond_de(mn, base):
        c = mn[len(base):]
        c = c[:-1] if c.endswith("s") and base in ("mul", "mla") and len(c) % 2 == 1 else c
        return CONDS.get(c)

    def constante(k, reg):  # "mov reg, #imm" en las 8 instrucciones de antes (sin que se cambie reg entre medias)
        for j in range(k - 1, max(-1, k - 9), -1):
            _, mn, op = ins[j]
            if mn is None:
                return None
            m = re.match(r"(\w+), #(0x[0-9a-f]+|\d+)$", op)
            if mn == "mov" and m and _r(m.group(1)) == reg:
                return int(m.group(2), 0)
            if op.split(",")[0].strip() and _r(op.split(",")[0]) == reg and not mn.startswith(("str", "cmp", "tst", "b")):
                return None
        return None

    for k, (a, mn, op) in enumerate(ins):
        if mn is None:
            continue
        if mn.startswith("mla") and not mn.startswith("mlas"):
            c = cond_de(mn, "mla")
            ops = [_r(x) for x in op.split(",")]
            if c is None or None in ops or len(ops) != 4:
                cuenta["sin"] += 1
                continue
            d, i, s, b = ops
            res[a] = ("1", f"if ({c}) R[{d}] = R[{i}] * R[{s}] + sombra_base(R[{i}], R[{s}], R[{b}]);")
            cuenta["mla"] += 1
        elif mn.startswith("mul") and not mn.startswith("muls"):
            c = cond_de(mn, "mul")
            ops = [_r(x) for x in op.split(",")]
            if c is None or None in ops or len(ops) != 3:
                cuenta["sin"] += 1
                continue
            d, i, s = ops
            tam = constante(k, s) or constante(k, i)
            if not tam or tam < 8:
                continue
            cuenta["mul"] += 1
            # usos del producto hasta que rd se cambie (como mucho 24 instrucciones)
            for j in range(k + 1, min(len(ins), k + 25)):
                a2, mn2, op2 = ins[j]
                if mn2 is None:
                    break
                partes = [x.strip() for x in re.split(r",(?![^\[]*\])", op2)]
                m = re.match(r"\[(\w+), (\w+)\]$", partes[-1]) if mn2.startswith(("ldr", "str")) else None
                if m and _r(m.group(2)) == d and _r(m.group(1)) is not None:
                    res.setdefault(a2, (f"sombra_ajusta(&R[{d}], R[{_r(m.group(1))}], 0x{tam:X}u)", ""))
                    cuenta["uso"] += 1
                elif mn2 == "add" and len(partes) == 3 and _r(partes[1]) is not None and _r(partes[2]) is not None \
                        and d in (_r(partes[1]), _r(partes[2])):
                    otro = _r(partes[2]) if _r(partes[1]) == d else _r(partes[1])
                    res.setdefault(a2, (f"sombra_ajusta(&R[{d}], R[{otro}], 0x{tam:X}u)", ""))
                    cuenta["uso"] += 1
                destino = _r(partes[0]) if partes and not mn2.startswith(("str", "cmp", "tst", "b")) else None
                # una llamada (bl/blx a una dirección fija) no toca r4-r11: el producto sigue valiendo detrás
                # (021219C0 hace aid * 0x44 en r9, llama a 02029930 y luego lee la ficha con r9)
                # (no con fichas de 0x18: son de la configuración de la carrera, que ya tiene 8 y no va a la sombra)
                llamada = mn2 in ("bl", "blx") and partes and partes[0].startswith("#") and 4 <= d <= 11 \
                    and tam != 0x18
                if destino == d or (mn2.startswith(("b", "pop", "ldm")) and not llamada):
                    break
        elif mn == "bl" and op == f"#0x{MEMSET:x}":
            res[a] = ("sombra_borra(R[0], R[1], R[2])", "")
            cuenta["borrado"] += 1
        else:
            m = re.match(r"(ldrsb|ldrb|ldr|strb|str)(eq|ne)?$", mn)
            mo = re.match(r"(\w+), \[(\w+), #(0x[0-9a-f]+)\]$", op)
            if m and mo and int(mo.group(3), 16) in TABLAS_PEQUENAS and _r(mo.group(1)) is not None \
                    and _r(mo.group(2)) is not None:
                tam = TABLAS_PEQUENAS[int(mo.group(3), 16)]
                t, n, imm = _r(mo.group(1)), _r(mo.group(2)), int(mo.group(3), 16)
                ad = f"sombra_dir(R[{n}] + 0x{imm:X}u, 0x{TABLA_DE[imm]:X}u, {tam})"
                cuerpo = {"ldrsb": f"R[{t}] = (uint32_t)(int32_t)(int8_t)rd8({ad});",
                          "ldrb": f"R[{t}] = rd8({ad});", "ldr": f"R[{t}] = rd32({ad});",
                          "strb": f"wr8({ad}, R[{t}]);", "str": f"wr32({ad}, R[{t}]);"}[m.group(1)]
                res[a] = ("1", f"if ({CONDS[m.group(2) or '']}) {{ {cuerpo} }}")
                cuenta["tabla"] = cuenta.get("tabla", 0) + 1
    res[0x02121F50] = ("traza_o8(3, R[0], R[1], R[2])", "")  # DEPURACIÓN: el juego recibe (aid, datos, largo)
    # Pruebas: MKDS_O8_MIN=N hace que la búsqueda espere a N jugadores (DWC_SetMatchingOption MIN_COMPLETE: el
    # juego pone 2 en +18E1, en 021212CC y 021212FC)
    res[0x021212CC] = ("1", "R[2] = o8_minimo();")
    res[0x021212FC] = ("1", "R[2] = o8_minimo();")
    # y MKDS_O8_ESPERA=ms, el tiempo hasta cerrar el grupo con los que haya (+18E4: 1 o 60000)
    res[0x021212E0] = ("1", "wr32(R[0] + 0x8E4u, o8_espera(R[3]));")
    res[0x02121314] = ("1", "wr32(R[0] + 0x8E4u, o8_espera(R[1]));")
    # Búferes de recepción de la carrera: +1C + aid * 0x80 (con desplazamiento, no con mul), DWC_SetRecvBuffer
    res[0x02122CF4] = ("1", "R[1] = sombra_base(R[6], 0x80u, R[1]) + (R[6] << 7);")
    for a, reg in BUCLES_DE_4:  # cmp rX, #4 que recorren a los jugadores: hasta 8
        res[a] = ("1", f"sub_f(c, R[{reg}], 8u);")
    # El mensaje 7 (antes de la carrera) lleva en la ficha de cada uno dos listas de 4 con +40 y +44 de cada jugador
    # (02122E70 las rellena; 0212145C las compara con las propias y, si no cuadran, corta). Con 5 o más, el 5.º se
    # sale de la lista y pisa el campo de detrás, y la comprobación falla a veces: solo se miran los 4 primeros.
    for a in (0x02121508, 0x02122ED0):  # cmp r6, r0 (r0 = jugadores)
        if img.has(a, 4) and img.u32(a) == 0xE1560000:
            res[a] = ("1", "sub_f(c, R[6], R[0] < 4u ? R[0] : 4u);")
    return res, cuenta


# Tablas pequeñas por jugador (4 elementos) que el juego indexa sumando el aid a la dirección: el desplazamiento
# inmediato de la instrucción -> tamaño del elemento; TABLA_DE: dónde empieza la tabla en el control
TABLAS_PEQUENAS = {0xF4E: 1, 0x4E: 1, 0x984: 4}   # +1F4E (orden de cada jugador, -1 si no está), +1984 (palabras)
TABLA_DE = {0xF4E: 0x1F4E, 0x4E: 0x1F4E, 0x984: 0x1984}
BUCLES_DE_4 = [(0x02122714, 8), (0x02122760, 3), (0x021227C0, 12)]  # +1F4E


if __name__ == "__main__":
    sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
    import json, os
    from recomp import Image
    ext = sys.argv[1]
    info = json.load(open(os.path.join(ext, "info.json")))
    a9 = open(os.path.join(ext, "arm9.bin"), "rb").read()
    img = Image()
    img.add(info["arm9_ram"], a9[:info["module_params"]["autoload_start"] - info["arm9_ram"]])
    p, c = parches(img)
    print(c)
    for a in sorted(p)[:400]:
        print(f"{a:08X} {p[a]}")
