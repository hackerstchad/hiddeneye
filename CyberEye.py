#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CyberEye — fond d'écran vivant : un œil cybernétique sombre qui suit la souris.

L'œil est entièrement procédural : sclère, iris fibré, pupille réactive,
paupières animées (clignements humains), reflets cornéens, ombres de paupières,
micro-saccades et dilatation pupillaire. Rendu rouge sombre sur fond noir :
seul l'œil est affiché, au centre de l'écran, sans texte ni décor.

Modes :
    wallpaper  : calque du bureau Windows (WorkerW, derrière les icônes) et,
                 si la machine ne le compose pas, calque juste au-dessus du
                 bureau — le rendu reste sous toutes les fenêtres
    desktop    : force le calque juste au-dessus du bureau
    fullscreen : plein écran sans bordures, au premier plan
    window     : fenêtre sans bordures (pratique pour tester)

Sortie : Ctrl+Alt+Q (raccourci global) ou ÉCHAP (fenêtre / plein écran).

Caméra : avec --camera auto (défaut), l'œil réagit aux mouvements captés par la
webcam (regard attiré, pupille qui se dilate, clignement de surprise) ; sans
caméra, il suit la souris. --camera off désactive la webcam.

Usage :
    python CyberEye.py --mode wallpaper
    python CyberEye.py --mode window --size 1600x900
    python CyberEye.py --snapshot preview.png --size 1920x1080
"""

from __future__ import annotations

import argparse
import math
import os
import random
import sys
import threading
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")

APP_NAME = "CyberEye"
VERSION = "1.0.0"
IS_WINDOWS = sys.platform.startswith("win")


def _die(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def _safe_console() -> None:
    """Évite un plantage si la console ne sait pas encoder un accent."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


_safe_console()


try:
    import numpy as np
except Exception:
    _die("NumPy est requis.\nInstalle : python -m pip install -r requirements.txt")

try:
    import pygame
except Exception:
    _die("pygame est requis.\nInstalle : python -m pip install -r requirements.txt")

try:
    import cv2
except Exception:
    cv2 = None  # caméra optionnelle : le suivi souris reste disponible


# ---------------------------------------------------------------------------
#  Utilitaires Win32 (DPI, curseur global, wallpaper WorkerW, raccourci)
# ---------------------------------------------------------------------------
if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    _user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
    _user32.GetCursorPos.restype = wintypes.BOOL
    _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    _user32.GetAsyncKeyState.restype = ctypes.c_short
    _user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    _user32.FindWindowW.restype = wintypes.HWND
    _user32.FindWindowExW.argtypes = [
        wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR
    ]
    _user32.FindWindowExW.restype = wintypes.HWND
    _user32.EnumWindows.argtypes = [_WNDENUMPROC, wintypes.LPARAM]
    _user32.EnumWindows.restype = wintypes.BOOL
    _user32.EnumChildWindows.argtypes = [
        wintypes.HWND, _WNDENUMPROC, wintypes.LPARAM
    ]
    _user32.EnumChildWindows.restype = wintypes.BOOL
    _user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetClassNameW.restype = ctypes.c_int
    _user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    _user32.GetAncestor.restype = wintypes.HWND
    _user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _user32.SetForegroundWindow.restype = wintypes.BOOL
    _user32.BringWindowToTop.argtypes = [wintypes.HWND]
    _user32.BringWindowToTop.restype = wintypes.BOOL
    _user32.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
    _user32.SetParent.restype = wintypes.HWND
    _user32.GetParent.argtypes = [wintypes.HWND]
    _user32.GetParent.restype = wintypes.HWND
    _user32.SendMessageTimeoutW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
        wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]
    _user32.SendMessageTimeoutW.restype = ctypes.c_size_t
    _user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _user32.GetWindowRect.restype = wintypes.BOOL
    _user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.GetWindowLongW.restype = wintypes.LONG
    _user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.LONG]
    _user32.SetWindowLongW.restype = wintypes.LONG
    _user32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    _user32.SetWindowPos.restype = wintypes.BOOL
    _user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.ShowWindow.restype = wintypes.BOOL
    _user32.IsWindowVisible.argtypes = [wintypes.HWND]
    _user32.IsWindowVisible.restype = wintypes.BOOL
    _user32.IsIconic.argtypes = [wintypes.HWND]
    _user32.IsIconic.restype = wintypes.BOOL
    _user32.UpdateWindow.argtypes = [wintypes.HWND]
    _user32.UpdateWindow.restype = wintypes.BOOL
    _user32.GetDC.argtypes = [wintypes.HWND]
    _user32.GetDC.restype = wintypes.HDC
    _user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    _user32.ReleaseDC.restype = ctypes.c_int

    _gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    _gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    _gdi32.CreateCompatibleDC.restype = wintypes.HDC
    _gdi32.CreateCompatibleBitmap.argtypes = [
        wintypes.HDC, ctypes.c_int, ctypes.c_int
    ]
    _gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    _gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    _gdi32.SelectObject.restype = wintypes.HGDIOBJ
    _gdi32.BitBlt.argtypes = [
        wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD,
    ]
    _gdi32.BitBlt.restype = wintypes.BOOL
    _gdi32.GetDIBits.argtypes = [
        wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
        wintypes.LPVOID, wintypes.LPVOID, wintypes.UINT,
    ]
    _gdi32.GetDIBits.restype = ctypes.c_int
    _gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    _gdi32.DeleteObject.restype = wintypes.BOOL
    _gdi32.DeleteDC.argtypes = [wintypes.HDC]
    _gdi32.DeleteDC.restype = wintypes.BOOL

    class _BMINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD),
            ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG),
            ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG),
            ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    class _BMINFO(ctypes.Structure):
        _fields_ = [
            ("bmiHeader", _BMINFOHEADER),
            ("bmiColors", wintypes.DWORD * 3),
        ]


def _l32(value: int) -> int:
    """Valeur 32 bits signée acceptée par SetWindowLongW."""
    value &= 0xFFFFFFFF
    return value - 0x100000000 if value >= 0x80000000 else value


