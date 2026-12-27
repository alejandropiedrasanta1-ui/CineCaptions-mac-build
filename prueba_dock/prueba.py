# Qué deja otro icono de CineCaptions en el Dock de un Mac de verdad, y qué manera de lanzar el proceso de las animaciones no lo hace.
#   prueba.py mini   -> la mini-app con las distintas maneras
#   prueba.py real   -> la 6.15 compilada: abrirla con el motor de las animaciones y sin él
#   prueba.py sube   -> de la 6.14 a la 6.15 con el guion de la 6.14 (sin el motor, para ver solo lo que hace la actualización), luego el arreglo
#                       del Dock y otra actualización hecha por root como la hace el servicio
import glob
import json
import os
import plistlib
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

P = Path.home() / 'p'
FOTOS = P / 'fotos'
FOTOS.mkdir(parents=True, exist_ok=True)
APP = Path('/Applications/CineCaptions.app')
PREFS = Path.home() / 'DaVinciSubtitles' / 'preferencias.json'


def corre(*a, **k):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True, **k)


def di(*a):
    print(*a, flush=True)


def pids(app):
    exe = app / 'Contents/MacOS'
    return [int(x) for x in corre('pgrep', '-f', str(exe)).stdout.split()]


def cierra(app):
    for x in pids(app):
        corre('kill', '-TERM', x)
    time.sleep(5)
    for x in pids(app):
        corre('kill', '-9', x)
    time.sleep(2)


def leer_dock():
    return plistlib.loads(subprocess.run(['defaults', 'export', 'com.apple.dock', '-'], capture_output=True).stdout)


def tile(app):
    marca = plistlib.load(open(app / 'Contents/Info.plist', 'rb'))
    return {'tile-type': 'file-tile', 'tile-data': {'file-label': app.stem, 'bundle-identifier': marca['CFBundleIdentifier'],
                                                    'file-data': {'_CFURLString': 'file://' + urllib.parse.quote(str(app)) + '/', '_CFURLStringType': 15}}}


def dock_limpio(app):
    d = leer_dock()
    d['persistent-apps'], d['recent-apps'] = [tile(app)], []
    subprocess.run(['defaults', 'import', 'com.apple.dock', '-'], input=plistlib.dumps(d), check=True)
    corre('killall', 'Dock')
    time.sleep(6)


def nombre(t, app):
    x = t.get('tile-data') or {}
    u = urllib.parse.unquote((x.get('file-data') or {}).get('_CFURLString', '?')).replace('file://', '')
    libro, ino = x.get('book'), os.stat(app).st_ino if app.exists() else 0
    return u + (' [marcador de ESTA carpeta]' if libro and ino.to_bytes(8, 'little') in bytes(libro) else ' [marcador de OTRA carpeta]' if libro else ' [sin marcador]')


def estado(cuando, app, foto):
    d = leer_dock()
    fij = [nombre(t, app) for t in d.get('persistent-apps') or [] if app.stem in str(t.get('tile-data'))]
    rec = [nombre(t, app) for t in d.get('recent-apps') or [] if app.stem in str(t.get('tile-data'))]
    di(f'  {cuando}: FIJADOS {len(fij)} · RECIENTES {len(rec)}')
    for r in fij + ['--'] + rec:
        di('       ', r)
    bloques = corre('lsappinfo', 'list').stdout.split('\n\n') if '\n\n' in corre('lsappinfo', 'list').stdout else [corre('lsappinfo', 'list').stdout]
    texto = corre('lsappinfo', 'list').stdout.splitlines()
    dentro = False
    for l in texto:                                          # (los programas abiertos, tal como los ve el sistema)
        if ') "' in l and l.strip()[:1].isdigit():
            dentro = f'"{app.stem}"' in l
        if dentro and any(c in l for c in (') "', 'pid', 'type=')):
            di('        ls', ' '.join(l.split())[:150])
    del bloques
    corre('screencapture', '-x', '-t', 'jpg', FOTOS / f'{foto}.jpg')
    return len(fij), len(rec)


