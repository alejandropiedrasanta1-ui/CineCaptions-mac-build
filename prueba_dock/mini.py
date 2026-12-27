# Mini.app: una ventana y, según «--caso V», un segundo proceso del mismo paquete que se presenta al sistema de una forma u otra.
# Sirve para saber cuál de ellas NO deja otro icono en el Dock y sigue pudiendo dibujar con la tarjeta gráfica.
import ctypes
import os
import subprocess
import sys
import time

AVISOS = os.path.expanduser('~/p/mini.txt')


def di(*a):
    with open(AVISOS, 'a', encoding='utf-8') as f:
        f.write(' '.join(str(x) for x in a) + '\n')


def objc():
    ctypes.cdll.LoadLibrary('/System/Library/Frameworks/AppKit.framework/AppKit')
    o = ctypes.cdll.LoadLibrary('/usr/lib/libobjc.A.dylib')
    o.objc_getClass.restype = ctypes.c_void_p
    o.objc_getClass.argtypes = [ctypes.c_char_p]
    o.sel_registerName.restype = ctypes.c_void_p
    o.sel_registerName.argtypes = [ctypes.c_char_p]
    o.object_getClassName.restype = ctypes.c_char_p
    o.object_getClassName.argtypes = [ctypes.c_void_p]
    return o


def accesorio():
    o = objc()
    enviar = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(('objc_msgSend', o))
    politica = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long)(('objc_msgSend', o))
    app = enviar(o.objc_getClass(b'NSApplication'), o.sel_registerName(b'sharedApplication'))
    return politica(app, o.sel_registerName(b'setActivationPolicy:'), 1)


def ficha(clave):
    """La ficha (Info.plist) que este proceso tiene en memoria: «no soy un programa con icono», antes de presentarse al sistema."""
    cf = ctypes.cdll.LoadLibrary('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
    cf.CFBundleGetMainBundle.restype = ctypes.c_void_p
    cf.CFBundleGetInfoDictionary.restype = ctypes.c_void_p
    cf.CFBundleGetInfoDictionary.argtypes = [ctypes.c_void_p]
    cf.CFStringCreateWithCString.restype = ctypes.c_void_p
    cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
    cf.CFDictionarySetValue.restype = None
    cf.CFDictionarySetValue.argtypes = [ctypes.c_void_p] * 3
    d = cf.CFBundleGetInfoDictionary(cf.CFBundleGetMainBundle())
    o = objc()
    di('   ficha:', o.object_getClassName(d))
    cf.CFDictionarySetValue(d, cf.CFStringCreateWithCString(None, clave, 0x08000100), cf.CFStringCreateWithCString(None, b'1', 0x08000100))


def grafica():
    """¿Puede dibujar con OpenGL 3.3, como el motor de verdad?"""
    from PySide6.QtGui import QOffscreenSurface, QOpenGLContext, QSurfaceFormat
    f = QSurfaceFormat()
    f.setVersion(3, 3)
    f.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    s = QOffscreenSurface()
    s.setFormat(f)
    s.create()
    c = QOpenGLContext()
    c.setFormat(f)
    if not c.create() or not c.makeCurrent(s):
        return 'SIN GRAFICA'
    q = c.format()
    r = f'OpenGL {q.majorVersion()}.{q.minorVersion()}'
    c.doneCurrent()
    return r


def hijo(caso):
    t = time.time()
    di(f'   hijo {caso} pid {os.getpid()}')
    if caso in ('antes', 'uielement', 'fondo'):
        os.environ['QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM'] = '1'
    if caso == 'uielement':
        ficha(b'LSUIElement')
    if caso == 'fondo':
        ficha(b'LSBackgroundOnly')
    if caso in ('antes', 'uielement'):
        di('   accesorio antes:', accesorio())
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication(sys.argv[:1])
    if caso in ('despues', 'antes', 'uielement'):
        di('   accesorio después:', accesorio())
    di('  ', grafica(), f'· {time.time() - t:.2f} s')
    fin = time.time() + 9
    while time.time() < fin:
        app.processEvents()
        time.sleep(.05)
    os._exit(0)


def main():
    if '--hijo' in sys.argv:
        return hijo(sys.argv[sys.argv.index('--hijo') + 1])
    caso = sys.argv[sys.argv.index('--caso') + 1] if '--caso' in sys.argv else 'solo'
    if caso != 'solo':                                       # (como en el programa: lo primero de todo, antes que la ventana)
        subprocess.Popen([sys.executable, '--hijo', caso])
    from PySide6.QtWidgets import QApplication, QLabel
    app = QApplication(sys.argv[:1])
    w = QLabel(f'Mini · {caso}')
    w.resize(500, 300)
    w.show()
    app.exec()


main()
