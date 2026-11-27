"""
Módulo de Interfaz de Usuario (HUD), Menú Principal, Guía de Controles y Mini-mapa.
"""

import os
import pygame
import math
import random
from config import (
    ANCHO_PANTALLA, ALTO_PANTALLA, MUNDO_ANCHO, MUNDO_ALTO,
    COLOR_VIDA, COLOR_ESTAMINA, COLOR_ORO
)
from escenario import obtener_dimensiones_sala

_CACHE_ICONO_MONEDA = None


def cargar_icono_moneda(tamano=22):
    global _CACHE_ICONO_MONEDA
    if _CACHE_ICONO_MONEDA is not None:
        return _CACHE_ICONO_MONEDA

    posibles_rutas = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ImagenesJuego", "SpriteMoneda.png"),
        os.path.join("ImagenesJuego", "SpriteMoneda.png"),
        os.path.join("..", "proyecto", "ImagenesJuego", "SpriteMoneda.png"),
    ]
    ruta = next((r for r in posibles_rutas if os.path.exists(r)), None)
    if ruta:
        surf = pygame.image.load(ruta)
        if pygame.display.get_surface() is not None:
            surf = surf.convert_alpha()
        _CACHE_ICONO_MONEDA = pygame.transform.scale(surf, (tamano, tamano))
    else:
        _CACHE_ICONO_MONEDA = False
    return _CACHE_ICONO_MONEDA