class Oido:
    """Lo que el sistema va anunciando de los programas (lsappinfo listen), solo lo nuestro."""

    def __init__(self, app):
        self.app, self.ruta = app, P / f'oido_{time.time():.0f}.txt'
        self.p = subprocess.Popen(['lsappinfo', 'listen', '+all', 'forever'], stdout=open(self.ruta, 'w'), stderr=subprocess.STDOUT)

    def fin(self, tope=14):
        self.p.kill()
        n = 0
        for l in self.ruta.read_text(errors='replace').splitlines():
            if self.app.stem in l:
                n += 1
                if n <= tope:
                    di('        oído', ' '.join(l.split())[:260])
        if not n:
            di('        oído: nada con su nombre ·', self.ruta.stat().st_size, 'letras')


def mini():
    app = Path('/Applications/Mini.app')
    for caso in ('solo', 'despues', 'antes', 'uielement', 'fondo'):
        di(f'== mini · {caso}')
        (P / 'mini.txt').unlink(missing_ok=True)
        dock_limpio(app)
        o = Oido(app)
        corre('open', app, '--args', '--caso', caso)
        time.sleep(7)
        estado('abierta', app, f'mini_{caso}_1')
        time.sleep(8)
        estado('con el segundo proceso ya cerrado', app, f'mini_{caso}_2')
        o.fin()
        cierra(app)
        estado('cerrada', app, f'mini_{caso}_3')
        if (P / 'mini.txt').is_file():
            di((P / 'mini.txt').read_text())


def montar():
    sys.path.insert(0, 'nuevo/1_codigo')
    import actualizaciones as A
    return A


def poner(dmg):
    A = montar()
    ms = A.montar_dmg(Path(dmg))
    try:
        origen = next(p for m in ms for p in list(Path(m).glob('.CineCaptions.app')) + list(Path(m).glob('CineCaptions.app')))
        shutil.rmtree(APP, ignore_errors=True)
        subprocess.run(['ditto', str(origen), str(APP)], check=True)
    finally:
        A.desmontar(ms)


def prefs(version=None):
    """Con `version`, el motor de las animaciones no se lanza (como en un equipo sin gráfica)."""
    PREFS.parent.mkdir(parents=True, exist_ok=True)
    PREFS.write_text(json.dumps({'go_estilo': 'plano', **({'go_sin_grafica': {'version': version, 'cuando': time.time(), 'dias': 14}} if version else {})}))


def real():
    poner(glob.glob(str(P / 'nueva' / '*.dmg'))[0])
    for nombre_, v in (('sin el motor', '6.15'), ('con el motor', None)):
        di(f'== la 6.15 de verdad · {nombre_}')
        prefs(v)
        dock_limpio(APP)
        o = Oido(APP)
        corre('open', APP)
        time.sleep(40)
        di('   procesos:', len(pids(APP)))
        estado('abierta', APP, 'real_' + ('sin' if v else 'con'))
        o.fin()
        cierra(APP)
        estado('cerrada', APP, 'real_' + ('sin' if v else 'con') + '_cerrada')


