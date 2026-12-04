"""Graba las propuestas de interfaz (HTML animado) a MP4 de 1920 × 1080 a 30 cuadros por segundo.

Cada página expone ir(t): deja todas sus animaciones quietas en el instante t. Se saca un cuadro por instante y
se le pasa a ffmpeg. Así el video sale exacto aunque la máquina vaya lenta.

  python grabar.py 1-bandeja.html              graba una
  python grabar.py todas                       graba las 5 (en paralelo) y las une en propuestas.mp4
  python grabar.py 1-bandeja.html --fotos 4,8  solo saca fotos de esos instantes (para revisar)
"""
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
VIDEOS = AQUI / 'videos'
FFMPEG = (r'C:\Users\aleja\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe'
          r'\ffmpeg-9.1-full_build\bin\ffmpeg.exe')
FPS = 30
PAGINAS = ['1-bandeja.html', '2-buscador.html', '3-tres-numeros.html', '4-fichas.html', '5-linea-de-tiempo.html']


def abrir(p, html):
    nav = p.chromium.launch(channel='chrome')
    pag = nav.new_page(viewport={'width': 1600, 'height': 900}, device_scale_factor=1.2)
    pag.goto((AQUI / html).as_uri() + '?grabar=1')
    pag.wait_for_function('window.listo === true')
    return nav, pag


def grabar(html):
    VIDEOS.mkdir(exist_ok=True)
    salida = VIDEOS / (Path(html).stem + '.mp4')
    with sync_playwright() as p:
        nav, pag = abrir(p, html)
        cuadros = round(pag.evaluate('DURACION') * FPS)
        ff = subprocess.Popen([FFMPEG, '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS),
                               '-c:v', 'png', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17',
                               '-tune', 'animation', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(salida)],
                              stdin=subprocess.PIPE)
        for i in range(cuadros):
            pag.evaluate('t => ir(t)', i / FPS)
            ff.stdin.write(pag.screenshot(type='png'))
        ff.stdin.close()
        ff.wait()
        nav.close()
    return salida


def fotos(html, instantes, carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        nav, pag = abrir(p, html)
        for t in instantes:
            pag.evaluate('t => ir(t)', t)
            pag.screenshot(path=str(carpeta / f'{Path(html).stem}_{t:05.2f}.png'))
        nav.close()


def unir(videos):
    lista = VIDEOS / 'lista.txt'
    lista.write_text(''.join(f"file '{v.name}'\n" for v in videos), encoding='utf-8')
    subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lista), '-c', 'copy',
                    '-movflags', '+faststart', str(VIDEOS / 'propuestas.mp4')], check=True)
    lista.unlink()


if __name__ == '__main__':
    if '--fotos' in sys.argv:
        i = sys.argv.index('--fotos')
        carpeta = Path(sys.argv[i + 2]) if len(sys.argv) > i + 2 else AQUI / 'fotos'
        fotos(sys.argv[1], [float(x) for x in sys.argv[i + 1].split(',')], carpeta)
    elif sys.argv[1] == 'todas':
        with ProcessPoolExecutor(max_workers=5) as grupo:
            hechos = list(grupo.map(grabar, PAGINAS))
        unir(hechos)
        print('\n'.join(str(v) for v in hechos + [VIDEOS / 'propuestas.mp4']))
    else:
        print(grabar(sys.argv[1]))