def enable_dpi_awareness() -> None:
    """Évite le flou et garde les coordonnées souris = pixels réels."""
    if not IS_WINDOWS:
        return
    try:
        set_ctx = _user32.SetProcessDpiAwarenessContext
        set_ctx.argtypes = [ctypes.c_void_p]
        set_ctx.restype = wintypes.BOOL
        if set_ctx(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
            return
    except Exception:
        pass
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
    except Exception:
        try:
            _user32.SetProcessDPIAware()
        except Exception:
            pass


def cursor_position() -> tuple[int, int]:
    """Position du curseur dans tout l'écran, même si la fenêtre n'a pas le focus."""
    if IS_WINDOWS:
        pt = wintypes.POINT()
        if _user32.GetCursorPos(ctypes.byref(pt)):
            return int(pt.x), int(pt.y)
    return pygame.mouse.get_pos()


def window_origin(hwnd: int) -> tuple[int, int]:
    if not IS_WINDOWS or not hwnd:
        return 0, 0
    rect = wintypes.RECT()
    if _user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return int(rect.left), int(rect.top)
    return 0, 0


def quit_hotkey_down() -> bool:
    """Ctrl+Alt+Q global (fonctionne même sans focus)."""
    if not IS_WINDOWS:
        return False
    g = _user32.GetAsyncKeyState
    return bool(
        (g(0x11) & 0x8000) and (g(0x12) & 0x8000) and (g(0x51) & 0x8000)
    )


def _class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(96)
    _user32.GetClassNameW(wintypes.HWND(hwnd), buf, 96)
    return buf.value


def _wallpaper_targets(progman: int, width: int, height: int) -> list[int]:
    """
    Cherche les fenêtres WorkerW qui servent de couche « papier peint ».

    Windows 10 : WorkerW est une fenêtre racine, sœur de SHELLDLL_DefView.
    Windows 11 : WorkerW est un enfant plein écran de Progman.
    Les deux cas sont gérés.
    """
    targets: list[int] = []
    min_w = max(320, int(width * 0.5))
    min_h = max(240, int(height * 0.5))

    def consider(hwnd) -> None:
        if _class_name(int(hwnd)) != "WorkerW":
            return
        rect = wintypes.RECT()
        if not _user32.GetWindowRect(wintypes.HWND(int(hwnd)), ctypes.byref(rect)):
            return
        rw = rect.right - rect.left
        rh = rect.bottom - rect.top
        if rw >= min_w and rh >= min_h and int(hwnd) not in targets:
            targets.append(int(hwnd))

    def child_cb(hwnd, _lparam):
        consider(hwnd)
        return True

    def top_cb(hwnd, _lparam):
        # WorkerW racine plein écran
        consider(hwnd)
        # WorkerW classique, frère du SHELLDLL_DefView
        if _user32.FindWindowExW(hwnd, None, "SHELLDLL_DefView", None):
            sibling = _user32.FindWindowExW(None, hwnd, "WorkerW", None)
            if sibling and int(sibling) not in targets:
                targets.append(int(sibling))
        return True

    _user32.EnumChildWindows(
        wintypes.HWND(progman), _WNDENUMPROC(child_cb), 0
    )
    _user32.EnumWindows(_WNDENUMPROC(top_cb), 0)
    return targets


def attach_to_desktop(hwnd: int, width: int, height: int) -> bool:
    """
    Reparente la fenêtre dans la couche WorkerW du bureau (derrière les icônes).
    C'est la technique utilisée par les moteurs de wallpaper animés.
    """
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        win = wintypes.HWND(hwnd)
        # Pas d'icône dans la barre des tâches, fenêtre non activable.
        ex = _user32.GetWindowLongW(win, -20)
        _user32.SetWindowLongW(win, -20, _l32(ex | 0x00000080 | 0x08000000))

        progman = _user32.FindWindowW("Progman", None)
        if not progman:
            return False

        result = ctypes.c_size_t(0)
        # Demande à Explorer de créer / exposer le WorkerW dédié.
        for wparam in (0x0D, 0x00):
            _user32.SendMessageTimeoutW(
                progman, 0x052C, wparam, 0, 0, 1000, ctypes.byref(result)
            )

        for target in _wallpaper_targets(int(progman), width, height):
            _user32.SetParent(win, wintypes.HWND(target))
            parent = _user32.GetAncestor(win, 1)  # GA_PARENT
            if parent and int(parent) == target:
                _user32.ShowWindow(win, 5)  # SW_SHOW
                _user32.SetWindowPos(
                    win, None, 0, 0, width, height,
                    0x0040 | 0x0010 | 0x0004,  # SHOWWINDOW|NOACTIVATE|NOZORDER
                )
                return True

        # Échec : on remet la fenêtre à la racine pour le mode de secours.
        _user32.SetParent(win, None)
        return False
    except Exception:
        return False


def make_fullscreen_topmost(hwnd: int, width: int, height: int) -> None:
    """Colle la fenêtre en plein écran au-dessus de la barre des tâches."""
    if not IS_WINDOWS or not hwnd:
        return
    try:
        win = wintypes.HWND(hwnd)
        topmost = wintypes.HWND(ctypes.c_void_p(-1).value)
        _user32.SetWindowPos(
            win, topmost, 0, 0, width, height,
            0x0040 | 0x0001 | 0x0002,  # SHOWWINDOW | NOSIZE | NOMOVE
        )
        _user32.ShowWindow(win, 5)
        _user32.SetForegroundWindow(win)
    except Exception:
        pass


def focus_window(hwnd: int) -> None:
    """Donne le focus clavier à la fenêtre (mode fenêtre / plein écran)."""
    if not IS_WINDOWS or not hwnd:
        return
    try:
        win = wintypes.HWND(hwnd)
        _user32.ShowWindow(win, 5)
        _user32.SetForegroundWindow(win)
        _user32.BringWindowToTop(win)
    except Exception:
        pass


def detach_from_desktop(hwnd: int, width: int, height: int) -> None:
    """Détache la fenêtre de la couche WorkerW et redevient une fenêtre racine."""
    if not IS_WINDOWS or not hwnd:
        return
    try:
        win = wintypes.HWND(hwnd)
        _user32.SetParent(win, None)
        style = _user32.GetWindowLongW(win, -16) & 0xFFFFFFFF
        # Retire WS_CHILD, remet WS_POPUP + WS_VISIBLE, sans capture souris.
        style = (style & ~0x40000000 & ~0x00000001) | 0x80000000 | 0x10000000
        _user32.SetWindowLongW(win, -16, _l32(style))
        _user32.SetWindowPos(
            win, None, 0, 0, width, height,
            0x0040 | 0x0010 | 0x0004,  # SHOWWINDOW | NOACTIVATE | NOZORDER
        )
        _user32.UpdateWindow(win)
    except Exception:
        pass


def place_behind_windows(hwnd: int, width: int, height: int) -> bool:
    """
    Mode de secours : fenêtre racine insérée juste au-dessus du bureau.

    C'est le meilleur compromis quand la couche WorkerW ne compose rien : le
    rendu s'affiche plein écran, reste sous toutes les fenêtres normales, ne
    vole pas le focus et laisse passer les clics vers le bureau.
    """
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        win = wintypes.HWND(hwnd)
        progman = _user32.FindWindowW("Progman", None)
        ex = _user32.GetWindowLongW(win, -20) & 0xFFFFFFFF
        # TOOLWINDOW | NOACTIVATE | TRANSPARENT (les clics traversent),
        # et surtout pas TOPMOST : la fenêtre doit rester sous les autres.
        ex = (ex | 0x00000080 | 0x08000000 | 0x00000020) & ~0x00000008
        _user32.SetWindowLongW(win, -20, _l32(ex))
        style = _user32.GetWindowLongW(win, -16) & 0xFFFFFFFF
        style = (style & ~0x40000000 & ~0x00000001) | 0x80000000 | 0x10000000
        _user32.SetWindowLongW(win, -16, _l32(style))
        # Quitte explicitement la bande « toujours au premier plan » : un simple
        # changement de style ne suffit pas, il faut passer par SetWindowPos.
        _user32.SetWindowPos(
            win, wintypes.HWND(ctypes.c_void_p(-2).value),  # HWND_NOTOPMOST
            0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010,
        )
        ok = _user32.SetWindowPos(
            win, progman or wintypes.HWND(1), 0, 0, width, height,
            0x0040 | 0x0010 | 0x0004,  # SHOWWINDOW | NOACTIVATE | NOZORDER
        )
        _user32.ShowWindow(win, 8)  # SW_SHOWNA
        return bool(ok)
    except Exception:
        return False


def window_alive(hwnd: int) -> bool:
    """Vérifie que la fenêtre est encore affichée (elle peut être masquée)."""
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        win = wintypes.HWND(hwnd)
        return bool(_user32.IsWindowVisible(win)) and not bool(_user32.IsIconic(win))
    except Exception:
        return False


def log(message: str) -> None:
    """Écrit un message même si la sortie standard a disparu (pythonw)."""
    try:
        print(f"[CyberEye] {message}", flush=True)
    except Exception:
        pass


def grab_screen(x: int, y: int, width: int, height: int):
    """
    Capture ce qui est réellement affiché à l'écran (zone demandée).

    Renvoie un tableau numpy (h, w, 3) RGB ou None. Sert à vérifier que le
    mode wallpaper est bien visible sur cette machine.
    """
    if not IS_WINDOWS:
        return None
    width = max(1, min(int(width), 1200))
    height = max(1, min(int(height), 1200))
    try:
        screen_dc = _user32.GetDC(None)
        mem_dc = _gdi32.CreateCompatibleDC(screen_dc)
        bitmap = _gdi32.CreateCompatibleBitmap(screen_dc, width, height)
        old = _gdi32.SelectObject(mem_dc, bitmap)
        _gdi32.BitBlt(mem_dc, 0, 0, width, height, screen_dc, int(x), int(y), 0x00CC0020)

        info = _BMINFO()
        info.bmiHeader.biSize = ctypes.sizeof(_BMINFOHEADER)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = -height  # de haut en bas
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        info.bmiHeader.biCompression = 0
        buffer = ctypes.create_string_buffer(width * height * 4)
        _gdi32.GetDIBits(
            mem_dc, bitmap, 0, height, buffer, ctypes.byref(info), 0
        )

        _gdi32.SelectObject(mem_dc, old)
        _gdi32.DeleteObject(bitmap)
        _gdi32.DeleteDC(mem_dc)
        _user32.ReleaseDC(None, screen_dc)

        arr = np.frombuffer(buffer, np.uint8).reshape(height, width, 4)
        return arr[:, :, 2::-1].copy()  # BGRA -> RGB
    except Exception:
        return None


# ---------------------------------------------------------------------------
#  Petits outils graphiques
# ---------------------------------------------------------------------------
def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if value < low else high if value > high else value


def smoothstep(x: float) -> float:
    x = clamp(x)
    return x * x * (3.0 - 2.0 * x)


def surf_from_array(arr: np.ndarray, fmt: str = "RGBA") -> pygame.Surface:
    """
    Convertit un tableau (h, w, 3|4) en Surface pygame.

    On passe par convert() / convert_alpha() : sans ça, chaque blit doit
    reconvertir le format pixel par pixel (4 à 10x plus lent).
    """
    h, w = arr.shape[:2]
    data = np.ascontiguousarray(arr).tobytes()
    surf = pygame.image.frombuffer(data, (w, h), fmt)
    if pygame.display.get_surface() is not None:
        surf = surf.convert_alpha() if fmt == "RGBA" else surf.convert()
    return surf


def radial_rgba(
    radius: float,
    color: tuple[int, int, int],
    alpha_max: int = 255,
    power: float = 2.0,
    aspect: float = 1.0,
) -> pygame.Surface:
    """Disque à dégradé radial (RGBA, bords doux)."""
    r = max(2, int(radius))
    size = r * 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.sqrt((xx + 0.5 - r) ** 2 + ((yy + 0.5 - r) * aspect) ** 2) / r
    a = (np.clip(1.0 - d, 0.0, 1.0) ** power * alpha_max).astype(np.uint8)
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = a
    return surf_from_array(arr)


def ring_rgba(
    radius: float,
    width: float,
    color: tuple[int, int, int],
    alpha: int = 180,
) -> pygame.Surface:
    """Anneau doux (pour l'iris / les reflets)."""
    r = max(3, int(radius))
    size = r * 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.sqrt((xx + 0.5 - r) ** 2 + (yy + 0.5 - r) ** 2)
    a = np.clip(1.0 - np.abs(d - r * 0.9) / max(1.0, width), 0.0, 1.0) ** 1.4
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = (a * alpha).astype(np.uint8)
    return surf_from_array(arr)


# ---------------------------------------------------------------------------
#  Application
# ---------------------------------------------------------------------------
N_EYE = 1.62  # exposant de la superellipse (forme de l'œil)


def motion_stats(prev: np.ndarray, gray: np.ndarray) -> tuple[float, float, float]:
    """
    Centre normalisé (-1..1) et énergie (0..1) du mouvement entre deux images.

    Les images sont de petites trames grises (160×120) déjà floutées : le
    seuillage élimine le bruit du capteur, puis les moments donnent le barycentre
    du mouvement. Aucune image n'est conservée.
    """
    diff = cv2.absdiff(prev, gray)
    _, mask = cv2.threshold(diff, 18, 255, cv2.THRESH_BINARY)
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.erode(mask, kernel, iterations=1)
    mask = cv2.dilate(mask, kernel, iterations=2)
    m = cv2.moments(mask, binaryImage=True)
    h, w = mask.shape[:2]
    if m["m00"] <= 0.0:
        return 0.0, 0.0, 0.0
    gx = (m["m10"] / m["m00"]) / w * 2.0 - 1.0
    gy = (m["m01"] / m["m00"]) / h * 2.0 - 1.0
    energy = min(1.0, (m["m00"] / 255.0) / float(w * h) * 8.0)
    return gx, gy, energy


class CameraMotion:
    """
    Lit la webcam dans un thread et en extrait le mouvement.

    Seuls le barycentre normalisé du mouvement, une énergie et un drapeau
    « sursaut » sont exposés. La vidéo ne quitte jamais la mémoire : rien n'est
    enregistré ni transmis.
    """

    def __init__(self, index: int = 0) -> None:
        self.index = index
        self.available = False
        self.error = ""
        self._lock = threading.Lock()
        self._gx = 0.0
        self._gy = 0.0
        self._energy = 0.0
        self._stamp = 0.0
        self._spike = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if cv2 is None:
            self.error = "opencv-python absent"
            return
        self._thread = threading.Thread(
            target=self._run, name="cybereye-cam", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=0.6)

    def _run(self) -> None:
        cap = None
        try:
            backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF] if IS_WINDOWS else [cv2.CAP_ANY]
            for backend in backends:
                try:
                    cap = cv2.VideoCapture(self.index, backend)
                except Exception:
                    cap = None
                if cap is not None and cap.isOpened():
                    break
                if cap is not None:
                    cap.release()
                cap = None
            if cap is None:
                self.error = "aucune caméra détectée"
                return
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
            cap.set(cv2.CAP_PROP_FPS, 30)
            ok, _ = cap.read()
            if not ok:
                self.error = "flux caméra inaccessible"
                return
            self.available = True
            prev = None
            last = time.perf_counter()
            while not self._stop.is_set():
                ok, frame = cap.read()
                if not ok or frame is None:
                    time.sleep(0.05)
                    continue
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                gray = cv2.resize(gray, (160, 120), interpolation=cv2.INTER_AREA)
                gray = cv2.GaussianBlur(gray, (9, 9), 0)
                if prev is not None:
                    mx, my, energy = motion_stats(prev, gray)
                    now = time.perf_counter()
                    with self._lock:
                        if energy > 0.003:
                            target_x = -mx  # miroir : la caméra voit à l'envers
                            target_y = my
                            self._gx += (target_x - self._gx) * 0.45
                            self._gy += (target_y - self._gy) * 0.45
                            self._energy = max(energy, self._energy * 0.82)
                            self._stamp = now
                            if energy > 0.055:
                                self._spike = True
                        else:
                            self._energy *= 0.88
                prev = gray
                wait = 0.03 - (time.perf_counter() - last)
                if wait > 0.0:
                    time.sleep(wait)
                last = time.perf_counter()
        except Exception as exc:
            self.error = str(exc)
        finally:
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass

    def poll(self) -> tuple[float, float, float, float, bool]:
        """(x, y, énergie, âge du dernier mouvement, sursaut consommable)."""
        now = time.perf_counter()
        with self._lock:
            age = now - self._stamp
            gx, gy, energy = self._gx, self._gy, self._energy
            spike = self._spike
            self._spike = False
        if age > 1.0:
            energy *= 0.4
        return gx, gy, energy, age, spike

    def status(self) -> str:
        if self.available:
            return "caméra active"
        return self.error or "caméra indisponible"