def dibujar_hud(superficie, jugador, monedas_obtenidas, camara, fuente, fuente_titulos):
    panel_w = 210
    panel_h = 68
    pygame.draw.rect(superficie, (16, 20, 30), (16, 14, panel_w, panel_h), border_radius=8)
    pygame.draw.rect(superficie, (65, 85, 125), (16, 14, panel_w, panel_h), 2, border_radius=8)

    # Barra de Vida
    pygame.draw.rect(superficie, (40, 15, 20), (28, 25, 184, 15), border_radius=4)
    vida_px = int((max(0, jugador.vida) / jugador.vida_max) * 184)
    if vida_px > 0:
        pygame.draw.rect(superficie, COLOR_VIDA, (28, 25, vida_px, 15), border_radius=4)
    txt_hp = fuente.render(f"HP {jugador.vida}/{jugador.vida_max}", True, (255, 255, 255))
    superficie.blit(txt_hp, (34, 26))

    # Contador de dinero usando SpriteMoneda al lado del número de monedas
    icono = cargar_icono_moneda(22)
    if icono:
        superficie.blit(icono, (28, 48))
    else:
        pygame.draw.circle(superficie, COLOR_ORO, (39, 59), 9)

    txt_monedas = fuente_titulos.render(f"{monedas_obtenidas}", True, COLOR_ORO)
    superficie.blit(txt_monedas, (58, 50))

    # Mini‑mapa
    mapa_w = 170
    mapa_h = 55
    mapa_x = ANCHO_PANTALLA - mapa_w - 20
    mapa_y = 16
    pygame.draw.rect(superficie, (14, 16, 24), (mapa_x, mapa_y, mapa_w, mapa_h), border_radius=6)
    pygame.draw.rect(superficie, (60, 75, 110), (mapa_x, mapa_y, mapa_w, mapa_h), 2, border_radius=6)

    escala_mx = mapa_w / MUNDO_ANCHO
    escala_my = mapa_h / MUNDO_ALTO

    # Dibujar viewport de la cámara dentro del marco del minimapa con recorte (clipping)
    cam_vx = mapa_x + int(camara.x * escala_mx)
    cam_vy = mapa_y + int(camara.y * escala_my)
    cam_vw = int(ANCHO_PANTALLA * escala_mx)
    cam_vh = int(ALTO_PANTALLA * escala_my)

    rect_minimapa = pygame.Rect(mapa_x, mapa_y, mapa_w, mapa_h)
    rect_cam_mapa = pygame.Rect(cam_vx, cam_vy, cam_vw, cam_vh).clamp(rect_minimapa)
    pygame.draw.rect(superficie, (40, 55, 80), rect_cam_mapa)

    # Posición del jugador dentro del minimapa
    jugador_mx = max(mapa_x + 3, min(mapa_x + int(jugador.rect.centerx * escala_mx), mapa_x + mapa_w - 3))
    jugador_my = max(mapa_y + 3, min(mapa_y + int(jugador.rect.centery * escala_my), mapa_y + mapa_h - 3))
    pygame.draw.circle(superficie, (255, 70, 70), (jugador_mx, jugador_my), 3)

    # Fin de dibujar_hud

    panel_w = 210
    panel_h = 68
    pygame.draw.rect(superficie, (16, 20, 30), (16, 14, panel_w, panel_h), border_radius=8)
    pygame.draw.rect(superficie, (65, 85, 125), (16, 14, panel_w, panel_h), 2, border_radius=8)

    # Barra de Vida
    pygame.draw.rect(superficie, (40, 15, 20), (28, 25, 184, 15), border_radius=4)
    vida_px = int((max(0, jugador.vida) / jugador.vida_max) * 184)
    if vida_px > 0:
        pygame.draw.rect(superficie, COLOR_VIDA, (28, 25, vida_px, 15), border_radius=4)
    txt_hp = fuente.render(f"HP {jugador.vida}/{jugador.vida_max}", True, (255, 255, 255))
    superficie.blit(txt_hp, (34, 26))

    # Contador de dinero usando SpriteMoneda al lado del número de monedas
    icono = cargar_icono_moneda(22)
    if icono:
        superficie.blit(icono, (28, 48))
    else:
        pygame.draw.circle(superficie, COLOR_ORO, (39, 59), 9)

    txt_monedas = fuente_titulos.render(f"{monedas_obtenidas}", True, COLOR_ORO)
    superficie.blit(txt_monedas, (58, 50))

    # Mini-mapa
    mapa_w = 170
    mapa_h = 55
    mapa_x = ANCHO_PANTALLA - mapa_w - 20
    mapa_y = 16
    pygame.draw.rect(superficie, (14, 16, 24), (mapa_x, mapa_y, mapa_w, mapa_h), border_radius=6)
    pygame.draw.rect(superficie, (60, 75, 110), (mapa_x, mapa_y, mapa_w, mapa_h), 2, border_radius=6)

    escala_mx = mapa_w / MUNDO_ANCHO
    escala_my = mapa_h / MUNDO_ALTO

    # Dibujar viewport de la cámara dentro del marco del minimapa con recorte (clipping)
    cam_vx = mapa_x + int(camara.x * escala_mx)
    cam_vy = mapa_y + int(camara.y * escala_my)
    cam_vw = int(ANCHO_PANTALLA * escala_mx)
    cam_vh = int(ALTO_PANTALLA * escala_my)

    rect_minimapa = pygame.Rect(mapa_x, mapa_y, mapa_w, mapa_h)
    rect_cam_mapa = pygame.Rect(cam_vx, cam_vy, cam_vw, cam_vh).clamp(rect_minimapa)
    pygame.draw.rect(superficie, (40, 55, 80), rect_cam_mapa)

    # Posición del jugador dentro del minimapa
    jugador_mx = max(mapa_x + 3, min(mapa_x + int(jugador.rect.centerx * escala_mx), mapa_x + mapa_w - 3))
    jugador_my = max(mapa_y + 3, min(mapa_y + int(jugador.rect.centery * escala_my), mapa_y + mapa_h - 3))
    pygame.draw.circle(superficie, (255, 70, 70), (jugador_mx, jugador_my), 3)