def sube():
    sys.path.insert(0, 'viejo/1_codigo')
    import actualizaciones as V                              # (el de la 6.14)
    di('== de la 6.14 a la 6.15 (sin el motor de las animaciones)')
    ms = V.montar_dmg(P / 'v614.dmg')
    try:
        origen = next(p for m in ms for p in list(Path(m).glob('.CineCaptions.app')) + list(Path(m).glob('CineCaptions.app')))
        shutil.rmtree(APP, ignore_errors=True)
        subprocess.run(['ditto', str(origen), str(APP)], check=True)
    finally:
        V.desmontar(ms)
    prefs('6.14')
    dock_limpio(APP)
    corre('open', APP)
    time.sleep(40)
    estado('la 6.14 abierta', APP, 'sube_1')
    pkg = V._pkg_de_dmg(glob.glob(str(P / 'nueva' / '*.dmg'))[0])
    guion, reg = P / 'actualizar.sh', P / 'actualizacion.log'
    guion.write_text(V.SCRIPT_MAC)
    guion.chmod(0o755)
    viejos = pids(APP)
    p = subprocess.Popen(['/bin/bash', str(guion), str(min(viejos)), str(pkg), V.APP_MAC, str(reg), 'prueba'], start_new_session=True)
    time.sleep(3)
    for x in viejos:
        corre('kill', '-TERM', x)
    time.sleep(6)
    prefs('6.15')
    p.wait(timeout=1200)
    time.sleep(60)
    di(reg.read_text(errors='replace')[-300:])
    di('   dueño:', corre('ls', '-ld', APP).stdout.strip(), '· Aplicaciones:', corre('ls', '-lde', '/Applications').stdout.strip())
    estado('actualizada', APP, 'sube_2')
    nuevo = "import sys; sys.path.insert(0, 'nuevo/1_codigo')\n"
    r = corre(sys.executable, '-B', '-c', nuevo + f"import instalar_mac as I; print('arregló algo:', I.dock_al_dia({str(APP)!r}))")
    di('  ', (r.stdout + r.stderr).strip()[-400:])
    time.sleep(12)
    estado('tras ordenar el Dock, con ella abierta', APP, 'sube_3')
    cierra(APP)
    corre('open', APP)
    time.sleep(35)
    estado('cerrada y abierta otra vez', APP, 'sube_4')
    cierra(APP)
    di('== otra actualización, hecha por root (el servicio)')
    r = corre('sudo', '-E', sys.executable, '-B', '-c', nuevo + f'''import actualizaciones as A, actualizar_fondo as F
from pathlib import Path
ms = A.montar_dmg(Path({glob.glob(str(P / 'nueva' / '*.dmg'))[0]!r}))
try: print('root:', F.es_root(), '· destino', F._destino_app(), '· devuelve', F._reemplazar_app(A.app_en_montajes(ms)))
finally: A.desmontar(ms)''')
    di('  ', (r.stdout + r.stderr).strip()[-600:])
    di('   dueño:', corre('ls', '-ld', APP).stdout.strip(), '· firma', corre('codesign', '--verify', '--deep', '--strict', APP).returncode)
    corre('open', '-n', APP)
    time.sleep(35)
    estado('abierta tras la segunda actualización', APP, 'sube_5')
    cierra(APP)
    estado('cerrada', APP, 'sube_6')