class CyberEye:
    def __init__(self, opts: "Options") -> None:
        self.opts = opts
        self.rng = random.Random(opts.seed)
        self.nprng = np.random.default_rng(opts.seed)

        self.t = 0.0
        self.running = True
        self.mode = "window"
        self.hwnd = 0
        self.w = 1
        self.h = 1

        # Regard / paupières
        self.gaze = [0.0, 0.0]
        self.gaze_target = [0.0, 0.0]
        self.saccade = [0.0, 0.0]
        self.saccade_t = 0.0
        self.speed = 0.0
        self.pupil = 0.37
        self.blink = 0.0
        self.blink_t0: float | None = None
        self.blink_close = 0.09
        self.blink_hold = 0.04
        self.blink_open = 0.18
        self.blink_double = False
        self.next_blink = time.perf_counter() + 1.4
        self.blink_count = 0

        # Curseur
        self.cursor = (0, 0)
        self.last_cursor: tuple[int, int] | None = None
        self.mock_cursor: tuple[float, float] | None = None
        self.origin = (0, 0)
        self.origin_t = 0.0

        # FPS (statistique interne)
        self.fps = 60.0

        # Caméra
        self.camera: CameraMotion | None = None
        self.cam_energy = 0.0
        self.cam_last_blink = 0.0

        # Surfaces dynamiques
        self.eye_layer: pygame.Surface
        self.lid1: pygame.Surface

        self._setup_window()
        self._build_all()
        self._apply_mode()
        self._start_camera()

        if self.opts.snapshot:
            self._make_snapshot()

    # -- fenêtre ------------------------------------------------------------
    def _setup_window(self) -> None:
        enable_dpi_awareness()
        pygame.display.init()
        pygame.font.init()

        try:
            desktop = pygame.display.get_desktop_sizes()[0]
        except Exception:
            desktop = (1920, 1080)
        desk_w, desk_h = desktop

        mode = self.opts.mode
        if mode == "auto":
            mode = "wallpaper" if IS_WINDOWS else "window"
        if not IS_WINDOWS and mode in ("wallpaper", "desktop"):
            mode = "fullscreen"
        if self.opts.snapshot and mode in ("wallpaper", "desktop"):
            mode = "window"

        if mode == "window":
            w, h = self._parse_size(self.opts.size)
            if not self.opts.snapshot:
                w = min(w, desk_w)
                h = min(h, desk_h)
            x = max(0, (desk_w - w) // 2)
            y = max(0, (desk_h - h) // 3)
            os.environ["SDL_VIDEO_WINDOW_POS"] = f"{x},{y}"
        else:
            w, h = desk_w, desk_h
            os.environ["SDL_VIDEO_WINDOW_POS"] = "0,0"

        try:
            self.screen = pygame.display.set_mode((w, h), pygame.NOFRAME)
        except pygame.error as exc:
            _die(f"Impossible de créer la fenêtre : {exc}")

        self.w, self.h = self.screen.get_size()
        pygame.display.set_caption(APP_NAME)
        self._make_icon()

        self.mode = mode
        try:
            self.hwnd = int(pygame.display.get_wm_info().get("window", 0) or 0)
        except Exception:
            self.hwnd = 0
        self.keep_t = 0.0

    def _apply_mode(self) -> None:
        """
        Choisit le calque d'affichage réellement visible sur cette machine.

        Le reparentage WorkerW réussit presque toujours, mais certains
        pilotes / versions de Windows 11 ne composent jamais la fenêtre :
        elle devient alors invisible. On le vérifie en affichant un marqueur
        et en le cherchant dans une capture d'écran, puis on dégrade
        proprement (calque au-dessus du bureau, puis plein écran).
        """
        if self.opts.snapshot or not IS_WINDOWS or not self.hwnd:
            return

        requested = self.opts.mode
        if requested == "window":
            self.mode = "window"
            focus_window(self.hwnd)
            log("Mode fenêtre. Échap ou Ctrl+Alt+Q pour quitter.")
            return

        if requested in ("auto", "wallpaper"):
            if attach_to_desktop(self.hwnd, self.w, self.h) and self._probe_visible():
                self.mode = "wallpaper"
                log("Mode wallpaper actif (calque WorkerW). Ctrl+Alt+Q pour quitter.")
                return
            detach_from_desktop(self.hwnd, self.w, self.h)

        if requested in ("auto", "wallpaper", "desktop"):
            if place_behind_windows(self.hwnd, self.w, self.h) and self._probe_visible(
                boost=True
            ):
                self.mode = "desktop"
                log("Fond de bureau actif (calque sous les fenêtres). Ctrl+Alt+Q pour quitter.")
                return

        self.mode = "fullscreen"
        make_fullscreen_topmost(self.hwnd, self.w, self.h)
        if requested == "fullscreen":
            log("Mode plein écran. Échap ou Ctrl+Alt+Q pour quitter.")
        else:
            log(
                "Fond de bureau indisponible sur ce système : passage en plein "
                "écran. Ctrl+Alt+Q pour quitter."
            )

    def _start_camera(self) -> None:
        """Démarre la webcam (si demandée et disponible)."""
        if self.opts.snapshot or self.opts.camera == "off":
            return
        cam = CameraMotion(self.opts.camera_index)
        cam.start()
        self.camera = cam
        deadline = time.perf_counter() + 1.5
        while time.perf_counter() < deadline:
            if cam.available or cam.error:
                break
            time.sleep(0.04)
        if cam.available:
            log("Caméra activée : l'œil réagit à chaque mouvement devant lui.")
        else:
            log(f"Caméra indisponible ({cam.status()}) : suivi souris uniquement.")

    def _probe_visible(self, boost: bool = False) -> bool:
        """
        Vérifie par capture d'écran que le rendu est bien affiché.

        `boost` place brièvement la fenêtre au premier plan : sans cela une
        simple console ouverte devant le marqueur provoquerait un faux négatif.
        """
        if self.opts.snapshot or not IS_WINDOWS or not self.hwnd:
            return True
        try:
            rw, rh = 280, 150
            x = max(0, (self.w - rw) // 2)
            y = max(1, int(self.h * 0.12))
            marker = pygame.Surface((rw, rh))
            marker.fill((255, 0, 255))

            if boost:
                topmost = wintypes.HWND(ctypes.c_void_p(-1).value)
                _user32.SetWindowPos(
                    wintypes.HWND(self.hwnd), topmost, 0, 0, 0, 0,
                    0x0001 | 0x0002 | 0x0010 | 0x0040,
                )

            for _ in range(3):
                self._draw()
                self.screen.blit(marker, (x, y))
                pygame.display.flip()
                pygame.event.pump()
                time.sleep(0.06)

            shot = grab_screen(x, y, rw, rh)

            self._draw()
            pygame.display.flip()

            if boost:
                place_behind_windows(self.hwnd, self.w, self.h)

            if shot is None:
                return True
            red = shot[:, :, 0].astype(np.int16)
            green = shot[:, :, 1].astype(np.int16)
            blue = shot[:, :, 2].astype(np.int16)
            hit = ((red > 170) & (blue > 170) & (green < 100)).mean()
            return bool(hit > 0.5)
        except Exception:
            return True

    def _ensure_layer(self) -> None:
        """Remet le calque en place s'il a été masqué (Win+D, résolution...)."""
        if self.mode not in ("wallpaper", "desktop") or not self.hwnd:
            return
        now = time.perf_counter()
        if now < self.keep_t:
            return
        self.keep_t = now + 1.2
        if window_alive(self.hwnd):
            if self.mode == "desktop":
                # Redevenir le premier calque au-dessus du bureau.
                place_behind_windows(self.hwnd, self.w, self.h)
            return
        if self.mode == "wallpaper":
            attach_to_desktop(self.hwnd, self.w, self.h)
        else:
            place_behind_windows(self.hwnd, self.w, self.h)
        log("Calque de bureau restauré.")

    def _parse_size(self, value: str | None) -> tuple[int, int]:
        if not value:
            return 1600, 900
        try:
            sep = "x" if "x" in value.lower() else ","
            parts = value.lower().split(sep)
            return max(640, int(parts[0])), max(400, int(parts[1]))
        except Exception:
            return 1600, 900

    def _make_icon(self) -> None:
        try:
            icon = pygame.Surface((64, 64), pygame.SRCALPHA)
            pygame.draw.circle(icon, (5, 8, 12), (32, 32), 31)
            pygame.draw.circle(icon, (112, 22, 22), (32, 32), 17)
            pygame.draw.circle(icon, (236, 72, 60), (32, 32), 13, 2)
            pygame.draw.circle(icon, (3, 5, 7), (32, 32), 6)
            pygame.draw.circle(icon, (255, 230, 224), (26, 25), 3)
            pygame.display.set_icon(icon)
        except Exception:
            pass

    # -- géométrie ----------------------------------------------------------
    def _build_all(self) -> None:
        self.w, self.h = self.screen.get_size()
        self.rx = min(self.w * 0.29, self.h * 0.45)
        self.cx = self.w * 0.5
        # léger décalage : la paupière haute est plus grande que la basse,
        # ce qui centre optiquement la fente de l'œil à l'écran.
        self.cy = self.h * 0.5 + self.rx * 0.06
        self.ry_u = self.rx * 0.44
        self.ry_l = self.rx * 0.32

        margin = max(26, int(self.rx * 0.075))
        self.bbox = pygame.Rect(
            int(self.cx - self.rx) - margin,
            int(self.cy - self.ry_u) - margin,
            int(self.rx * 2) + margin * 2,
            int(self.ry_u + self.ry_l) + margin * 2,
        )
        self.ecx = self.cx - self.bbox.x
        self.ecy = self.cy - self.bbox.y

        self.iris_d = max(24, int((self.ry_u + self.ry_l) * 0.88))
        self.IR = self.iris_d * 0.5
        self.max_dx = max(4.0, self.rx - self.IR * 0.92)
        self.max_dy_up = max(3.0, self.ry_u - self.IR * 0.66)
        self.max_dy_down = max(3.0, self.ry_l - self.IR * 0.66)

        self.xs = np.linspace(-1.0, 1.0, 168, dtype=np.float64)
        base = np.clip(1.0 - np.abs(self.xs) ** N_EYE, 0.0, 1.0) ** (1.0 / N_EYE)
        self.ys_top = -self.ry_u * base
        self.ys_bot = self.ry_l * base

        self.top_pts = [
            (self.ecx + x * self.rx, self.ecy + y)
            for x, y in zip(self.xs, self.ys_top)
        ]
        self.bot_pts = [
            (self.ecx + x * self.rx, self.ecy + y)
            for x, y in zip(self.xs, self.ys_bot)
        ]
        self.outline = self.top_pts + list(reversed(self.bot_pts))

        bw, bh = self.bbox.size
        self.eye_layer = pygame.Surface((bw, bh), pygame.SRCALPHA)
        self.lid1 = pygame.Surface((bw, bh), pygame.SRCALPHA)
        self.shadow_cache: dict[int, pygame.Surface] = {}

        self.mask = self._make_mask()
        self.sclera = self._make_sclera()
        self.iris = self._make_iris()
        self.iris_glow = self._make_glows()
        self.pupil_base = self._make_pupil()
        self.pupil_cache: dict[int, pygame.Surface] = {}
        self.spec_big, self.spec_dot = self._make_speculars()
        self.spec_small = pygame.transform.smoothscale(
            self.spec_dot,
            (max(3, self.spec_dot.get_width() // 2),
             max(3, self.spec_dot.get_height() // 2)),
        )
        self.corner_glow_l, self.corner_glow_r = self._make_corners()

    def _make_snapshot(self) -> None:
        self.mock_cursor = (self.w * 0.635, self.h * 0.385)
        self.next_blink = time.perf_counter() + 10_000.0
        for _ in range(48):
            self._update(1 / 60.0)
        self.blink = 0.0
        self._draw()
        try:
            pygame.image.save(self.screen, self.opts.snapshot)
            print(f"[CyberEye] Aperçu enregistré : {self.opts.snapshot}")
        finally:
            pygame.quit()
        raise SystemExit(0)


    # -- textures -----------------------------------------------------------
    def _make_mask(self) -> pygame.Surface:
        """Masque anti-aliasé de la fente palpébrale (superellipse)."""
        bw, bh = self.bbox.size
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        x = (xx + 0.5) - self.ecx
        y = (yy + 0.5) - self.ecy
        ry = np.where(y < 0.0, self.ry_u, self.ry_l).astype(np.float32)
        ax = np.abs(x / self.rx)
        ay = np.abs(y / ry)
        v = ax ** N_EYE + ay ** N_EYE - 1.0
        gx = N_EYE * np.power(ax, N_EYE - 1.0) / self.rx
        gy = N_EYE * np.power(ay, N_EYE - 1.0) / ry
        dist = v / (np.sqrt(gx * gx + gy * gy) + 1e-6)
        alpha = (np.clip(0.5 - dist, 0.0, 1.0) * 255.0).astype(np.uint8)
        arr = np.zeros((bh, bw, 4), np.uint8)
        arr[..., 0:3] = 255
        arr[..., 3] = alpha
        return surf_from_array(arr)

    def _make_sclera(self) -> pygame.Surface:
        """Sclère sombre, sphérique, avec de fines veinules."""
        bw, bh = self.bbox.size
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        X = (xx + 0.5) - self.ecx
        Y = (yy + 0.5) - self.ecy
        hgt = self.ry_u + self.ry_l
        t = np.clip((Y + self.ry_u) / hgt, 0.0, 1.0)

        top = np.array([58, 24, 26], np.float32)
        bot = np.array([12, 4, 6], np.float32)
        col = top * (1.0 - t[..., None]) + bot * t[..., None]

        # ombrage sphérique (plus clair au centre, plus sombre vers les bords)
        d = np.sqrt(
            (X / (self.rx * 1.04)) ** 2
            + ((Y + self.ry_u * 0.10) / (hgt * 0.60)) ** 2
        )
        shade = 1.0 - 0.44 * np.clip(d, 0.0, 1.4) ** 1.7
        col *= shade[..., None]

        # reflet humide diffus en haut à gauche (lumière chaude)
        gloss = np.exp(
            -(
                ((X + self.rx * 0.34) / (self.rx * 0.64)) ** 2
                + ((Y + hgt * 0.30) / (hgt * 0.44)) ** 2
            )
        )
        col += gloss[..., None] * np.array([16, 7, 8], np.float32)

        # rebond lumineux rouge sombre en bas (ambiance)
        bounce = np.clip((t - 0.58) / 0.42, 0.0, 1.0) ** 2
        col += bounce[..., None] * np.array([30, 5, 5], np.float32)

        # coins plus sombres
        corner = np.exp(-(((np.abs(X) - self.rx * 0.86) / (self.rx * 0.20)) ** 2))
        corner *= np.exp(-((Y / (self.ry_u * 0.95)) ** 2))
        col *= (1.0 - 0.62 * corner)[..., None]

        # grain très fin
        col += self.nprng.normal(0.0, 1.7, (bh, bw, 1))

        arr = np.zeros((bh, bw, 4), np.uint8)
        arr[..., 0:3] = np.clip(col, 0, 255).astype(np.uint8)
        arr[..., 3] = 255
        sclera = surf_from_array(arr)

        # veinules organiques dans les coins
        veins = pygame.Surface((bw, bh), pygame.SRCALPHA)
        for side in (-1, 1):
            for _ in range(5):
                x0 = self.ecx + side * self.rx * self.rng.uniform(0.82, 0.96)
                y0 = self.ecy + self.rng.uniform(-0.15, 0.42) * self.ry_l
                pts = [(x0, y0)]
                for _ in range(self.rng.randint(5, 9)):
                    x0 -= side * self.rng.uniform(7.0, 30.0)
                    y0 += self.rng.uniform(-10.0, 10.0)
                    pts.append((x0, y0))
                ink = (132, 32, 34, self.rng.randint(18, 40))
                pygame.draw.lines(veins, ink, False, [(int(a), int(b)) for a, b in pts], 1)
        sclera.blit(veins, (0, 0))
        return sclera

    def _make_iris(self) -> pygame.Surface:
        """Iris procédural : fibres radiales, collerette, anneau limbique."""
        S = max(16, self.iris_d)
        c = S * 0.5
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        dx = (xx + 0.5) - c
        dy = (yy + 0.5) - c
        rr = np.sqrt(dx * dx + dy * dy)
        r = rr / self.IR
        th = np.arctan2(dy, dx)

        core = np.array([40, 6, 8], np.float32)
        mid = np.array([82, 12, 14], np.float32)
        edge = np.array([12, 2, 3], np.float32)

        a = np.clip(r / 0.55, 0.0, 1.0)[..., None]
        b = np.clip((r - 0.55) / 0.45, 0.0, 1.0)[..., None]
        col = core * (1.0 - a) + mid * a
        col = col * (1.0 - b) + edge * b

        # fibres
        f1 = 0.5 + 0.5 * np.sin(th * 197.0 + 2.3 * np.sin(th * 9.0) + 1.1)
        f2 = 0.5 + 0.5 * np.sin(th * 331.0 + 4.1 * np.sin(th * 23.0) + 2.7)
        fib = 0.64 * f1 + 0.36 * f2
        env = (
            np.clip((r - 0.30) / 0.10, 0.0, 1.0)
            * np.clip((1.0 - r) / 0.12, 0.0, 1.0)
        )
        col += (fib * env)[..., None] * np.array([128, 20, 18], np.float32)

        # collerette lumineuse
        collar = np.exp(-((r - 0.445) / 0.030) ** 2)
        col += collar[..., None] * np.array([62, 6, 6], np.float32)
        col *= (1.0 - 0.22 * np.exp(-((r - 0.505) / 0.025) ** 2))[..., None]

        # anneau limbique + liseré
        limb = np.exp(-((r - 0.935) / 0.042) ** 2)
        col *= (1.0 - 0.80 * limb)[..., None]
        rim = np.exp(-((r - 0.978) / 0.013) ** 2)
        col += rim[..., None] * np.array([124, 18, 16], np.float32)

        # cryptes (petites zones sombres)
        nx = dx / self.IR
        ny = dy / self.IR
        for _ in range(9):
            ang = self.rng.uniform(0.0, math.tau)
            rad = self.rng.uniform(0.50, 0.86)
            bx, by = math.cos(ang) * rad, math.sin(ang) * rad
            w = self.rng.uniform(0.045, 0.085)
            h = self.rng.uniform(0.07, 0.14)
            blob = np.exp(-(((nx - bx) / w) ** 2 + ((ny - by) / h) ** 2))
            col *= (1.0 - 0.30 * blob)[..., None]

        alpha = np.clip(((1.0 - r) * self.IR) + 0.5, 0.0, 1.0)

        arr = np.zeros((S, S, 4), np.uint8)
        arr[..., 0:3] = np.clip(col, 0, 255).astype(np.uint8)
        arr[..., 3] = (alpha * 255.0).astype(np.uint8)
        return surf_from_array(arr)

    def _make_pupil(self) -> pygame.Surface:
        """Pupille noire à bord doux (redimensionnée selon la dilatation)."""
        S, c, R = 512, 256.0, 200.0
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        d = np.sqrt((xx + 0.5 - c) ** 2 + (yy + 0.5 - c) ** 2) / R
        alpha = np.clip((1.0 - d) * R + 0.5, 0.0, 1.0)
        rim = np.clip((d - 0.90) / 0.10, 0.0, 1.0)
        rgb = np.array([2, 2, 3], np.float32) + rim[..., None] * np.array(
            [16, 3, 3], np.float32
        )
        arr = np.zeros((S, S, 4), np.uint8)
        arr[..., 0:3] = np.clip(rgb, 0, 255).astype(np.uint8)
        arr[..., 3] = (alpha * 255.0).astype(np.uint8)
        return surf_from_array(arr)

    def _make_glows(self) -> pygame.Surface:
        wide = radial_rgba(self.IR * 2.4, (150, 22, 20), 40, power=3.0)
        core = radial_rgba(self.IR * 1.55, (224, 60, 48), 46, power=2.6)
        wide.blit(core, core.get_rect(center=wide.get_rect().center))
        return wide

    def _make_speculars(self) -> tuple[pygame.Surface, pygame.Surface]:
        big = radial_rgba(self.IR * 0.30, (255, 226, 219), 82, power=2.4)
        dot = radial_rgba(self.IR * 0.095, (255, 248, 246), 236, power=1.5)
        return big, dot

    def _make_corners(self) -> tuple[pygame.Surface, pygame.Surface]:
        left = radial_rgba(max(6.0, self.IR * 0.18), (255, 104, 92), 30, power=2.0)
        right = radial_rgba(max(5.0, self.IR * 0.13), (255, 136, 122), 24, power=2.1)
        return left, right

    # -- logique ------------------------------------------------------------
    def _update(self, dt: float) -> None:
        self.t += dt
        now = time.perf_counter()

        # position du curseur (globale, indépendante du focus)
        if not self.opts.snapshot and IS_WINDOWS and self.hwnd and now >= self.origin_t:
            self.origin = window_origin(self.hwnd)
            self.origin_t = now + 0.5
        if self.mock_cursor is not None:
            gx, gy = self.mock_cursor
        elif IS_WINDOWS:
            wx, wy = cursor_position()
            gx, gy = wx - self.origin[0], wy - self.origin[1]
        else:
            gx, gy = pygame.mouse.get_pos()
        self.cursor = (gx, gy)

        # caméra : le moindre mouvement devant l'écran attire le regard
        cam_active = False
        if self.camera is not None:
            cgx, cgy, cenergy, cage, cspike = self.camera.poll()
            self.cam_energy += (cenergy - self.cam_energy) * min(1.0, dt * 6.0)
            if cage < 0.6:
                cam_active = True
            if cspike and self.blink_t0 is None and now - self.cam_last_blink > 1.6:
                # sursaut : petit clignement réflexe
                self.next_blink = now
                self.cam_last_blink = now

        # cible du regard, normalisée puis bornée au disque unité
        if cam_active:
            nx = cgx * 0.92
            ny = cgy * 0.92
        else:
            nx = (gx - self.cx) / max(1.0, self.w * 0.40)
            ny = (gy - self.cy) / max(1.0, self.h * 0.30)
        mag = math.hypot(nx, ny)
        if mag > 1.0:
            nx /= mag
            ny /= mag

        # micro-saccades permanentes (vie de l'œil)
        self.saccade_t -= dt
        if self.saccade_t <= 0.0:
            amp = self.rng.uniform(0.004, 0.020)
            self.saccade = [self.rng.uniform(-amp, amp) for _ in range(2)]
            self.saccade_t = self.rng.uniform(0.25, 1.10)
        tx = nx + self.saccade[0]
        ty = ny + self.saccade[1]
        k = 1.0 - math.exp(-dt * 9.5)
        self.gaze[0] += (tx - self.gaze[0]) * k
        self.gaze[1] += (ty - self.gaze[1]) * k

        # vitesse du curseur -> dilatation de la pupille
        if self.last_cursor is not None:
            dist = math.hypot(gx - self.last_cursor[0], gy - self.last_cursor[1])
            sp = dist / max(dt, 1e-3)
            self.speed += (min(sp, 6000.0) - self.speed) * min(1.0, dt * 5.0)
        self.last_cursor = (gx, gy)
        target_pupil = (
            0.365
            + 0.055 * min(1.0, self.speed / 2600.0)
            + 0.012 * math.sin(self.t * 1.1)
            + 0.075 * self.cam_energy
        )
        self.pupil += (target_pupil - self.pupil) * min(1.0, dt * 3.5)

        # machine à états du clignement
        if self.blink_t0 is None:
            if now >= self.next_blink:
                self.blink_t0 = now
                self.blink_close = self.rng.uniform(0.075, 0.105)
                self.blink_hold = self.rng.uniform(0.025, 0.055)
                self.blink_open = self.rng.uniform(0.145, 0.230)
                self.blink_double = self.rng.random() < 0.16
        else:
            t = now - self.blink_t0
            close_end = self.blink_close
            hold_end = close_end + self.blink_hold
            open_end = hold_end + self.blink_open
            if t < close_end:
                self.blink = smoothstep(t / close_end)
            elif t < hold_end:
                self.blink = 1.0
            elif t < open_end:
                u = (t - hold_end) / self.blink_open
                self.blink = (1.0 - u) ** 3
            else:
                self.blink = 0.0
                self.blink_t0 = None
                self.blink_count += 1
                if self.blink_double:
                    self.next_blink = now + 0.22
                    self.blink_double = False
                else:
                    self.next_blink = now + self.rng.uniform(2.8, 8.5)


        if not self.opts.snapshot:
            self.fps += (1.0 / max(dt, 1e-4) - self.fps) * 0.08

    def _iris_center(self) -> tuple[int, int]:
        gx, gy = self.gaze
        jx = math.sin(self.t * 1.7) * 0.5 + math.sin(self.t * 4.3) * 0.22
        jy = math.cos(self.t * 1.3) * 0.45
        ox = gx * self.max_dx + jx
        oy = gy * (self.max_dy_down if gy > 0.0 else self.max_dy_up) + jy
        return int(self.cx + ox), int(self.cy + oy)

    def _lid_state(self) -> tuple[float, float]:
        """Ouverture des paupières : (haute, basse) en fraction de la fente."""
        base = 0.028 + 0.075 * max(0.0, self.gaze[1])
        lid = base + (0.56 - base) * self.blink
        lower = 0.44 * self.blink
        return clamp(lid), clamp(lower)

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and self.mode not in ("wallpaper", "desktop")
            ):
                self.running = False
        if IS_WINDOWS and quit_hotkey_down():
            self.running = False


    # -- rendu de l'œil ------------------------------------------------------
    def _shadow_for(self, lid: float) -> pygame.Surface:
        """Ombre douce sous la paupière, précalculée par niveau d'ouverture."""
        key = int(round(clamp(lid, 0.0, 0.62) * 48.0))
        cached = self.shadow_cache.get(key)
        if cached is not None:
            return cached
        if len(self.shadow_cache) > 30:
            self.shadow_cache.clear()

        level = key / 48.0
        top = self.ys_top
        span = self.ys_bot - top
        edge = top + level * span
        xs = self.xs
        rx, ecx, ecy = self.rx, self.ecx, self.ecy
        bw, bh = self.bbox.size
        # surface réduite : l'ombre ne descend jamais sous la paupière basse
        comp_h = min(bh, int(0.62 * bh) + 56)
        shadow = pygame.Surface((bw, comp_h), pygame.SRCALPHA)
        step = 4.0
        for k in range(11):
            alpha = int(96.0 * math.exp(-k / 4.0))
            if alpha < 2:
                break
            p1 = [(ecx + xs[i] * rx, ecy + float(edge[i]) + k * step)
                  for i in range(len(xs))]
            p2 = [(ecx + xs[i] * rx, ecy + float(edge[i]) + (k + 1) * step)
                  for i in range(len(xs))]
            poly = p1 + p2[::-1]
            pygame.draw.polygon(
                shadow, (0, 0, 0, alpha), [(int(a), int(b)) for a, b in poly]
            )
        shadow.blit(
            self.mask, (0, 0),
            area=(0, 0, bw, comp_h),
            special_flags=pygame.BLEND_RGBA_MULT,
        )
        self.shadow_cache[key] = shadow
        return shadow

    def _render_eye(self) -> pygame.Surface:
        bw, bh = self.bbox.size
        iix, iiy = self._iris_center()
        lx = iix - self.bbox.x
        ly = iiy - self.bbox.y
        rx, ecx, ecy = self.rx, self.ecx, self.ecy

        eye = self.eye_layer
        eye.fill((0, 0, 0, 0))
        eye.blit(self.sclera, (0, 0))
        eye.blit(self.iris, (int(lx - self.IR), int(ly - self.IR)))

        # pupille dilatée
        pupil_r = max(4.0, self.IR * self.pupil * 1.18)
        psize = max(12, int(pupil_r * 2.56))
        psize -= psize % 2
        psurf = self.pupil_cache.get(psize)
        if psurf is None:
            if len(self.pupil_cache) > 40:
                self.pupil_cache.clear()
            psurf = pygame.transform.smoothscale(self.pupil_base, (psize, psize))
            self.pupil_cache[psize] = psurf
        eye.blit(psurf, (int(lx - psize / 2), int(ly - psize / 2)))

        # reflets cornéens (attachés au globe, ils suivent le regard)
        sb, sd = self.spec_big, self.spec_dot
        eye.blit(
            sb,
            sb.get_rect(center=(int(lx - self.IR * 0.30), int(ly - self.IR * 0.42))),
        )
        eye.blit(
            sd,
            sd.get_rect(center=(int(lx - self.IR * 0.15), int(ly - self.IR * 0.28))),
        )
        eye.blit(
            self.spec_small,
            self.spec_small.get_rect(
                center=(int(lx + self.IR * 0.33), int(ly + self.IR * 0.34))
            ),
        )

        # découpe selon la fente palpébrale
        eye.blit(self.mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        # position des paupières
        lid, lower = self._lid_state()
        top = self.ys_top
        bot = self.ys_bot
        span = bot - top
        edge = top + lid * span
        low_edge = bot - lower * span

        # ombre portée de la paupière supérieure sur le globe (cache)
        eye.blit(self._shadow_for(lid), (0, 0))

        edge_pts = [
            (ecx + self.xs[i] * rx, ecy + float(edge[i]))
            for i in range(len(self.xs))
        ]
        low_pts = [
            (ecx + self.xs[i] * rx, ecy + float(low_edge[i]))
            for i in range(len(self.xs))
        ]

        # paupières en 1x, bords lissés par aalines
        lid1 = self.lid1
        lid1.fill((0, 0, 0, 0))
        pygame.draw.aalines(lid1, (16, 4, 5), True, self.outline)

        # paupière inférieure (d'abord : la supérieure doit la recouvrir)
        lower_poly = list(low_pts) + list(reversed(self.bot_pts))
        pygame.draw.polygon(lid1, (7, 2, 3, 255), lower_poly)
        pygame.draw.lines(lid1, (28, 5, 6, 255), False, low_pts, 6)
        pygame.draw.lines(lid1, (138, 24, 22, 255), False, low_pts, 2)
        pygame.draw.aalines(lid1, (182, 46, 40), False, low_pts)

        # paupière supérieure
        upper_poly = list(self.top_pts) + list(reversed(edge_pts))
        pygame.draw.polygon(lid1, (5, 1, 2, 255), upper_poly)
        pygame.draw.lines(lid1, (34, 6, 7, 255), False, edge_pts, 7)
        dim = 1.0 - 0.35 * self.blink
        rim = (int(150 * dim), int(28 * dim), int(26 * dim))
        pygame.draw.lines(lid1, rim, False, edge_pts, 2)
        pygame.draw.aalines(
            lid1,
            (int(206 * dim), int(58 * dim), int(50 * dim)),
            False,
            edge_pts,
        )

        eye.blit(lid1, (0, 0))

        # coins humides (s'estompent quand l'œil se ferme)
        cdim = int(255 * (1.0 - 0.85 * self.blink))
        self.corner_glow_l.set_alpha(cdim)
        self.corner_glow_r.set_alpha(cdim)
        eye.blit(
            self.corner_glow_l,
            self.corner_glow_l.get_rect(
                center=(int(ecx - rx * 0.945), int(ecy + 4))
            ),
        )
        eye.blit(
            self.corner_glow_r,
            self.corner_glow_r.get_rect(
                center=(int(ecx + rx * 0.955), int(ecy + 2))
            ),
        )
        return eye

    # -- rendu général ------------------------------------------------------
    def _draw(self) -> None:
        s = self.screen
        s.fill((0, 0, 0))

        # halo rouge de l'iris (s'éteint quand l'œil se ferme)
        lid, _lower = self._lid_state()
        dim = clamp(1.0 - lid * 1.45)
        iix, iiy = self._iris_center()
        if dim > 0.02:
            glow = self.iris_glow
            glow.set_alpha(int(255 * dim))
            s.blit(glow, glow.get_rect(center=(iix, iiy)))

        s.blit(self._render_eye(), self.bbox.topleft)
    def run(self) -> None:
        clock = pygame.time.Clock()
        try:
            while self.running:
                dt = clock.tick(self.opts.fps) / 1000.0
                self._handle_events()
                if not self.running:
                    break
                self._update(min(dt, 0.05))
                self._draw()
                pygame.display.flip()
                self._ensure_layer()
        finally:
            if self.camera is not None:
                self.camera.stop()
                self.camera = None
            pygame.quit()
        log("Arrêt.")


# ---------------------------------------------------------------------------
#  CLI
# ---------------------------------------------------------------------------
class Options:
    def __init__(self, args: argparse.Namespace) -> None:
        self.mode = args.mode
        self.size = args.size
        self.fps = args.fps
        self.seed = args.seed
        self.snapshot = args.snapshot
        self.camera = args.camera
        self.camera_index = args.camera_index


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="CyberEye",
        description="Œil cybernétique animé qui suit la souris et réagit à la webcam.",
    )
    parser.add_argument(
        "--mode",
        choices=["auto", "wallpaper", "desktop", "fullscreen", "window"],
        default="auto",
        help=(
            "wallpaper = calque WorkerW derrière les icônes ; desktop = calque "
            "au-dessus du bureau ; fullscreen = plein écran au premier plan ; "
            "window = fenêtre de test (défaut : auto)"
        ),
    )
    parser.add_argument(
        "--size",
        default=None,
        metavar="LxH",
        help="taille de la fenêtre en mode window (ex: 1600x900)",
    )
    parser.add_argument("--fps", type=int, default=60, help="images par seconde (60 par défaut)")
    parser.add_argument("--seed", type=int, default=7, help="graine aléatoire du rendu procédural")
    parser.add_argument(
        "--camera",
        choices=["auto", "on", "off"],
        default="auto",
        help=(
            "réaction aux mouvements de la webcam : auto = si une caméra est "
            "disponible, on = force, off = désactive"
        ),
    )
    parser.add_argument(
        "--camera-index",
        type=int,
        default=0,
        help="index de la webcam (0 par défaut)",
    )
    parser.add_argument(
        "--snapshot",
        default=None,
        metavar="FICHIER.png",
        help="rend une image fixe puis quitte (aperçu / test)",
    )
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {VERSION}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if args.fps < 15:
        args.fps = 15
    app = CyberEye(Options(args))
    app.run()


if __name__ == "__main__":
    main()