def dibujar_game_over(superficie, fuente_grande, fuente_media, pos_mouse=None):
    """
    Renderiza la pantalla oscura de Game Over con opciones interactivas de reintento.
    Retorna el pygame.Rect del botón de reintentar para detección de clic.
    """
    # Capa de oscurecimiento translúcida con tinte rojizo gótico
    overlay = pygame.Surface((ANCHO_PANTALLA, ALTO_PANTALLA), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    overlay.fill((10, 4, 8, 205))
    superficie.blit(overlay, (0, 0))

    # Título principal de Game Over
    txt_titulo = fuente_grande.render("GAME OVER", True, (240, 50, 60))
    rect_titulo = txt_titulo.get_rect(center=(ANCHO_PANTALLA // 2, ALTO_PANTALLA // 2 - 80))
    # Sombra del texto
    txt_sombra = fuente_grande.render("GAME OVER", True, (0, 0, 0))
    superficie.blit(txt_sombra, (rect_titulo.x + 3, rect_titulo.y + 3))
    superficie.blit(txt_titulo, rect_titulo)

    # Subtítulo explicativo
    txt_sub = fuente_media.render("Has caído en las ruinas...", True, (200, 205, 220))
    rect_sub = txt_sub.get_rect(center=(ANCHO_PANTALLA // 2, ALTO_PANTALLA // 2 - 25))
    superficie.blit(txt_sub, rect_sub)

    # Botón [VOLVER A JUGAR]
    btn_w = 260
    btn_h = 52
    btn_rect = pygame.Rect((ANCHO_PANTALLA - btn_w) // 2, ALTO_PANTALLA // 2 + 30, btn_w, btn_h)

    # Resaltar si el cursor está encima
    hover = btn_rect.collidepoint(pos_mouse) if pos_mouse else False
    color_btn = (180, 45, 55) if hover else (70, 30, 40)
    color_borde = (255, 120, 130) if hover else (180, 70, 80)

    pygame.draw.rect(superficie, color_btn, btn_rect, border_radius=8)
    pygame.draw.rect(superficie, color_borde, btn_rect, 2, border_radius=8)

    txt_btn = fuente_media.render("Volver a Jugar [ENTER]", True, (255, 255, 255))
    rect_txt_btn = txt_btn.get_rect(center=btn_rect.center)
    superficie.blit(txt_btn, rect_txt_btn)

    return btn_rect


def dibujar_barra_jefe(superficie, jefe, fuente_titulos):
    """
    Dibuja una barra de salud cinematográfica para el Jefe en la parte inferior de la pantalla.
    """
    if not jefe or not jefe.activo or not jefe.vivo:
        return

    ancho_barra = 460
    alto_barra = 16
    bx = (ANCHO_PANTALLA - ancho_barra) // 2
    by = ALTO_PANTALLA - 45

    # Marco de fondo
    pygame.draw.rect(superficie, (15, 10, 18), (bx - 10, by - 26, ancho_barra + 20, alto_barra + 36), border_radius=6)
    pygame.draw.rect(superficie, (180, 50, 70), (bx - 10, by - 26, ancho_barra + 20, alto_barra + 36), 2, border_radius=6)

    # Nombre del Jefe
    txt_boss = fuente_titulos.render("GUARDIÁN DE LAS RUINAS", True, (255, 100, 110))
    rect_txt = txt_boss.get_rect(center=(ANCHO_PANTALLA // 2, by - 14))
    superficie.blit(txt_boss, rect_txt)

    # Fondo de la barra
    pygame.draw.rect(superficie, (45, 20, 28), (bx, by, ancho_barra, alto_barra), border_radius=3)

    # Relleno de vida del jefe
    factor_vida = max(0.0, jefe.vida / jefe.vida_max)
    ancho_actual = int(ancho_barra * factor_vida)
    if ancho_actual > 0:
        pygame.draw.rect(superficie, (220, 40, 55), (bx, by, ancho_actual, alto_barra), border_radius=3)
        # Brillo superior
        pygame.draw.line(superficie, (255, 140, 160), (bx, by + 1), (bx + ancho_actual, by + 1), 2)


def dibujar_menu_principal(superficie, fuente_titulo, fuente_botones, fuente_pequena, pos_mouse=None, tiempo=0.0):
    """
    Renderiza el Menú Principal gótico del juego con el título 'LORD OF THE VOID',
    fondo atmosférico y los botones interactivos: JUGAR, CONTROLES y SALIR.
    Retorna un diccionario con los rectángulos interactivos de cada botón.
    """
    # 1. Fondo oscuro con degradado atmosférico
    superficie.fill((10, 8, 16))

    # Luz mística circular central (aura del Vacío)
    centro_x = ANCHO_PANTALLA // 2
    centro_y = 140
    surf_aura = pygame.Surface((ANCHO_PANTALLA, ALTO_PANTALLA), pygame.SRCALPHA)
    for r in range(260, 20, -30):
        alfa_c = int(22 * (1.0 - (r / 260.0)) + 6 * math.sin(tiempo * 2.0))
        alfa_c = max(0, min(255, alfa_c))
        pygame.draw.circle(surf_aura, (60, 130, 210, alfa_c), (centro_x, centro_y), r)
    superficie.blit(surf_aura, (0, 0))

    # Motas de polvo místico flotante
    random.seed(42)
    for i in range(25):
        px = (random.randint(60, ANCHO_PANTALLA - 60) + int(math.sin(tiempo * 0.8 + i) * 15)) % ANCHO_PANTALLA
        py = (random.randint(40, ALTO_PANTALLA - 40) + int(math.cos(tiempo * 0.6 + i) * 10)) % ALTO_PANTALLA
        pygame.draw.circle(superficie, (110, 190, 255), (px, py), 2)
    random.seed()

    # 2. Título Principal: LORD OF THE VOID
    texto_titulo = "LORD OF THE VOID"
    # Sombra profunda
    sombra_t = fuente_titulo.render(texto_titulo, True, (0, 0, 0))
    rect_sombra = sombra_t.get_rect(center=(centro_x + 3, 123))
    superficie.blit(sombra_t, rect_sombra)

    # Brillo exterior
    brillo_t = fuente_titulo.render(texto_titulo, True, (40, 100, 170))
    superficie.blit(brillo_t, sombra_t.get_rect(center=(centro_x - 1, 119)))

    # Texto frontal
    txt_t = fuente_titulo.render(texto_titulo, True, (215, 235, 255))
    rect_t = txt_t.get_rect(center=(centro_x, 120))
    superficie.blit(txt_t, rect_t)

    # Subtítulo gótico decorativo
    txt_sub = fuente_pequena.render("~ Crónicas de la Oscuridad y la Espada ~", True, (130, 160, 205))
    rect_sub = txt_sub.get_rect(center=(centro_x, 165))
    superficie.blit(txt_sub, rect_sub)

    # Línea divisoria ornamental
    ancho_linea = 380
    pygame.draw.line(superficie, (60, 90, 140), (centro_x - ancho_linea // 2, 185), (centro_x + ancho_linea // 2, 185), 1)
    pygame.draw.circle(superficie, (120, 200, 255), (centro_x, 185), 3)

    # 3. Botones del Menú: JUGAR, CONTROLES, SALIR
    btn_w = 260
    btn_h = 46
    espaciado = 18
    y_inicio = 230

    botones_info = [
        ("jugar", "JUGAR", y_inicio),
        ("controles", "CONTROLES", y_inicio + btn_h + espaciado),
        ("salir", "SALIR", y_inicio + (btn_h + espaciado) * 2),
    ]

    rects = {}

    for clave, etiqueta, y_pos in botones_info:
        btn_rect = pygame.Rect(centro_x - btn_w // 2, y_pos, btn_w, btn_h)
        hover = btn_rect.collidepoint(pos_mouse) if pos_mouse else False

        if hover:
            color_fondo = (32, 45, 72)
            color_borde = (110, 215, 255)
            color_texto = (255, 255, 255)
            texto_render = f"> {etiqueta} <"
        else:
            color_fondo = (18, 22, 34)
            color_borde = (50, 70, 105)
            color_texto = (185, 205, 230)
            texto_render = etiqueta

        pygame.draw.rect(superficie, color_fondo, btn_rect, border_radius=8)
        pygame.draw.rect(superficie, color_borde, btn_rect, 2 if hover else 1, border_radius=8)

        if hover:
            pygame.draw.line(superficie, (180, 240, 255), (btn_rect.left + 8, btn_rect.top + 2), (btn_rect.left + 45, btn_rect.top + 2), 2)

        txt_btn = fuente_botones.render(texto_render, True, color_texto)
        rect_txt = txt_btn.get_rect(center=btn_rect.center)
        superficie.blit(txt_btn, rect_txt)

        rects[clave] = btn_rect

    txt_pie = fuente_pequena.render("Usa el Ratón para seleccionar opciones", True, (80, 95, 125))
    superficie.blit(txt_pie, txt_pie.get_rect(center=(centro_x, ALTO_PANTALLA - 25)))

    return rects


def dibujar_pantalla_controles(superficie, fuente_titulos, fuente_texto, fuente_botones, pos_mouse=None):
    """
    Renderiza la ventana con la guía completa de controles y mapeo de teclas del juego.
    Retorna el pygame.Rect del botón VOLVER.
    """
    overlay = pygame.Surface((ANCHO_PANTALLA, ALTO_PANTALLA), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    overlay.fill((8, 6, 14, 235))
    superficie.blit(overlay, (0, 0))

    panel_w = 680
    panel_h = 440
    panel_x = (ANCHO_PANTALLA - panel_w) // 2
    panel_y = (ALTO_PANTALLA - panel_h) // 2

    # Marco gótico
    pygame.draw.rect(superficie, (18, 20, 32), (panel_x, panel_y, panel_w, panel_h), border_radius=12)
    pygame.draw.rect(superficie, (70, 110, 175), (panel_x, panel_y, panel_w, panel_h), 2, border_radius=12)
    pygame.draw.rect(superficie, (30, 42, 65), (panel_x + 6, panel_y + 6, panel_w - 12, panel_h - 12), 1, border_radius=8)

    # Título de Controles
    txt_titulo = fuente_titulos.render("GUÍA DE CONTROLES", True, (215, 240, 255))
    superficie.blit(txt_titulo, txt_titulo.get_rect(center=(ANCHO_PANTALLA // 2, panel_y + 35)))

    pygame.draw.line(superficie, (65, 95, 150), (panel_x + 50, panel_y + 58), (panel_x + panel_w - 50, panel_y + 58), 1)

    controles = [
        ("A / D   o   [←] / [→]", "Moverse a la izquierda y derecha con agilidad"),
        ("W   o   [↑]   o   [ESPACIO]", "Saltar (presiona en el aire para Doble Salto)"),
        ("Q", "Dash / Esquiva veloz con invulnerabilidad"),
        ("E", "Ataque con Espada (mantén W / [↑] para corte superior)"),
        ("W   o   [↑]  (en el banco)", "Sentarse en el banco: cura 100% vida y guarda partida"),
        ("Cualquier tecla de movimiento", "Levantarse del Banco de descanso"),
    ]

    fila_y = panel_y + 78
    for tecla, accion in controles:
        badge_rect = pygame.Rect(panel_x + 36, fila_y, 224, 32)
        pygame.draw.rect(superficie, (26, 32, 50), badge_rect, border_radius=6)
        pygame.draw.rect(superficie, (75, 115, 170), badge_rect, 1, border_radius=6)

        txt_tecla = fuente_texto.render(tecla, True, (130, 215, 255))
        superficie.blit(txt_tecla, txt_tecla.get_rect(center=badge_rect.center))

        txt_accion = fuente_texto.render(accion, True, (220, 225, 235))
        rect_accion = txt_accion.get_rect(midleft=(panel_x + 275, fila_y + 16))
        superficie.blit(txt_accion, rect_accion)

        fila_y += 44

    # Botón VOLVER
    btn_w = 200
    btn_h = 42
    btn_rect = pygame.Rect((ANCHO_PANTALLA - btn_w) // 2, panel_y + panel_h - 58, btn_w, btn_h)
    hover = btn_rect.collidepoint(pos_mouse) if pos_mouse else False

    color_btn = (35, 55, 90) if hover else (22, 28, 44)
    color_borde = (120, 220, 255) if hover else (60, 85, 130)
    pygame.draw.rect(superficie, color_btn, btn_rect, border_radius=8)
    pygame.draw.rect(superficie, color_borde, btn_rect, 2 if hover else 1, border_radius=8)

    txt_volver = fuente_botones.render("VOLVER [ESC]", True, (255, 255, 255) if hover else (190, 210, 235))
    superficie.blit(txt_volver, txt_volver.get_rect(center=btn_rect.center))

    return btn_rect




def dibujar_mapa_completo(superficie, jugador, camara, salas_visitadas):
    """Dibuja un mapa estilizado tipo Metroidvania.
    Muestra todas las salas que el jugador ha recorrido (salas_visitadas) en un
    área reducida de la pantalla.
    """
    # Tamaño del mapa (25 % del ancho y alto de la pantalla)
    mapa_w = int(ANCHO_PANTALLA * 0.25)
    mapa_h = int(ALTO_PANTALLA * 0.25)
    mapa_x = (ANCHO_PANTALLA - mapa_w) // 2
    mapa_y = (ALTO_PANTALLA - mapa_h) // 2

    # Fondo semi‑transparente
    overlay = pygame.Surface((mapa_w, mapa_h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    superficie.blit(overlay, (mapa_x, mapa_y))

    # Escala del mundo al tamaño del mapa
    escala_mx = mapa_w / MUNDO_ANCHO
    escala_my = mapa_h / MUNDO_ALTO

    # Dibujar cada sala visitada como un pequeño rectángulo
    if salas_visitadas:
        # Ordenar para reproducir el recorrido (simplemente por número de sala)
        salas_orden = sorted(salas_visitadas)
        for sala in salas_orden:
            ancho_s, alto_s = obtener_dimensiones_sala(sala)
            # Posición aproximada de la sala en el mundo (usamos su número como coordenada X)
            # Esto es una simplificación; si el juego tiene una disposición real, se debería usar esa.
            sala_x = (sala * 10) % MUNDO_ANCHO   # factor arbitrario para dispersar
            sala_y = (sala * 10) // MUNDO_ANCHO * 10
            rect = pygame.Rect(
                mapa_x + int(sala_x * escala_mx),
                mapa_y + int(sala_y * escala_my),
                max(2, int(ancho_s * escala_mx)),
                max(2, int(alto_s * escala_my))
            )
            pygame.draw.rect(superficie, (80, 120, 200), rect)

    # Dibujar viewport de la cámara
    cam_vx = mapa_x + int(camara.x * escala_mx)
    cam_vy = mapa_y + int(camara.y * escala_my)
    cam_vw = int(ANCHO_PANTALLA * escala_mx)
    cam_vh = int(ALTO_PANTALLA * escala_my)
    pygame.draw.rect(superficie, (255, 255, 0), (cam_vx, cam_vy, cam_vw, cam_vh), 2)

    # Posición del jugador
    jugador_mx = mapa_x + int(jugador.rect.centerx * escala_mx)
    jugador_my = mapa_y + int(jugador.rect.centery * escala_my)
    pygame.draw.circle(superficie, (255, 70, 70), (jugador_mx, jugador_my), 4)

    """Dibuja un mapa a pantalla completa mientras se mantiene pulsada la tecla M.
    Reutiliza la escala del mundo pero cubre toda la ventana.
    """
    # Fondo semi‑transparente para distinguir el overlay
    overlay = pygame.Surface((ANCHO_PANTALLA, ALTO_PANTALLA), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    overlay.fill((0, 0, 0, 180))
    superficie.blit(overlay, (0, 0))

    # Escala del mundo al tamaño de pantalla completa
    escala_mx = ANCHO_PANTALLA / MUNDO_ANCHO
    escala_my = ALTO_PANTALLA / MUNDO_ALTO

    # Dibujar borde del mundo
    pygame.draw.rect(superficie, (30, 30, 50), (0, 0, ANCHO_PANTALLA, ALTO_PANTALLA), 2)

    # Dibujar viewport de la cámara
    cam_vx = int(camara.x * escala_mx)
    cam_vy = int(camara.y * escala_my)
    cam_vw = int(ANCHO_PANTALLA * escala_mx)
    cam_vh = int(ALTO_PANTALLA * escala_my)
    pygame.draw.rect(superficie, (70, 70, 100), (cam_vx, cam_vy, cam_vw, cam_vh), 2)

    # Posición del jugador en el mapa completo
    jugador_mx = int(jugador.rect.centerx * escala_mx)
    jugador_my = int(jugador.rect.centery * escala_my)
    pygame.draw.circle(superficie, (255, 70, 70), (jugador_mx, jugador_my), 6)