def tarjeta():
    """La tarjeta de «hay versión nueva» (con el programa cerrado), abierta como la abre el servicio (`open -n`) y lanzando el programa directamente."""
    poner(glob.glob(str(P / 'nueva' / '*.dmg'))[0])
    prefs('6.15')
    corre('sudo', 'mkdir', '-p', '/Users/Shared/CineCaptions/pedidos')
    exe = APP / 'Contents/MacOS/CineCaptions'
    aviso = P / 'aviso.json'

    def ficha(ident, modo):
        aviso.write_text(json.dumps({'id': ident, 'modo': modo, 'version': '6.16', 'vieja': '6.15', 'notas': 'Una nota\nOtra nota', 'url': 'https://example.com',
                                     'espera_s': 120, 'estado': str(P / 'estado.json'), 'pedidos': str(P / 'pedidos')}))
    entorno = {k: v for k, v in os.environ.items() if not k.startswith(('QT_', 'DYLD_', '_PYI', 'PYTHON'))}
    u = os.environ.get('USER', 'runner')
    formas = {
        'open': lambda: corre('/usr/bin/open', '-n', '-a', APP, '--args', '--tarea', 'aviso_mac', '/dev/null', aviso, env=entorno),
        'directa': lambda: subprocess.Popen([str(exe), '--tarea', 'aviso_mac', '/dev/null', str(aviso)], env=entorno, start_new_session=True,
                                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        'root': lambda: subprocess.Popen(['sudo', '/bin/launchctl', 'asuser', str(os.getuid()), '/usr/bin/sudo', '-u', u, '-H', str(exe), '--tarea', 'aviso_mac',
                                          '/dev/null', str(aviso)], env=entorno, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL)}
    for forma, abre in formas.items():
        di(f'== la tarjeta · {forma}')
        dock_limpio(APP)
        ficha(f'{forma}-1', 'preguntar')
        abre()
        time.sleep(12)
        estado('una tarjeta', APP, f'tarjeta_{forma}_1')
        ficha(f'{forma}-2', 'hecha')
        abre()
        time.sleep(12)
        estado('otra tarjeta en su lugar', APP, f'tarjeta_{forma}_2')
        corre('pkill', '-f', '--', '--tarea aviso_mac')
        time.sleep(2)
        corre('open', '-n', APP)
        time.sleep(25)
        estado('y el programa abierto', APP, f'tarjeta_{forma}_3')
        cierra(APP)
        estado('cerrado', APP, f'tarjeta_{forma}_4')


SEGUNDO = r'''
import sys, os, time, importlib.util
sal = open(sys.argv[2], 'a', encoding='utf-8')
def di(*a):
    print(*a, file=sal, flush=True)
os.environ['QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM'] = '1'
e = importlib.util.spec_from_file_location('aviso_mac_nuevo', sys.argv[1]); m = importlib.util.module_from_spec(e); e.loader.exec_module(m)
di('   ficha puesta:', m._ficha_sin_icono())
m._sin_icono_en_el_dock()
from PySide6.QtGui import QGuiApplication, QOffscreenSurface, QOpenGLContext, QSurfaceFormat
from PySide6.QtCore import QTimer
app = QGuiApplication(sys.argv[:1])
m._sin_icono_en_el_dock()
f = QSurfaceFormat(); f.setVersion(3, 3); f.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
s = QOffscreenSurface(); s.setFormat(f); s.create()
c = QOpenGLContext(); c.setFormat(f)
di('   OpenGL:', c.create() and c.makeCurrent(s), c.format().majorVersion(), c.format().minorVersion(), '· plataforma', app.platformName())
QTimer.singleShot(16000, app.quit)
app.exec()
di('   el segundo proceso termina bien')
'''


def arreglo():
    """Con la app de verdad: un segundo proceso que se presenta con el arreglo; reiniciar desde Ajustes; y la tarjeta que abre el programa."""
    poner(glob.glob(str(P / 'nueva' / '*.dmg'))[0])
    exe = APP / 'Contents/MacOS/CineCaptions'
    entorno = {k: v for k, v in os.environ.items() if not k.startswith(('QT_', 'DYLD_', '_PYI', 'PYTHON'))}
    prefs('6.15')
    nuevo = str((Path('nuevo') / 'prueba_dock' / 'aviso_mac.py').resolve())
    lo = str(P / 'segundo.txt')
    for vez in (1, 2):
        di(f'== el arreglo, vez {vez}')
        dock_limpio(APP)
        corre('open', APP)
        time.sleep(25)
        h = subprocess.Popen([str(exe), '-c', SEGUNDO, nuevo, lo], env=entorno, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(P / 'segundo_err.txt', 'a'))
        time.sleep(9)
        estado('con el segundo proceso', APP, f'arreglo_{vez}_1')
        try:
            di('   salida', h.wait(30))
        except subprocess.TimeoutExpired:
            di('   el segundo proceso NO terminó'); h.kill()
        estado('con el segundo proceso ya cerrado', APP, f'arreglo_{vez}_2')
        cierra(APP)
        estado('cerrada', APP, f'arreglo_{vez}_3')
    di(open(lo, encoding='utf-8').read() if os.path.exists(lo) else '   (sin salida del segundo)')
    di('== reiniciar desde Ajustes')
    dock_limpio(APP)
    corre('open', APP)
    time.sleep(25)
    viejos = pids(APP)
    subprocess.Popen([str(exe), '--reinicio'], env=entorno, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.6)
    for p in viejos:
        corre('kill', p)
    time.sleep(22)
    di('   antes', viejos, 'ahora', pids(APP))
    estado('reiniciada', APP, 'reinicio_1')
    cierra(APP)
    estado('cerrada', APP, 'reinicio_2')
    di('== la tarjeta abre el programa y se cierra después')
    dock_limpio(APP)
    corre('sudo', 'mkdir', '-p', '/Users/Shared/CineCaptions/pedidos')
    aviso = P / 'aviso.json'
    aviso.write_text(json.dumps({'id': 'x1', 'modo': 'hecha', 'version': '6.16', 'vieja': '6.15', 'notas': '', 'url': '', 'espera_s': 120,
                                 'estado': str(P / 'estado.json'), 'pedidos': str(P / 'pedidos')}))
    corre('/usr/bin/open', '-n', '-a', APP, '--args', '--tarea', 'aviso_mac', '/dev/null', aviso, env=entorno)
    time.sleep(12)
    corre('/usr/bin/open', '-n', APP, env=entorno)
    time.sleep(4)
    estado('las dos a la vez', APP, 'abrir_1')
    corre('pkill', '-f', '--', '--tarea aviso_mac')
    time.sleep(20)
    estado('solo el programa', APP, 'abrir_2')
    cierra(APP)
    estado('cerrada', APP, 'abrir_3')


def sin_entorno():
    return {k: v for k, v in os.environ.items() if not k.startswith(('QT_', 'DYLD_', '_PYI', 'PYTHON'))}


def dentro(codigo, tope=180):
    """Un trozo de código con los módulos de la app instalada."""
    try:
        r = corre(APP / 'Contents/MacOS/CineCaptions', '-c', codigo, env=sin_entorno(), timeout=tope)
        return (r.stdout + r.stderr).strip()[-700:]
    except subprocess.TimeoutExpired:
        return 'NO TERMINÓ'


FALLOS = []


def pide(que, bien, extra=''):
    di(('  BIEN  ' if bien else '  FALLA ') + que + (f' · {extra}' if extra != '' else ''))
    if not bien:
        FALLOS.append(que)


def version_puesta():
    try:
        return plistlib.load(open(APP / 'Contents/Info.plist', 'rb')).get('CFBundleShortVersionString')
    except Exception as e:
        return f'{type(e).__name__}'


REG = Path.home() / 'DaVinciSubtitles' / 'cinecaptions.log'


def registro_desde(marca):
    try:
        return REG.read_text(encoding='utf-8', errors='replace')[marca:]
    except OSError:
        return ''


def largo_registro():
    return len(registro_desde(0))


def malas(texto):
    return [l for l in texto.splitlines() if 'ERROR' in l or 'Traceback' in l]


def todo():
    """La ventana PRINCIPAL en un Mac de verdad (con la prueba gratis del programa; sin ella solo sale la de la licencia) y con el motor de las
    animaciones puesto: la 6.14 publicada, la actualización que hace ella misma, y la 6.15 abierta, cerrada, reiniciada y abierta otra vez."""
    sys.path.insert(0, 'viejo/1_codigo')
    import actualizaciones as V                              # (el de la 6.14)
    di('== la 6.14 publicada, con la prueba gratis y el motor de las animaciones')
    ms = V.montar_dmg(P / 'v614.dmg')
    try:
        origen = next(p for m in ms for p in list(Path(m).glob('.CineCaptions.app')) + list(Path(m).glob('CineCaptions.app')))
        shutil.rmtree(APP, ignore_errors=True)
        subprocess.run(['ditto', str(origen), str(APP)], check=True)
    finally:
        V.desmontar(ms)
    prefs(None)
    di('  ', dentro("import prueba_gratis as p; print('prueba gratis:', p.empezar(), p.estado())"))
    dock_limpio(APP)
    corre('open', APP)
    time.sleep(75)
    f, r = estado('la 6.14 abierta', APP, 'todo_1_614')
    di('   procesos', len(pids(APP)), '· iconos de más que deja la 6.14:', r)
    texto = registro_desde(0)
    pide('la 6.14 llega a la ventana principal', 'Arranque completo' in texto, len(texto))
    di('== se actualiza ella sola a la 6.15')
    marca = largo_registro()
    pkg = V._pkg_de_dmg(glob.glob(str(P / 'nueva' / '*.dmg'))[0])
    guion, reg = P / 'actualizar.sh', P / 'actualizacion.log'
    guion.write_text(V.SCRIPT_MAC)
    guion.chmod(0o755)
    viejos = pids(APP)
    p = subprocess.Popen(['/bin/bash', str(guion), str(min(viejos)), str(pkg), V.APP_MAC, str(reg), 'prueba'], start_new_session=True)
    time.sleep(3)
    for x in viejos:
        corre('kill', '-TERM', x)
    try:
        p.wait(timeout=1200)
    except subprocess.TimeoutExpired:
        di('   el guion de actualizar NO terminó')
    for _ in range(40):
        time.sleep(3)
        if pids(APP):
            break
    time.sleep(75)
    di('  ', reg.read_text(errors='replace').strip()[-200:].replace('\n', ' | '))
    pide('queda la 6.15 y se abre sola', str(version_puesta()).startswith('6.15') and bool(pids(APP)), version_puesta())
    f, r = estado('la 6.15 abierta tras actualizarse', APP, 'todo_2_615')
    pide('un solo icono en el Dock tras actualizar', (f, r) == (1, 0), (f, r))
    pide('la firma vale', corre('codesign', '--verify', '--deep', '--strict', APP).returncode == 0)
    di('  ', dentro("import prueba_gratis as p; print('prueba gratis:', p.estado())"))
    texto = registro_desde(marca)
    (P / 'registro_615.txt').write_text(texto, encoding='utf-8')
    for l in [l for l in texto.splitlines() if 'Dock' in l][:4]:
        di('   registro:', l[:200])
    pide('la 6.15 llega a la ventana principal', 'Arranque completo' in texto, len(texto))
    pide('sin errores en su registro', not malas(texto), malas(texto)[:3])
    di('== cerrada y abierta otra vez')
    cierra(APP)
    f, r = estado('cerrada', APP, 'todo_3_cerrada')
    pide('un solo icono al cerrarla', (f, r) == (1, 0), (f, r))
    marca = largo_registro()
    corre('open', APP)
    time.sleep(60)
    f, r = estado('abierta otra vez', APP, 'todo_4_otra')
    pide('un solo icono al abrirla otra vez', (f, r) == (1, 0), (f, r))
    di('   procesos', len(pids(APP)))
    di('== reiniciada desde Ajustes')
    viejos = pids(APP)
    subprocess.Popen([str(APP / 'Contents/MacOS/CineCaptions'), '--reinicio'], env=sin_entorno(), start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.6)
    for x in viejos:
        corre('kill', x)
    time.sleep(60)
    pide('se reinicia', bool(set(pids(APP)) - set(viejos)), len(pids(APP)))
    f, r = estado('reiniciada', APP, 'todo_5_reinicio')
    pide('un solo icono tras reiniciar', (f, r) == (1, 0), (f, r))
    texto = registro_desde(marca)
    pide('llega otras dos veces a la ventana principal', texto.count('Arranque completo') == 2, texto.count('Arranque completo'))
    pide('sin errores en su registro (otra vez)', not malas(texto), malas(texto)[:3])
    cierra(APP)
    di('== su propia comprobación')
    est = P / 'autoprueba.txt'
    r = corre(APP / 'Contents/MacOS/CineCaptions', '--tarea', 'verificar', est, env=sin_entorno(), timeout=600)
    t = est.read_text(errors='replace') if est.is_file() else ''
    pide('la comprobación de la app instalada', r.returncode == 0 and '|FALLA' not in t, [r.returncode] + [l for l in t.splitlines() if '|FALLA' in l][:4])
    shutil.copy(REG, P / 'registro_entero.txt')
    di('RESULTADO', 'BIEN' if not FALLOS else f'{len(FALLOS)} FALLOS: ' + ' / '.join(FALLOS))


# lento_parte.py: quién se queda parado en un Mac Intel con macOS 26 (el programa o la propia ventana del sistema). Se pega detrás de prueba.py.
MU = P / 'muestras'


def sample(nombre_, pid, s=2, raiz=False):
    MU.mkdir(exist_ok=True)
    f = MU / f'{nombre_}.txt'
    try:
        corre(*(['sudo', '-n'] if raiz else []), 'sample', pid, s, '-mayDie', '-file', f, timeout=60)
        if raiz:
            corre('sudo', '-n', 'chmod', '644', f)
    except subprocess.TimeoutExpired:
        di('   sample no terminó:', nombre_)
    return f


def principal(f, n=34):
    """El hilo principal de una muestra: la rama más pesada."""
    try:
        t = f.read_text(errors='replace').splitlines()
    except OSError:
        return ['(sin muestra)']
    i = next((k for k, l in enumerate(t) if 'com.apple.main-thread' in l or 'Main Thread' in l), None)
    if i is None:
        return ['(sin hilo principal)']
    sal, prof = [t[i].strip()[:150]], -1
    for l in t[i + 1:]:
        if not l.strip() or ' Thread_' in l:
            break
        limpio = l.replace('+', ' ').replace('!', ' ').replace(':', ' ', 1).replace('|', ' ')
        d = len(limpio) - len(limpio.lstrip())
        if d <= prof:
            break                                            # (solo la primera rama: la que más muestras lleva)
        prof = d
        sal.append(limpio.strip()[:150])
    return sal[:3] + ['…'] + sal[-n:] if len(sal) > n + 3 else sal


def foto(n):
    t = time.time()
    try:
        corre('screencapture', '-x', '-t', 'jpg', FOTOS / f'{n}.jpg', timeout=60)
    except subprocess.TimeoutExpired:
        di('   la foto no terminó:', n)
    di(f'   foto {n} en {time.time() - t:.1f} s')


def uno(orden):
    return corre('bash', '-c', orden).stdout.strip()


def servidor():
    return uno('pgrep -x WindowServer | head -1')


def carga():
    return uno("top -l 2 -n 6 -o cpu -stats pid,command,cpu,mem,time | tail -7 | tr '\\n' '|'")


def lento():
    (P / 'graficos.txt').write_text(uno('system_profiler SPDisplaysDataType SPHardwareDataType 2>/dev/null'))
    di(uno("system_profiler SPDisplaysDataType | grep -i 'chipset\\|metal\\|vram\\|resolution' | tr '\\n' '|'"))
    di('== el escritorio sin nada')
    foto('l0_vacio')
    di('  ', carga())
    di('== TextEdit (de Apple)')
    corre('open', '-a', 'TextEdit')
    time.sleep(8)
    foto('l1_textedit')
    di('  ', carga())
    for l in principal(sample('l1_textedit', uno('pgrep -x TextEdit | head -1') or 1)):
        di('     ', l)
    corre('killall', 'TextEdit')
    for quien, extra in (('mini', ''), ('mini_marco', 'marco')):
        di('== una ventana sencilla con la misma librería ·', quien)
        guion = P / 'mini_qt.py'
        guion.write_text(MINI_QT)
        q = subprocess.Popen([sys.executable, str(guion), extra], stdout=open(P / f'{quien}.txt', 'w'), stderr=subprocess.STDOUT)
        time.sleep(12)
        foto('l2_' + quien)
        for l in principal(sample('l2_' + quien, q.pid)):
            di('     ', l)
        q.kill()
        di('  ', (P / f'{quien}.txt').read_text(errors='replace').strip().replace('\n', ' | ')[-700:])
    di('== CineCaptions 6.15')
    poner(glob.glob(str(P / 'nueva' / '*.dmg'))[0])
    prefs(None)
    di('  ', dentro("import prueba_gratis as p; print('prueba gratis:', p.empezar(), p.estado())"))
    for vez, (que, cambia) in enumerate(VUELTAS):
        di(f'== abierta · {que}')
        prefs(None)
        d = json.loads(PREFS.read_text())
        d.update(cambia)
        PREFS.write_text(json.dumps(d))
        marca = largo_registro()
        t0 = time.time()
        corre('open', APP)
        for a in (6, 14, 28, 55):
            time.sleep(max(0, a - (time.time() - t0)))
            foto(f'l3_{vez}_{a}')
            todos = pids(APP)
            di(f'   a los {a} s: procesos {todos} ·', carga())
            if todos:
                f = sample(f'l3_{vez}_{a}_app', min(todos), 2)
                for l in principal(f):
                    di('     ', l)
                for otro in sorted(todos)[1:3]:
                    if a in (14, 55):
                        di('     --- el motor', otro)
                        for l in principal(sample(f'l3_{vez}_{a}_motor{otro}', otro, 1), 14):
                            di('       ', l)
            if a in (14, 55):
                f = sample(f'l3_{vez}_{a}_ws', servidor(), 2, raiz=True)
                di('     --- WindowServer')
                for l in principal(f, 18):
                    di('       ', l)
        for l in registro_desde(marca).splitlines():
            if 'Arranque completo' in l or 'sin responder' in l or 'ERROR' in l:
                di('   registro:', l[:170])
        cierra(APP)
    shutil.copy(REG, P / 'registro_entero.txt')
    for n in ('fallo_nativo.log', 'fallo_nativo.log.1', 'errores.log'):
        o = REG.parent / n
        if o.is_file():
            shutil.copy(o, P / n)
    (P / 'sistema.txt').write_text(uno("log show --last 12m --style compact --predicate '(process == \"CineCaptions\" OR process == \"WindowServer\" OR process == \"Dock\") AND (messageType == error OR messageType == fault)' 2>/dev/null | tail -400"))
    di('RESULTADO visto')


VUELTAS = [('sin el motor de las animaciones', {'go_sin_grafica': {'version': '6.15', 'cuando': int(time.time()), 'dias': 14}}), ('tal cual', {}), ('sin el motor otra vez', {'go_sin_grafica': {'version': '6.15', 'cuando': int(time.time()), 'dias': 14}})]
MINI_QT = '''
import sys, time
t0 = time.time()
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import QApplication, QWidget
app = QApplication(sys.argv)
print('QApplication', round(time.time() - t0, 2), flush=True)
class V(QWidget):
    n = 0
    def paintEvent(self, e):
        p = QPainter(self); p.fillRect(self.rect(), QColor(30, 120, 220)); p.setBrush(QColor('gold')); p.drawEllipse(40 + self.n * 6 % 700, 200, 200, 200); p.end(); V.n += 1
v = V()
if 'marco' in sys.argv:
    v.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
    v.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
v.resize(1440, 890)
t = time.time(); v.show(); print('show', round(time.time() - t, 2), flush=True)
r = QTimer(); r.timeout.connect(v.update); r.start(16)
def cuenta():
    print('cuadros', V.n, 'a los', round(time.time() - t0, 1), flush=True)
c = QTimer(); c.timeout.connect(cuenta); c.start(2000)
app.exec()
'''


di(corre('sw_vers').stdout.replace('\n', ' '))
{'mini': mini, 'real': real, 'sube': sube, 'tarjeta': tarjeta, 'arreglo': arreglo, 'todo': todo, 'lento': lento}[sys.argv[1]]()
