<p align="center"><img src="logo/logo_horizontal.png" alt="DS Kart Recompiled" width="620"></p>

<p align="center"><b>English</b> · <a href="#español">Español</a></p>

# DS Kart Recompiled

**A native PC port of the European Mario Kart DS, made by static recompilation — no emulator.**

<p align="center"><a href="https://github.com/AlonsoTlol/DS-Kart-Recompiled/releases/latest"><b>⬇️ Download the latest version</b></a></p>

> 🏁 **Version 1.0 is out.** The whole game is playable on Windows; Linux, macOS and online play are still in beta.
> If you find a bug, please report it in [Issues](https://github.com/AlonsoTlol/DS-Kart-Recompiled/issues)
> (what you were doing, and a screenshot or video if you can). Thanks!

## What it is

Instead of emulating a Nintendo DS, the game's own code (for both of the DS processors, the ARM9 and the ARM7)
is translated into C and compiled into a normal Windows program. Around it, a small "runtime" does the job of the
console: memory, interrupts, timers, the 2D and 3D graphics engines, sound, saving and controls.

Because it runs natively, it can go beyond the original:

- **3D at 2×, 3× or 4× resolution** — menus and HUD stay pixel-perfect like on the DS
- **Up to 240 fps** — in-between 3D frames are generated while the game logic stays at 60
- **Full screen with both screens side by side**, or the top screen big with the touch screen small beside it (16:9)
- **3D on the graphics card** — same image, much less CPU
- **PS5, PS4 and Xbox controllers**, and your **PC microphone** for Balloon Battle
- **Instant replays** — F10 saves the last 30 seconds as a video
- **Discord Rich Presence** — game mode, and the track, lap and position if you want (launcher settings)
- **In-game settings menu** (F1 or L3 + R3): graphics, controllers, audio, name, language, FPS counter
- **Its own launcher** in English, Spanish, French, German and Italian
- **Everything unlocked** from the start

## What you will need

- Windows 10 or 11 (64-bit), **Linux (beta)** or **macOS (beta, not tested yet)**
- A dump of **your own** European *Mario Kart DS* cartridge (game code `AMCP`).
  **The game is not and will never be included here.**

## How to play

1. Download `DS-Kart-Recompiled-Launcher-Windows-vX.Y.Z.zip` from the [latest release](https://github.com/AlonsoTlol/DS-Kart-Recompiled/releases/latest)
   and extract it anywhere (don't run it from inside the zip).
2. Open `Launcher.exe`, pick your language and, in Settings, your ROM.
3. Enter your name and press **PLAY**. The first time, the launcher downloads Python and the compiler from their
   official sites, translates the code of **your** ROM and compiles it for your PC (a few minutes).
4. When there is a new version, the launcher shows an **Update** button. Your ROM, settings and save are kept.

No Nintendo code is distributed: the download only contains this project's own code, and the game is
generated on your PC from your own cartridge.

If Windows SmartScreen warns you, click "More info" › "Run anyway" (the launcher isn't signed).

### Linux and Steam Deck (beta)

**AppImage, nothing to install:** download `DS-Kart-Recompiled-vX.Y.Z-x86_64.AppImage`, allow it to run as a program
(Properties › Permissions) and open it. Choose your ROM in Settings and press PLAY; the first time it builds the game.
Your save and settings are in `~/.local/share/ds-kart-recompiled`. On a Steam Deck, do the first setup in Desktop Mode
(not tested on a real one yet: tell us how it goes).

**Zip, with your distribution's tools:** download `DS-Kart-Recompiled-Linux-vX.Y.Z.zip`. `sh linux/jugar.sh` opens the launcher, where you choose your ROM and
your settings. Without a window, `sh linux/jugar.sh --terminal` prepares the game and starts it (settings in `ajustes.ini`).

1. Install the tools (once): `sudo apt install python3 clang libsdl2-dev` (Ubuntu/Debian/Mint),
   `sudo pacman -S python clang sdl2` (Arch) or `sudo dnf install python3 clang SDL2-devel` (Fedora).
2. In a terminal inside the folder: `sh linux/jugar.sh`, and choose your ROM in Settings. The first time it builds the game from your ROM
   (5–30 minutes depending on the CPU).

Details in `README.txt`, inside the zip. Window, sound, keyboard and controllers go through SDL2.

### macOS (beta, not tested yet)

Download `DS-Kart-Recompiled-Mac-vX.Y.Z.zip` and follow its `README.txt`. Nobody on the team has a Mac, so please
[tell us how it went](https://github.com/AlonsoTlol/DS-Kart-Recompiled/issues/new?template=mac.yml), even if it didn't work.

## System requirements

|  | Minimum | Recommended |
|---|---|---|
| **OS** | Windows 10 64-bit | Windows 11 64-bit |
| **Processor** | 4 cores (Intel Core i5-4590 / AMD Ryzen 5 1500X) | 8 cores or more (Intel Core i7-8700 / AMD Ryzen 7 3700X) |
| **Memory** | 4 GB RAM | 8 GB RAM |
| **Graphics** | Any graphics card with OpenGL (integrated is fine) | Any graphics card with OpenGL (integrated is fine) |
| **Storage** | 1.5 GB free space | 1.5 GB free space |
| **Network** | Internet connection the first time (about 200 MB of downloads) | Broadband Internet connection |
| **Other** | | Controller (PS5, PS4 or Xbox) and microphone for Balloon Battle |

The 3D is drawn by the processor, so the processor matters much more than the graphics card.
The first time you press PLAY, the launcher translates and compiles the game on your PC:
it takes about 5 minutes with 8 cores (longer with fewer). After that the game starts instantly.
These figures are estimates: so far it has been tested on an Intel Core i7-14700KF with 32 GB of RAM.

## "My antivirus says it's a virus"

It's a **false positive**. Some antivirus programs (and some engines on VirusTotal) flag the launcher because it isn't
digitally signed yet and because of what it has to do: it checks GitHub for updates, runs a C compiler and creates a
new `.exe` on your PC. That's how it builds the game from **your own** ROM, so no Nintendo code is ever shared here.
We have reported it to Microsoft, and we'd like to sign the files in the future.

Everything is open source, so you can check it yourself:

- **Compare the file:** on the release page, GitHub shows the SHA-256 of every zip. Get yours in PowerShell with
  `Get-FileHash .\DS-Kart-Recompiled-Launcher-Windows-v1.0.7.zip` (use your zip's name) and check that both match.
- **Build the launcher yourself** from the code in this repository (`launcher/compilar.sh`, with the C# compiler that
  comes with Windows): you get the same program.

## Status

- ✅ Single player: Grand Prix, Time Trials, VS, Battle and Missions
- ✅ Local multiplayer — over the same network or over the internet with a VPN such as Radmin VPN
- 🧪 Linux (beta) — works, with its own launcher window
- 🧪 macOS (beta, not tested yet) — the Linux version built on a Mac: see the Mac zip and tell us how it goes
- 🌐 **Online play (beta):** use the game's own **Nintendo WFC** menu (Worldwide, Continental, Rivals, Friends) for up to 8 players (since 1.1.0; everyone needs the same version). It runs on our own small server (no Wiimmfi needed); races go directly between players. Some networks (CG-NAT, mobile data) may not connect.
- 🌐 **Internet rooms (beta):** in the launcher, one player presses **Create room** and shares the code; up to 8 players join with it, without Radmin. Then play from the game's Multiplayer menu.

## Credits

- Made by **alontube** — [alontube.pages.dev](https://alontube.pages.dev), together with **Claude** (Anthropic's AI), who co-wrote most of the code
- Inspired by [WiiCompiled](https://github.com/patchzyy/wiicompiled), the Mario Kart Wii recompilation.
  It doesn't use its code: the idea of translating the game instead of emulating it comes from there.
- The in-game menu uses [Dear ImGui](https://github.com/ocornut/imgui) (MIT license, `runtime/imgui/LICENSE.txt`).

## Disclaimer

Fan project **not affiliated with Nintendo**. *Mario Kart* and *Nintendo DS* are trademarks of Nintendo.

---

<a id="español"></a>

# DS Kart Recompiled (Español)

**Port nativo para PC de Mario Kart DS (versión europea) hecho por recompilación estática: sin emulador.**

<p align="center"><a href="https://github.com/AlonsoTlol/DS-Kart-Recompiled/releases/latest"><b>⬇️ Descargar la última versión</b></a></p>

> 🏁 **Ya ha salido la versión 1.0.** Todo el juego se puede jugar en Windows; Linux, macOS y el online siguen en beta.
> Si encuentras un fallo, súbelo a [Issues](https://github.com/AlonsoTlol/DS-Kart-Recompiled/issues)
> (qué estabas haciendo y, si puedes, una captura o un vídeo). ¡Gracias!

## Qué es

En vez de emular una Nintendo DS, el propio código del juego (el de los dos procesadores de la DS, el ARM9 y el
ARM7) se traduce a C y se compila como un programa normal de Windows. Alrededor, un pequeño "runtime" hace de
consola: memoria, interrupciones, temporizadores, los motores de gráficos 2D y 3D, el sonido, el guardado y los
controles.

Como funciona de forma nativa, puede ir más allá del original:

- **3D a 2×, 3× o 4× de resolución**: los menús y el marcador se ven como en la DS, sin difuminar
- **Hasta 240 imágenes por segundo**: se inventan imágenes intermedias del 3D mientras el juego sigue a 60
- **Pantalla completa con las dos pantallas lado a lado**, o la de arriba grande con la táctil pequeña al lado (16:9)
- **3D con la tarjeta gráfica**: la misma imagen gastando mucha menos CPU
- **Mandos de PS5, PS4 y Xbox**, y el **micrófono del PC** para la Batalla de globos
- **Repeticiones instantáneas**: F10 guarda los últimos 30 segundos en vídeo
- **Rich Presence de Discord**: modo de juego y, si quieres, circuito, vuelta y posición (ajustes del launcher)
- **Menú de ajustes dentro del juego** (F1 o L3 + R3): gráficos, mandos, audio, nombre, idioma, contador de FPS
- **Launcher propio** en español, inglés, francés, alemán e italiano
- **Todo desbloqueado** de serie

## Qué hace falta

- Windows 10 u 11 (64 bits), **Linux (beta)** o **macOS (beta, aún sin probar)**
- Una copia de **tu propio cartucho** de *Mario Kart DS* europeo (código `AMCP`).
  **El juego no está ni estará nunca aquí.**

## Cómo jugar

1. Descarga `DS-Kart-Recompiled-Launcher-Windows-vX.Y.Z.zip` de la [última versión](https://github.com/AlonsoTlol/DS-Kart-Recompiled/releases/latest)
   y descomprímelo donde quieras (no lo abras desde dentro del zip).
2. Abre `Launcher.exe`, elige el idioma y, en Ajustes, tu ROM.
3. Pon tu nombre y dale a **JUGAR**. La primera vez el launcher descarga Python y el compilador de sus páginas
   oficiales, traduce el código de **tu** ROM y lo compila para tu PC (unos minutos).
4. Cuando hay una versión nueva, el launcher enseña un botón de **Actualizar**. Tu ROM, tus ajustes y tu partida
   no se tocan.

No se reparte código de Nintendo: la descarga solo lleva el código de este proyecto, y el juego se genera en tu
PC a partir de tu propio cartucho.

Si Windows SmartScreen avisa, pulsa "Más información" › "Ejecutar de todas formas" (el launcher no está firmado).

### Linux y Steam Deck (beta)

**AppImage, sin instalar nada:** descarga `DS-Kart-Recompiled-vX.Y.Z-x86_64.AppImage`, dale permiso para ejecutarse como
programa (Propiedades › Permisos) y ábrelo. Elige tu ROM en Ajustes y dale a JUGAR; la primera vez genera el juego.
La partida y los ajustes están en `~/.local/share/ds-kart-recompiled`. En una Steam Deck, la primera vez hazlo en el modo
Escritorio (aún sin probar en una de verdad: ¡cuéntanos!).

**Zip, con las herramientas de tu distribución:** descarga `DS-Kart-Recompiled-Linux-vX.Y.Z.zip`. `sh linux/jugar.sh` abre el launcher, donde eliges la ROM y los
ajustes. Sin ventana, `sh linux/jugar.sh --terminal` prepara el juego y lo abre (ajustes en `ajustes.ini`).

1. Instala las herramientas (una vez): `sudo apt install python3 clang libsdl2-dev` (Ubuntu/Debian/Mint),
   `sudo pacman -S python clang sdl2` (Arch) o `sudo dnf install python3 clang SDL2-devel` (Fedora).
2. En una terminal dentro de la carpeta: `sh linux/jugar.sh`, y elige tu ROM en Ajustes. La primera vez genera el juego desde tu ROM
   (de 5 a 30 minutos según el procesador).

Más detalles en `README.txt`, dentro del zip. La ventana, el sonido, el teclado y los mandos van con SDL2.

### macOS (beta, aún sin probar)

Descarga `DS-Kart-Recompiled-Mac-vX.Y.Z.zip` y sigue su `README.txt`. Nadie del equipo tiene un Mac, así que, por favor,
[cuéntanos cómo te ha ido](https://github.com/AlonsoTlol/DS-Kart-Recompiled/issues/new?template=mac.yml), aunque no haya funcionado.

## Requisitos del sistema

|  | Mínimo | Recomendado |
|---|---|---|
| **Sistema operativo** | Windows 10 de 64 bits | Windows 11 de 64 bits |
| **Procesador** | 4 núcleos (Intel Core i5-4590 / AMD Ryzen 5 1500X) | 8 núcleos o más (Intel Core i7-8700 / AMD Ryzen 7 3700X) |
| **Memoria** | 4 GB de RAM | 8 GB de RAM |
| **Gráficos** | Cualquier tarjeta gráfica con OpenGL (vale la integrada) | Cualquier tarjeta gráfica con OpenGL (vale la integrada) |
| **Almacenamiento** | 1,5 GB de espacio libre | 1,5 GB de espacio libre |
| **Red** | Conexión a Internet la primera vez (unos 200 MB de descargas) | Conexión de banda ancha a Internet |
| **Otros** | | Mando (PS5, PS4 o Xbox) y micrófono para la Batalla de globos |

El 3D lo dibuja el procesador, así que importa mucho más el procesador que la tarjeta gráfica.
La primera vez que le das a JUGAR, el launcher traduce y compila el juego en tu PC:
tarda unos 5 minutos con 8 núcleos (más con menos). Después el juego arranca al momento.
Son cifras aproximadas: de momento se ha probado en un Intel Core i7-14700KF con 32 GB de RAM.

## "Mi antivirus dice que es un virus"

Es un **falso positivo**. Algunos antivirus (y algunos motores de VirusTotal) marcan el launcher porque todavía no
está firmado digitalmente y por lo que tiene que hacer: mira en GitHub si hay versión nueva, ejecuta un compilador de C
y crea un `.exe` nuevo en tu PC. Así es como prepara el juego a partir de **tu** ROM, para que aquí no se comparta nunca
código de Nintendo. Ya lo hemos enviado a Microsoft, y más adelante queremos firmar los archivos.

Todo es código abierto, así que puedes comprobarlo tú:

- **Compara el archivo:** en la página de la versión, GitHub enseña el SHA-256 de cada zip. Saca el del tuyo en
  PowerShell con `Get-FileHash .\DS-Kart-Recompiled-Launcher-Windows-v1.0.7.zip` (con el nombre de tu zip) y mira que
  coincidan.
- **Compila tú el launcher** con el código de este repositorio (`launcher/compilar.sh`, con el compilador de C# que
  viene con Windows): sale el mismo programa.

## Estado

- ✅ Un jugador: Grand Prix, Contrarreloj, VS, Batalla y Misiones
- ✅ Multijugador local: en la misma red o por internet con una VPN como Radmin VPN
- 🧪 Linux (beta): funciona, con su propia ventana de launcher
- 🧪 macOS (beta, aún sin probar): la versión de Linux compilada en un Mac; mira el zip de Mac y cuéntanos cómo va
- 🌐 **Online (beta):** usa el menú **Conexión Wi-Fi de Nintendo** del propio juego (Mundial, Continental, Con rival, Amigos) para hasta 8 jugadores (desde la 1.1.0; todos con la misma versión). Funciona con nuestro propio servidor (sin Wiimmfi) y las carreras van directas entre jugadores. Algunas redes (CG-NAT, datos móviles) puede que no conecten.
- 🌐 **Salas por internet (beta):** en el launcher, uno pulsa **Crear sala** y pasa el código; con él entran hasta 8 jugadores, sin Radmin. Después se juega desde el menú Multijugador del juego.

## Créditos

- Hecho por **alontube**: [alontube.pages.dev](https://alontube.pages.dev), junto con **Claude** (la IA de Anthropic), con quien ha escrito la mayor parte del código
- Inspirado en [WiiCompiled](https://github.com/patchzyy/wiicompiled), la recompilación de Mario Kart Wii.
  No usa su código: la idea de traducir el juego en vez de emularlo viene de ahí.
- El menú dentro del juego usa [Dear ImGui](https://github.com/ocornut/imgui) (licencia MIT, `runtime/imgui/LICENSE.txt`).

## Aviso

Proyecto de aficionado **sin relación con Nintendo**. *Mario Kart* y *Nintendo DS* son marcas de Nintendo.
