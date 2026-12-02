# Actualizaciones del launcher de Linux y macOS (launcher/lanzador.cpp). Va con curl, que ya usa el juego para el online.
#   python3 linux/actualiza.py mira         -> "versión url" si hay una más nueva en GitHub; si no, nada
#   python3 linux/actualiza.py instala url  -> baja el zip y lo copia aquí, sin tocar lo del usuario
# En el AppImage (APPIMAGE es su ruta) se baja el AppImage nuevo y sustituye al que se ha abierto.
import json, os, platform, shutil, subprocess, sys, zipfile

REPO = "AlonsoTlol/DS-Kart-Recompiled"
DEL_USUARIO = {"rom", "ajustes.ini", "partida.sav", "repeticiones", "build"}


APPIMAGE = os.environ.get("APPIMAGE") if os.environ.get("DSKART_APPDIR") else None


def numeros(v):
    return tuple(int(x) for x in v.split(".") if x.isdigit())


def ultima_por_la_web():
    """La última versión por la página normal (github.com/.../releases/latest lleva a .../tag/vX.Y.Z) y la dirección
    de nuestro archivo, que siempre se llama igual. La API de GitHub solo deja 60 consultas por hora a cada conexión
    sin cuenta: pasadas, no se veían las versiones nuevas (1.1.0)."""
    r = subprocess.run(["curl", "-sI", "-m", "15", "https://github.com/%s/releases/latest" % REPO],
                       capture_output=True, check=True)
    for linea in r.stdout.decode("latin-1").splitlines():
        if linea.lower().startswith("location:") and "/tag/" in linea:
            tag = linea.strip().rsplit("/tag/", 1)[1].lstrip("v")
            if APPIMAGE:
                nombre = "DS-Kart-Recompiled-v%s-x86_64.AppImage" % tag
            elif platform.system() == "Darwin":
                nombre = "DS-Kart-Recompiled-Mac-v%s.zip" % tag
            else:
                nombre = "DS-Kart-Recompiled-Linux-v%s.zip" % tag
            return tag, "https://github.com/%s/releases/download/v%s/%s" % (REPO, tag, nombre)
    return None, None


def ultima_por_la_api():
    r = subprocess.run(["curl", "-fsSL", "-m", "15", "https://api.github.com/repos/%s/releases/latest" % REPO],
                       capture_output=True, check=True)
    d = json.loads(r.stdout)
    tag = d["tag_name"].lstrip("v")
    marca = "-Mac-" if platform.system() == "Darwin" else "-Linux-"
    if APPIMAGE:
        marca = "x86_64.AppImage"
    return tag, next((a["browser_download_url"] for a in d["assets"] if marca in a["name"]), None)


def mira():
    with open("linux/version.txt") as f:
        mia = f.read().strip()
    try:
        tag, url = ultima_por_la_web()
    except Exception:
        tag, url = None, None
    if not tag:
        tag, url = ultima_por_la_api()
    if url and numeros(tag) > numeros(mia):
        print(tag, url)


def instala_appimage(url):
    nuevo = APPIMAGE + ".nuevo"
    subprocess.run(["curl", "-fsSL", "-m", "900", "-o", nuevo, url], check=True)
    with open(nuevo, "rb") as f:
        cab = f.read(11)
    if cab[:4] != b"ELF" or cab[8:11] != b"AI":  # la marca de los AppImage de tipo 2
        os.remove(nuevo)
        raise SystemExit("descarga mala (bad download)")
    os.chmod(nuevo, 0o755)
    os.replace(nuevo, APPIMAGE)


def instala(url):
    if APPIMAGE:
        return instala_appimage(url)
    tmp = ".actualizacion"
    shutil.rmtree(tmp, ignore_errors=True)
    os.mkdir(tmp)
    z = os.path.join(tmp, "nueva.zip")
    subprocess.run(["curl", "-fsSL", "-m", "300", "-o", z, url], check=True)
    dentro = os.path.join(tmp, "nueva")
    with zipfile.ZipFile(z) as f:
        for m in f.infolist():
            p = f.extract(m, dentro)
            os.chmod(p, (m.external_attr >> 16) or 0o644)
    # el zip lo trae todo dentro de una carpeta
    raiz = dentro
    if not os.path.exists(os.path.join(raiz, "linux")) and len(os.listdir(raiz)) == 1:
        raiz = os.path.join(raiz, os.listdir(raiz)[0])
    if not os.path.exists(os.path.join(raiz, "linux", "jugar.sh")):
        raise SystemExit("zip sin linux/jugar.sh")
    for n in os.listdir(raiz):
        if n.lower() in DEL_USUARIO:
            continue
        a = os.path.join(raiz, n)
        if os.path.isdir(a):
            shutil.rmtree(n, ignore_errors=True)
            shutil.copytree(a, n)
        else:
            shutil.copy2(a, n)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if sys.argv[1] == "mira":
        mira()
    elif sys.argv[1] == "instala":
        instala(sys.argv[2])
