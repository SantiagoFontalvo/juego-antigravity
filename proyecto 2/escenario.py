"""
Módulo del Escenario, Niveles y Transiciones de Salas / Mapas (Estilo Metroidvania).
Soporta:
- Múltiples mapas / salas interconectadas (Sala 1: Cavernas Profundas, Sala 2: Santuario Elevado).
- Plataformas accesibles con escalonamiento óptimo de salto.
- Portales / Umbrales de transición en paredes y puertas clásicas de Metroidvania.
- Dibujado de entornos con fondos parallax específicos por zona.
"""

import io
import math
import os
import random
import pygame
from config import (
    ANCHO_PANTALLA, ALTO_PANTALLA, MUNDO_ANCHO, MUNDO_ALTO,
    COLOR_FONDO_LEJANO, COLOR_FONDO_MEDIO,
    COLOR_SOLIDO, COLOR_SOLIDO_BORDE, COLOR_SOLIDO_SOMBRA,
    COLOR_FLOTANTE, COLOR_FLOTANTE_BORDE, COLOR_FLOTANTE_BRILLO,
    COLOR_PINCHOS, COLOR_ORO
)
from enemigos import EnemigoPatrulla, _extraer_frames_gif

# ==============================================================================
# GESTOR DE SPRITES DE SUELO, TECHOS Y PAREDES (SpriteSuelo1.gif)
# ==============================================================================
_CACHE_SPRITES_SUELO = None


def cargar_sprites_suelo():
    """
    Carga y cachea los 4 fotogramas direccionales de SpriteSuelo1.gif:
    - Frame 0: Suelo (superficie superior con borde oscuro y realce índigo)
    - Frame 1: Pared Izquierda (borde lateral izquierdo orientado a la derecha)
    - Frame 2: Techo (superficie inferior con realce y borde)
    - Frame 3: Pared Derecha (borde lateral derecho orientado a la izquierda)
    """
    global _CACHE_SPRITES_SUELO
    if _CACHE_SPRITES_SUELO is not None:
        return _CACHE_SPRITES_SUELO

    posibles_rutas = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ImagenesJuego", "SpriteSuelo1.gif"),
        os.path.join("ImagenesJuego", "SpriteSuelo1.gif"),
        os.path.join("..", "proyecto", "ImagenesJuego", "SpriteSuelo1.gif"),
    ]
    ruta_encontrada = next((r for r in posibles_rutas if os.path.exists(r)), None)
    frames = []

    if ruta_encontrada:
        frames = _extraer_frames_gif(ruta_encontrada)
        if not frames:
            surf = pygame.image.load(ruta_encontrada)
            if pygame.display.get_surface() is not None:
                surf = surf.convert_alpha()
            frames = [surf]

    if len(frames) >= 4:
        _CACHE_SPRITES_SUELO = {
            "suelo": frames[0],
            "pared_izq": frames[1],
            "techo": frames[2],
            "pared_der": frames[3],
        }
    elif len(frames) >= 1:
        s0 = frames[0]
        _CACHE_SPRITES_SUELO = {
            "suelo": s0,
            "pared_izq": pygame.transform.rotate(s0, 90),
            "techo": pygame.transform.rotate(s0, 180),
            "pared_der": pygame.transform.rotate(s0, -90),
        }
    else:
        _CACHE_SPRITES_SUELO = None

    return _CACHE_SPRITES_SUELO


def generar_superficie_plataforma(plat, sprites_suelo):
    """
    Genera y hornea la textura completa de una plataforma o pared usando SpriteSuelo1:
    - Plataformas sólidas: suelo superior, techo inferior, paredes laterales y cuerpo de piedra.
    - Plataformas flotantes: suelo superior con borde estilizado y realce luminoso de paso.
    """
    w, h = plat.rect.width, plat.rect.height
    if w <= 0 or h <= 0:
        return None

    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    color_base = (68, 65, 86)  # Tono base de piedra de SpriteSuelo1

    if not sprites_suelo:
        if plat.es_flotante:
            pygame.draw.rect(surf, COLOR_FLOTANTE, (0, 0, w, h), border_radius=4)
            pygame.draw.rect(surf, COLOR_FLOTANTE_BORDE, (0, 0, w, h), 2, border_radius=4)
        else:
            pygame.draw.rect(surf, COLOR_SOLIDO, (0, 0, w, h))
            pygame.draw.rect(surf, COLOR_SOLIDO_BORDE, (0, 0, w, 4))
            pygame.draw.rect(surf, COLOR_SOLIDO_SOMBRA, (0, h - 4, w, 4))
        return surf

    tile_suelo = sprites_suelo["suelo"]
    tile_pared_izq = sprites_suelo["pared_izq"]
    tile_techo = sprites_suelo["techo"]
    tile_pared_der = sprites_suelo["pared_der"]

    surf.fill(color_base)

    if plat.es_flotante:
        # Plataforma flotante (One-way)
        for x in range(0, w, 32):
            surf.blit(tile_suelo, (x, -7))
        pygame.draw.rect(surf, (0, 0, 0), (0, 0, w, h), 1)
        pygame.draw.line(surf, (110, 190, 255), (2, h - 2), (w - 3, h - 2), 1)
    else:
        # Estructura sólida (paredes, techos, suelos y pilares)
        # 1. Borde superior (Suelo)
        for x in range(0, w, 32):
            surf.blit(tile_suelo, (x, -7))

        # 2. Borde inferior (Techo) si la altura lo permite
        if h >= 35:
            for x in range(0, w, 32):
                surf.blit(tile_techo, (x, h - 25))

        # 3. Borde izquierdo (Pared Izquierda)
        for y in range(0, h, 32):
            surf.blit(tile_pared_izq, (-7, y))

        # 4. Borde derecho (Pared Derecha)
        for y in range(0, h, 32):
            surf.blit(tile_pared_der, (w - 25, y))

        # 5. Sellado perimetral estricto
        pygame.draw.rect(surf, (0, 0, 0), (0, 0, w, h), 1)

    return surf


# ==============================================================================
# GESTOR DE SPRITES DE BANCO DE DESCANSO (SpritesBanco.gif)
# ==============================================================================




_CACHE_SPRITES_BANCO = None

def cargar_sprites_banco(escala=2):
    """Carga y cachea los fotogramas de SpritesBanco.gif:
    - Frame 0: Banco vacío
    - Frame 1: Personaje sentado pacíficamente en el banco
    """
    global _CACHE_SPRITES_BANCO
    if _CACHE_SPRITES_BANCO is not None:
        return _CACHE_SPRITES_BANCO

    posibles_rutas = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ImagenesJuego", "SpritesBanco.gif"),
        os.path.join("ImagenesJuego", "SpritesBanco.gif"),
        os.path.join("..", "proyecto", "ImagenesJuego", "SpritesBanco.gif"),
    ]
    ruta_encontrada = next((r for r in posibles_rutas if os.path.exists(r)), None)
    frames_escalados = []
    if ruta_encontrada:
        frames = _extraer_frames_gif(ruta_encontrada)
        if not frames:
            surf = pygame.image.load(ruta_encontrada)
            if pygame.display.get_surface() is not None:
                surf = surf.convert_alpha()
            frames = [surf]
        for surf in frames:
            w, h = surf.get_size()
            frames_escalados.append(pygame.transform.scale(surf, (w * escala, h * escala)))
    if len(frames_escalados) >= 2:
        _CACHE_SPRITES_BANCO = {"vacio": frames_escalados[0], "ocupado": frames_escalados[1]}
    elif len(frames_escalados) == 1:
        _CACHE_SPRITES_BANCO = {"vacio": frames_escalados[0], "ocupado": frames_escalados[0]}
    else:
        _CACHE_SPRITES_BANCO = None
    return _CACHE_SPRITES_BANCO

class Banco:
    """Banco de descanso y punto de control / guardado estilo Metroidvania."""
    def __init__(self, x, y):
        self.ancho = 80
        self.alto = 62
        self.rect = pygame.Rect(x - self.ancho // 2, y - self.alto, self.ancho, self.alto)
        self.suelo_y = y
        self.ocupado = False
        self.tiempo_brillo = 0.0
        self.frames = cargar_sprites_banco(escala=2)

    def actualizar(self, dt, jugador):
        self.tiempo_brillo += dt * 3.0
        jugador_cerca = self.rect.inflate(50, 20).colliderect(jugador.rect)

        if not jugador.sentado:
            self.ocupado = False

        return jugador_cerca

    def interactuar(self, jugador, sistema_particulas=None, audio=None):
        """El jugador se sienta en el banco, cura toda su vida y establece punto de control."""
        jugador.sentado = True
        self.ocupado = True
        jugador.vida = jugador.vida_max
        jugador.vx = 0.0
        jugador.vy = 0.0
        jugador.rect.centerx = self.rect.centerx
        jugador.rect.bottom = self.suelo_y

        if sistema_particulas:
            sistema_particulas.emitir_chispas_golpe(
                self.rect.centerx, self.rect.bottom - 25, cantidad=22, color=(100, 240, 255)
            )
            sistema_particulas.emitir_polvo(
                self.rect.centerx, self.rect.bottom, cantidad=10, color=(180, 220, 255)
            )

        if audio:
            audio.reproducir("dash")

        return True

    def dibujar(self, superficie, camara, fuente=None, jugador_cerca=False):
        rect_cam = camara.aplicar_rect(self.rect)

        # Sombra del banco en el suelo
        sombra_x, sombra_y = camara.aplicar_pos(self.rect.centerx, self.suelo_y)
        pygame.draw.ellipse(superficie, (10, 12, 20), (sombra_x - 44, sombra_y - 6, 88, 12))

        # Dibujar sprite del banco (vacío o con el personaje sentado)
        if self.frames:
            sprite = self.frames["ocupado"] if self.ocupado else self.frames["vacio"]
            dib_x = sombra_x - (sprite.get_width() // 2)
            dib_y = self.suelo_y - 112 - int(camara.y)
            superficie.blit(sprite, (dib_x, dib_y))
        else:
            color = (40, 60, 110) if self.ocupado else (25, 35, 60)
            pygame.draw.rect(superficie, color, rect_cam, border_radius=6)

        # Mensaje contextual para sentarse en el banco si el jugador está cerca
        if fuente and jugador_cerca and not self.ocupado:
            alfa_prompt = int(190 + 60 * math.sin(self.tiempo_brillo * 1.5))
            txt = fuente.render("[W] Sentarse en el Banco", True, (210, 245, 255))
            rect_txt = txt.get_rect(center=(rect_cam.centerx, rect_cam.top - 20))
            fondo_txt = rect_txt.inflate(16, 8)
            surf_fondo = pygame.Surface((fondo_txt.width, fondo_txt.height), pygame.SRCALPHA)
            surf_fondo.fill((16, 20, 32, alfa_prompt))
            pygame.draw.rect(surf_fondo, (100, 200, 255, alfa_prompt), (0, 0, fondo_txt.width, fondo_txt.height), 1, border_radius=4)
            superficie.blit(surf_fondo, fondo_txt.topleft)
            superficie.blit(txt, rect_txt)


# ==============================================================================
# CLASES DE ESCENARIO
# ==============================================================================
class Plataforma:
    def __init__(self, rect, es_flotante=False):
        self.rect = rect
        self.es_flotante = es_flotante  # True = atravesable desde abajo (One-way)
        self.superficie = None


class PortalTransicion:
    """Umbral en la pared/puerta que transporta al jugador a otra sala de estilo Metroidvania."""
    def __init__(self, rect, destino_mapa, spawn_x, spawn_y, nombre=""):
        self.rect = rect
        self.destino_mapa = destino_mapa
        self.spawn_x = spawn_x
        self.spawn_y = spawn_y
        self.nombre = nombre
        self.tiempo_brillo = 0.0

    def actualizar(self, dt):
        self.tiempo_brillo += dt * 4.0

    def dibujar(self, superficie, camara):
        rect_cam = camara.aplicar_rect(self.rect)
        # Brillo místico que palpita en el portal / umbral
        alfa_brillo = int(140 + 70 * math.sin(self.tiempo_brillo))
        surf_portal = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)
        pygame.draw.rect(surf_portal, (100, 220, 255, alfa_brillo), (0, 0, self.rect.width, self.rect.height), border_radius=4)
        pygame.draw.rect(surf_portal, (255, 255, 255, 220), (0, 0, self.rect.width, self.rect.height), 2, border_radius=4)
        superficie.blit(surf_portal, rect_cam.topleft)


class Orbe:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.flotacion_y = float(y)
        self.rect = pygame.Rect(x - 14, y - 14, 28, 28)
        self.recolectado = False
        self.tiempo = random.uniform(0, 10)

    def actualizar(self, dt, jugador, sistema_particulas):
        if self.recolectado:
            return False
        self.tiempo += dt * 4.0
        self.flotacion_y = self.y + math.sin(self.tiempo) * 6
        self.rect.y = int(self.flotacion_y - 14)

        if self.rect.colliderect(jugador.rect):
            self.recolectado = True
            jugador.vida = min(jugador.vida_max, jugador.vida + 15)
            sistema_particulas.emitir_chispas_golpe(self.rect.centerx, self.rect.centery, cantidad=20, color=COLOR_ORO)
            return True
        return False

    def dibujar(self, superficie, camara):
        if self.recolectado:
            return
        cx, cy = camara.aplicar_pos(self.rect.centerx, int(self.flotacion_y))
        pygame.draw.circle(superficie, (40, 120, 200), (cx, cy), 16)
        pygame.draw.circle(superficie, (100, 220, 255), (cx, cy), 10)
        pygame.draw.circle(superficie, (255, 255, 255), (cx, cy), 5)


_CACHE_SPRITE_MONEDA = None


def _cargar_sprite_moneda(tamano=22):
    global _CACHE_SPRITE_MONEDA
    if _CACHE_SPRITE_MONEDA is not None:
        return _CACHE_SPRITE_MONEDA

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
        _CACHE_SPRITE_MONEDA = pygame.transform.scale(surf, (tamano, tamano))
    else:
        _CACHE_SPRITE_MONEDA = False
    return _CACHE_SPRITE_MONEDA


class Moneda:
    """Moneda soltada al derrotar enemigos que usa SpriteMoneda.png y es atraída al jugador."""
    def __init__(self, x, y, soltada=False):
        self.x = float(x)
        self.y = float(y)
        self.flotacion_y = float(y)
        self.rect = pygame.Rect(int(x) - 11, int(y) - 11, 22, 22)
        self.recolectada = False
        self.tiempo = random.uniform(0, 10)
        self.soltada = soltada
        self.vx = random.uniform(-110.0, 110.0) if soltada else 0.0
        self.vy = random.uniform(-240.0, -140.0) if soltada else 0.0
        self.tiempo_atraccion = 0.28 if soltada else 0.0
        self.sprite = _cargar_sprite_moneda(22)

    def actualizar(self, dt, jugador, sistema_particulas):
        if self.recolectada:
            return False

        if self.soltada:
            if self.tiempo_atraccion > 0:
                self.tiempo_atraccion -= dt
                self.vy += 650.0 * dt
                self.x += self.vx * dt
                self.y += self.vy * dt
            else:
                dx = jugador.rect.centerx - self.x
                dy = jugador.rect.centery - self.y
                dist = math.hypot(dx, dy)
                if dist > 1:
                    vel = 620.0
                    self.x += (dx / dist) * vel * dt
                    self.y += (dy / dist) * vel * dt
            self.flotacion_y = self.y
            self.rect.center = (int(self.x), int(self.y))
        else:
            self.tiempo += dt * 3.5
            self.flotacion_y = self.y + math.sin(self.tiempo) * 4
            self.rect.y = int(self.flotacion_y - 11)

        if self.rect.colliderect(jugador.rect):
            self.recolectada = True
            sistema_particulas.emitir_chispas_golpe(
                self.rect.centerx, self.rect.centery, cantidad=10, color=(255, 215, 50)
            )
            return True
        return False

    def dibujar(self, superficie, camara):
        if self.recolectada:
            return
        cx, cy = camara.aplicar_pos(self.rect.centerx, int(self.flotacion_y))
        if self.sprite:
            superficie.blit(self.sprite, (cx - self.sprite.get_width() // 2, cy - self.sprite.get_height() // 2))
        else:
            pygame.draw.circle(superficie, (255, 215, 50), (cx, cy), 8)


# ==============================================================================
# CONSTRUCTOR DE MAPAS Y SALAS METROIDVANIA
# ==============================================================================
def construir_sala_1():
    """
    SALA 1: Cavernas Subterráneas Estructuradas (Arquitectura Metroidvania).
    Dividida en 5 cámaras interconectadas por muros sólidos con puertas/arcos:
    - Cámara 1 (x: 0–700): Vestíbulo Inicial con techo y pasajes inferior y superior.
    - Cámara 2 (x: 760–1360): Gran Torre Vertical de ascenso y relicario en la cima.
    - Cámara 3 (x: 1420–2180): Gran Templo Central con terraza de combate y sótano.
    - Cámara 4 (x: 2240–2860): El Foso del Abismo con puentes flotantes y pinchos.
    - Cámara 5 (x: 2920–3400): Santuario del Portal hacia la Sala 2.
    """
    plataformas = []
    pinchos = []
    portales = []

    # ── PERÍMETRO EXTERIOR GENERAL (Bordes protegidos) ──────────────────────
    # Techo general superior
    plataformas.append(Plataforma(pygame.Rect(0, 0, MUNDO_ANCHO, 60), es_flotante=False))
    # Pared exterior izquierda
    plataformas.append(Plataforma(pygame.Rect(0, 0, 50, MUNDO_ALTO), es_flotante=False))
    # Suelo rocoso base (bajo fosos)
    plataformas.append(Plataforma(pygame.Rect(0, MUNDO_ALTO - 60, MUNDO_ANCHO, 60), es_flotante=False))

    # ── CÁMARA 1: VESTÍBULO INICIAL (x: 50 a 700) ───────────────────────────
    # Suelo principal donde aparece el jugador (y=700, spawn en 120, 600)
    plataformas.append(Plataforma(pygame.Rect(50, 700, 650, 50), es_flotante=False))
    # Techo de la antecámara
    plataformas.append(Plataforma(pygame.Rect(50, 280, 450, 40), es_flotante=False))

    # Repisas para acceder al pasaje superior hacia la torre
    plataformas.append(Plataforma(pygame.Rect(220, 590, 160, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(430, 480, 160, 22), es_flotante=True))

    # ── MURO DIVISORIO 1 (x: 700 a 760) (Cámara 1 <-> Cámara 2) ─────────────
    # Muro superior (y: 60 a 420)
    plataformas.append(Plataforma(pygame.Rect(700, 60, 60, 360), es_flotante=False))
    # Puerta alta de paso: y=420 a 530
    # Muro medio (y: 530 a 630)
    plataformas.append(Plataforma(pygame.Rect(700, 530, 60, 100), es_flotante=False))
    # Puerta baja de paso: y=630 a 700
    # Muro base inferior (y: 750 a 890)
    plataformas.append(Plataforma(pygame.Rect(700, 750, 60, 140), es_flotante=False))

    # ── CÁMARA 2: GRAN TORRE VERTICAL (x: 760 a 1360) ───────────────────────
    # Suelo de la base de la torre
    plataformas.append(Plataforma(pygame.Rect(760, 760, 600, 40), es_flotante=False))

    # Salientes sólidos en las paredes laterales de la torre
    plataformas.append(Plataforma(pygame.Rect(760, 640, 140, 28), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(1220, 560, 140, 28), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(760, 430, 140, 28), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(1220, 340, 140, 28), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(760, 230, 140, 28), es_flotante=False))

    # Plataformas flotantes centrales para ascenso en zigzag
    plataformas.append(Plataforma(pygame.Rect(980, 600, 150, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1020, 490, 150, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(970, 380, 150, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1020, 280, 150, 22), es_flotante=True))

    # Altar secreto en la cima de la torre
    plataformas.append(Plataforma(pygame.Rect(910, 130, 320, 32), es_flotante=False))

    # ── MURO DIVISORIO 2 (x: 1360 a 1420) (Cámara 2 <-> Cámara 3) ───────────
    # Muro superior (y: 60 a 330)
    plataformas.append(Plataforma(pygame.Rect(1360, 60, 60, 270), es_flotante=False))
    # Puerta alta de paso: y=330 a 470 (conecta con la terraza del templo)
    # Muro medio (y: 470 a 640)
    plataformas.append(Plataforma(pygame.Rect(1360, 470, 60, 170), es_flotante=False))
    # Puerta baja de paso: y=640 a 720 (conecta con las catacumbas)
    # Muro base inferior (y: 720 a 890)
    plataformas.append(Plataforma(pygame.Rect(1360, 720, 60, 170), es_flotante=False))

    # ── CÁMARA 3: GRAN TEMPLO CENTRAL (x: 1420 a 2180) ──────────────────────
    # Terraza principal de combate donde patrulla el enemigo
    plataformas.append(Plataforma(pygame.Rect(1420, 470, 480, 40), es_flotante=False))

    # Galería subterránea / catacumbas secretas
    plataformas.append(Plataforma(pygame.Rect(1420, 720, 520, 40), es_flotante=False))

    # Repisas y vigas flotantes del templo
    plataformas.append(Plataforma(pygame.Rect(1560, 370, 170, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1780, 270, 180, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1520, 180, 240, 28), es_flotante=False))  # Relicario elevado

    # ── MURO DIVISORIO 3 (x: 2180 a 2240) (Cámara 3 <-> Cámara 4) ───────────
    # Muro superior (y: 60 a 420)
    plataformas.append(Plataforma(pygame.Rect(2180, 60, 60, 360), es_flotante=False))
    # Puerta de paso hacia el abismo: y=420 a 540
    # Muro base inferior (y: 540 a 890)
    plataformas.append(Plataforma(pygame.Rect(2180, 540, 60, 350), es_flotante=False))

    # ── CÁMARA 4: EL FOSO DEL GRAN ABISMO (x: 2240 a 2860) ──────────────────
    # Foso mortal con pinchos
    pinchos.append(pygame.Rect(2240, MUNDO_ALTO - 75, 620, 20))

    # Plataformas flotantes escalonadas de cruce sobre el vacío
    plataformas.append(Plataforma(pygame.Rect(2280, 620, 150, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(2470, 530, 150, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(2660, 440, 150, 22), es_flotante=True))

    # Repisa de descanso superior oculta
    plataformas.append(Plataforma(pygame.Rect(2380, 260, 180, 22), es_flotante=True))

    # ── MURO DIVISORIO 4 (x: 2860 a 2920) (Cámara 4 <-> Cámara 5) ───────────
    # Muro superior (y: 60 a 320)
    plataformas.append(Plataforma(pygame.Rect(2860, 60, 60, 260), es_flotante=False))
    # Puerta de entrada al santuario: y=320 a 480
    # Muro base inferior (y: 480 a 890)
    plataformas.append(Plataforma(pygame.Rect(2860, 480, 60, 410), es_flotante=False))

    # ── CÁMARA 5: SANTUARIO DEL PORTAL (x: 2920 a 3400) ─────────────────────
    # Suelo ceremonial sólido del santuario hasta el fondo
    plataformas.append(Plataforma(pygame.Rect(2920, 480, 430, MUNDO_ALTO - 480), es_flotante=False))

    # Pared exterior derecha con umbral / puerta de cambio de mapa al nivel del suelo
    plataformas.append(Plataforma(pygame.Rect(MUNDO_ANCHO - 50, 0, 50, 300), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(MUNDO_ANCHO - 50, 480, 50, MUNDO_ALTO - 480), es_flotante=False))

    # Portal en la pared derecha (cambia a la Sala 2)
    portales.append(PortalTransicion(
        pygame.Rect(MUNDO_ANCHO - 56, 300, 36, 180),
        destino_mapa=2,
        spawn_x=110,
        spawn_y=385,
        nombre="Hacia el Santuario Sagrado ->"
    ))

    # ── ENEMIGOS BIEN UBICADOS EN SUS CÁMARAS ───────────────────────────────
    enemigos = [
        EnemigoPatrulla(930, 88, 910, 1220),         # Cámara 2: guardián de la torre alta
        EnemigoPatrulla(1520, 428, 1430, 1890),      # Cámara 3: guardián de la gran terraza
        EnemigoPatrulla(2980, 438, 2930, 3320),      # Cámara 5: guardián del altar del portal
    ]

    # ── RELIQUIAS / ORBES (10 distribuidos por toda la sala) ─────────────────
    orbes = [
        Orbe(330, 550),      # Cámara 1: repisa media
        Orbe(510, 440),      # Cámara 1: antes del paso alto
        Orbe(1070, 90),      # Cámara 2: cima de la gran torre
        Orbe(810, 380),      # Cámara 2: saliente lateral izquierdo
        Orbe(1280, 300),     # Cámara 2: saliente lateral derecho
        Orbe(1640, 140),     # Cámara 3: relicario alto del templo
        Orbe(1870, 230),     # Cámara 3: viga del santuario
        Orbe(2470, 220),     # Cámara 4: repisa secreta sobre el abismo
        Orbe(2730, 400),     # Cámara 4: último cruce antes del santuario
        Orbe(3180, 350),     # Cámara 5: sobre el altar del portal
    ]

    # Las monedas se obtienen únicamente al derrotar enemigos
    monedas = []

    banco = None
    return plataformas, pinchos, enemigos, orbes, portales, monedas, banco


def construir_sala_2():
    """
    SALA 2: El Refugio del Banco (Cámara de Descanso y Punto de Control).
    Una habitación pequeña, acogedora y pacífica con un banco en el medio para descansar,
    restaurar la vida por completo y fijar el punto de reaparición al morir.
    """
    ancho_sala = 960
    alto_sala = 540
    plataformas = []
    pinchos = []
    portales = []
    enemigos = []

    # Techo sólido de piedra con SpriteSuelo1
    plataformas.append(Plataforma(pygame.Rect(0, 0, ancho_sala, 60), es_flotante=False))
    # Suelo ceremonial sólido donde descansa el banco (y=460)
    plataformas.append(Plataforma(pygame.Rect(0, 460, ancho_sala, 80), es_flotante=False))

    # Pared izquierda con portal de regreso a las Cavernas (Sala 1)
    plataformas.append(Plataforma(pygame.Rect(0, 0, 50, 300), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(0, 460, 50, 80), es_flotante=False))

    portales.append(PortalTransicion(
        pygame.Rect(0, 300, 36, 160),
        destino_mapa=1,
        spawn_x=MUNDO_ANCHO - 140,
        spawn_y=400,
        nombre="<- Regreso a las Cavernas"
    ))

    # Pared derecha con portal de salida hacia la Sala 3 (Catacumbas del Vacío)
    plataformas.append(Plataforma(pygame.Rect(ancho_sala - 50, 0, 50, 300), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(ancho_sala - 50, 460, 50, 80), es_flotante=False))

    portales.append(PortalTransicion(
        pygame.Rect(ancho_sala - 36, 300, 36, 160),
        destino_mapa=3,
        spawn_x=100,
        spawn_y=385,
        nombre="Hacia las Catacumbas del Vacío ->"
    ))

    # Pedestal flotante decorativo con una reliquia sagrada
    plataformas.append(Plataforma(pygame.Rect(740, 340, 130, 22), es_flotante=True))
    orbes = [
        Orbe(805, 300),
    ]

    monedas = []

    # El Banco de descanso en el centro exacto de la sala apoyado en el suelo (y=460)
    banco = Banco(x=ancho_sala // 2, y=460)

    return plataformas, pinchos, enemigos, orbes, portales, monedas, banco


def construir_sala_3():
    """
    SALA 3: Las Catacumbas del Vacío.
    Una nueva zona desafiante al avanzar por la derecha desde la sala del banco,
    con un abismo de pinchos, pilares góticos, plataformas flotantes, enemigos y un altar final.
    """
    ancho_sala = 2600
    alto_sala = 900
    plataformas = []
    pinchos = []
    portales = []
    enemigos = []

    # Techo sólido perimetral con SpriteSuelo1
    plataformas.append(Plataforma(pygame.Rect(0, 0, ancho_sala, 60), es_flotante=False))

    # ── CÁMARA OESTE: Entrada desde el Refugio del Banco ──────────────────────
    plataformas.append(Plataforma(pygame.Rect(0, 0, 50, 300), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(0, 460, 50, alto_sala - 460), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(0, 460, 640, alto_sala - 460), es_flotante=False))

    portales.append(PortalTransicion(
        pygame.Rect(0, 300, 36, 160),
        destino_mapa=2,
        spawn_x=ANCHO_PANTALLA - 120,
        spawn_y=385,
        nombre="<- Regreso al Refugio del Banco"
    ))

    # Repisas flotantes en la entrada
    plataformas.append(Plataforma(pygame.Rect(200, 360, 140, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(390, 265, 150, 22), es_flotante=True))

    # ── CÁMARA CENTRAL 1: La Fosa del Abismo y Pilares ────────────────────────
    # Fosa inferior con pinchos
    pinchos.append(pygame.Rect(640, 845, 500, 28))
    plataformas.append(Plataforma(pygame.Rect(640, 870, 500, 30), es_flotante=False))

    # Pilares de piedra sobre el abismo
    plataformas.append(Plataforma(pygame.Rect(720, 540, 110, 360), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(920, 460, 120, 440), es_flotante=False))

    # Ruta aérea superior con plataformas flotantes
    plataformas.append(Plataforma(pygame.Rect(650, 380, 100, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(820, 310, 120, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1010, 250, 130, 22), es_flotante=True))

    # ── CÁMARA CENTRAL 2: Gran Cripta del Pilar Gótico ────────────────────────
    plataformas.append(Plataforma(pygame.Rect(1140, 600, 620, 300), es_flotante=False))
    # Gran pilar central divisorio
    plataformas.append(Plataforma(pygame.Rect(1420, 220, 80, 380), es_flotante=False))

    # Plataformas flotantes escalonadas alrededor del pilar
    plataformas.append(Plataforma(pygame.Rect(1200, 470, 130, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1300, 340, 110, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1510, 340, 120, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1600, 470, 140, 22), es_flotante=True))

    # Pequeño foso de pinchos antes del altar este
    pinchos.append(pygame.Rect(1760, 845, 100, 28))
    plataformas.append(Plataforma(pygame.Rect(1760, 870, 100, 30), es_flotante=False))

    # ── CÁMARA ESTE: Santuario del Altar del Vacío ────────────────────────────
    plataformas.append(Plataforma(pygame.Rect(1860, 520, 740, 380), es_flotante=False))
    # Altar ceremonial elevado
    plataformas.append(Plataforma(pygame.Rect(2060, 400, 260, 120), es_flotante=False))

    # Plataformas flotantes superiores del altar
    plataformas.append(Plataforma(pygame.Rect(1910, 330, 110, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(2130, 240, 120, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(2350, 330, 110, 22), es_flotante=True))

    # Pared derecha con portal de salida hacia la Sala 4 (Nido de los Alados)
    plataformas.append(Plataforma(pygame.Rect(ancho_sala - 50, 0, 50, 340), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(ancho_sala - 50, 520, 50, alto_sala - 520), es_flotante=False))

    portales.append(PortalTransicion(
        pygame.Rect(ancho_sala - 56, 340, 36, 180),
        destino_mapa=4,
        spawn_x=100,
        spawn_y=440,
        nombre="Hacia el Nido de los Alados ->"
    ))

    # ── ENEMIGOS DE LAS CATACUMBAS ────────────────────────────────────────────
    enemigos = [
        EnemigoPatrulla(350, 400, 220, 600),      # Patrulla en la entrada
        EnemigoPatrulla(1220, 540, 1150, 1410),   # Guardián oeste del pilar
        EnemigoPatrulla(1550, 540, 1510, 1740),   # Guardián este del pilar
        EnemigoPatrulla(2150, 340, 2060, 2310),   # Guardián del Altar del Vacío
    ]

    # ── RELIQUIAS / ORBES ─────────────────────────────────────────────────────
    orbes = [
        Orbe(465, 225),   # Entrada alta
        Orbe(1075, 210),  # Cima sobre el abismo
        Orbe(1355, 300),  # Junto al pilar gótico
        Orbe(2190, 200),  # Cima del Altar del Vacío
        Orbe(2405, 290),  # Reliquia final este
    ]

    # ── MONEDAS ───────────────────────────────────────────────────────────────
    monedas = []

    banco = None
    return plataformas, pinchos, enemigos, orbes, portales, monedas, banco


def construir_sala_4():
    """
    SALA 4: El Nido de los Alados (Santuario Aéreo Carmesí).
    Habitación vertical y aérea conectada a la derecha de la Sala 3,
    custodiada por enemigos voladores con alas animadas.
    """
    ancho_sala = 2400
    alto_sala = 900
    plataformas = []
    pinchos = []
    portales = []
    enemigos = []

    # Techo sólido perimetral
    plataformas.append(Plataforma(pygame.Rect(0, 0, ancho_sala, 60), es_flotante=False))

    # ── CÁMARA OESTE: Entrada desde las Catacumbas (Sala 3) ───────────────────
    plataformas.append(Plataforma(pygame.Rect(0, 0, 50, 340), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(0, 520, 50, alto_sala - 520), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(0, 520, 520, alto_sala - 520), es_flotante=False))

    portales.append(PortalTransicion(
        pygame.Rect(0, 340, 36, 180),
        destino_mapa=3,
        spawn_x=2460,
        spawn_y=440,
        nombre="<- Regreso a las Catacumbas"
    ))

    plataformas.append(Plataforma(pygame.Rect(270, 400, 150, 22), es_flotante=True))

    # ── CÁMARA CENTRAL: Gran Abismo de Puentes Flotantes ──────────────────────
    pinchos.append(pygame.Rect(520, 845, 1330, 28))
    plataformas.append(Plataforma(pygame.Rect(520, 870, 1330, 30), es_flotante=False))

    # Pilares de apoyo y puentes aéreos para combate contra enemigos voladores
    plataformas.append(Plataforma(pygame.Rect(620, 560, 130, 340), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(810, 470, 150, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1040, 390, 160, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1280, 470, 150, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1500, 540, 140, 360), es_flotante=False))

    # Niveles superiores para aprovechar el doble salto y ataque hacia arriba
    plataformas.append(Plataforma(pygame.Rect(880, 260, 140, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1180, 230, 150, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(1450, 290, 140, 22), es_flotante=True))

    # ── CÁMARA ESTE: Altar Carmesí ────────────────────────────────────────────
    plataformas.append(Plataforma(pygame.Rect(1850, 520, 550, 380), es_flotante=False))
    plataformas.append(Plataforma(pygame.Rect(1970, 390, 140, 22), es_flotante=True))
    plataformas.append(Plataforma(pygame.Rect(2130, 280, 140, 22), es_flotante=True))

    # Pared derecha sólida
    plataformas.append(Plataforma(pygame.Rect(ancho_sala - 50, 0, 50, alto_sala), es_flotante=False))

    # ── ENEMIGOS VOLADORES (SpriteEnemigoVolador con alas) ────────────────────
    # Enemigos normales (EnemigoPatrulla) en lugar de voladores
    enemigos = [
        EnemigoPatrulla(600, 500, 500, 800),
        EnemigoPatrulla(1000, 400, 950, 1150),
        EnemigoPatrulla(1500, 350, 1400, 1600),
    ]

    orbes = [
        Orbe(950, 220),
        Orbe(1255, 190),
        Orbe(2200, 240),
    ]

    monedas = []
    banco = None
    return plataformas, pinchos, enemigos, orbes, portales, monedas, banco


def obtener_dimensiones_sala(id_mapa):
    if id_mapa == 2:
        return (ANCHO_PANTALLA, ALTO_PANTALLA)
    elif id_mapa == 3:
        return (2600, 900)
    elif id_mapa == 4:
        return (2400, 900)
    return (MUNDO_ANCHO, MUNDO_ALTO)


def obtener_nombre_sala(id_mapa):
    if id_mapa == 2:
        return "Refugio del Banco"
    elif id_mapa == 3:
        return "Catacumbas del Vacío"
    elif id_mapa == 4:
        return "Nido de los Alados"
    return "Cavernas Subterráneas"


def construir_mundo(id_mapa=1):
    if id_mapa == 4:
        return construir_sala_4()
    elif id_mapa == 3:
        return construir_sala_3()
    elif id_mapa == 2:
        return construir_sala_2()
    return construir_sala_1()


# ==============================================================================
# RENDERIZADO DEL ENTORNO
# ==============================================================================
def dibujar_fondo_parallax(superficie, camara, id_mapa=1, tiempo_global=0.0):
    if id_mapa == 2:
        # ── SALA 2: El Refugio del Banco — ambiente cálido, íntimo y pacífico ────
        superficie.fill((16, 14, 24))

        # Luz etérea y tenue en el centro de la habitación
        centro_x = ANCHO_PANTALLA // 2
        centro_y = ALTO_PANTALLA // 2
        surf_luz = pygame.Surface((ANCHO_PANTALLA, ALTO_PANTALLA), pygame.SRCALPHA)
        for r in range(240, 30, -30):
            alfa = int(28 * (1.0 - (r / 240.0)))
            pygame.draw.circle(surf_luz, (70, 150, 230, alfa), (centro_x, centro_y + 30), r)
        superficie.blit(surf_luz, (0, 0))

        # Arco arquitectónico decorativo en el muro de fondo
        pygame.draw.rect(superficie, (24, 20, 34), (centro_x - 170, 80, 340, 380), border_radius=12)
        pygame.draw.rect(superficie, (45, 38, 62), (centro_x - 170, 80, 340, 380), 2, border_radius=12)
        pygame.draw.rect(superficie, (32, 28, 44), (centro_x - 140, 110, 280, 350), border_radius=8)

        # Destellos sutiles de paz / motas de polvo místico flotante
        random.seed(88)
        for _ in range(24):
            sx = random.randint(90, ANCHO_PANTALLA - 90)
            sy = random.randint(90, ALTO_PANTALLA - 110)
            pygame.draw.circle(superficie, (140, 210, 255), (sx, sy), 2)
        random.seed()

    elif id_mapa == 3:
        # ── SALA 3: Las Catacumbas del Vacío (púrpura abisal y cian espectral) ──
        superficie.fill((10, 8, 18))

        offset_x1 = int(camara.x * 0.18)
        offset_y1 = int(camara.y * 0.15)
        for i in range(-1, (ANCHO_PANTALLA // 240) + 3):
            x = i * 240 - (offset_x1 % 240)
            pygame.draw.rect(superficie, (18, 14, 28), (x, 60 - int(offset_y1 * 0.25), 68, ALTO_PANTALLA + 200))
            pygame.draw.circle(superficie, (30, 22, 48), (x + 34, int(170 - offset_y1 * 0.2)), 40)

        offset_x2 = int(camara.x * 0.36)
        for i in range(-1, (ANCHO_PANTALLA // 160) + 3):
            x = i * 160 - (offset_x2 % 160)
            h = 160 + (i % 4) * 45
            y = ALTO_PANTALLA - h + 20 - int(camara.y * 0.22)
            pygame.draw.polygon(superficie, (24, 18, 38), [
                (x, ALTO_PANTALLA),
                (x + 80, y),
                (x + 160, ALTO_PANTALLA)
            ])

        random.seed(133)
        for _ in range(30):
            sx = (random.randint(0, ANCHO_PANTALLA) - int(camara.x * 0.12)) % ANCHO_PANTALLA
            sy = (random.randint(50, ALTO_PANTALLA - 40) - int(camara.y * 0.12)) % ALTO_PANTALLA
            pygame.draw.circle(superficie, (140, 100, 230), (sx, sy), 2)
        random.seed()

    elif id_mapa == 4:
        # ── SALA 4: Nido de los Alados (carmesí abisal y cenizas flotantes) ───
        superficie.fill((16, 6, 12))

        offset_x1 = int(camara.x * 0.18)
        offset_y1 = int(camara.y * 0.15)
        for i in range(-1, (ANCHO_PANTALLA // 240) + 3):
            x = i * 240 - (offset_x1 % 240)
            pygame.draw.rect(superficie, (28, 10, 18), (x, 60 - int(offset_y1 * 0.25), 68, ALTO_PANTALLA + 200))
            pygame.draw.circle(superficie, (46, 14, 24), (x + 34, int(170 - offset_y1 * 0.2)), 40)

        offset_x2 = int(camara.x * 0.36)
        for i in range(-1, (ANCHO_PANTALLA // 160) + 3):
            x = i * 160 - (offset_x2 % 160)
            h = 160 + (i % 4) * 45
            y = ALTO_PANTALLA - h + 20 - int(camara.y * 0.22)
            pygame.draw.polygon(superficie, (36, 12, 20), [
                (x, ALTO_PANTALLA),
                (x + 80, y),
                (x + 160, ALTO_PANTALLA)
            ])

        random.seed(211)
        for _ in range(30):
            sx = (random.randint(0, ANCHO_PANTALLA) - int(camara.x * 0.12)) % ANCHO_PANTALLA
            sy = (random.randint(50, ALTO_PANTALLA - 40) - int(camara.y * 0.12)) % ALTO_PANTALLA
            pygame.draw.circle(superficie, (200, 60, 70), (sx, sy), 2)
        random.seed()

    else:
        # ── SALA 1: Cavernas Góticas (original) ──────────────────────────────
        superficie.fill(COLOR_FONDO_LEJANO)
        offset_x1 = int(camara.x * 0.15)
        offset_y1 = int(camara.y * 0.15)
        for i in range(-1, (ANCHO_PANTALLA // 260) + 3):
            x = i * 260 - (offset_x1 % 260)
            pygame.draw.rect(superficie, (18, 22, 34), (x, 80 - offset_y1 * 0.3, 75, ALTO_PANTALLA + 200))
            pygame.draw.circle(superficie, (25, 30, 48), (x + 37, int(200 - offset_y1 * 0.2)), 45)

        offset_x2 = int(camara.x * 0.40)
        for i in range(-1, (ANCHO_PANTALLA // 180) + 3):
            x = i * 180 - (offset_x2 % 180)
            h = 180 + (i % 3) * 60
            y = ALTO_PANTALLA - h + 20 - int(camara.y * 0.25)
            pygame.draw.polygon(superficie, COLOR_FONDO_MEDIO, [
                (x, ALTO_PANTALLA),
                (x + 90, y),
                (x + 180, ALTO_PANTALLA)
            ])


def dibujar_plataformas_y_pinchos(superficie, plataformas, pinchos, camara):
    sprites_suelo = cargar_sprites_suelo()
    for plat in plataformas:
        rect_cam = camara.aplicar_rect(plat.rect)
        if not rect_cam.colliderect(pygame.Rect(0, 0, ANCHO_PANTALLA, ALTO_PANTALLA)):
            continue

        # Hornear la textura de SpriteSuelo1 una sola vez por plataforma
        if plat.superficie is None:
            plat.superficie = generar_superficie_plataforma(plat, sprites_suelo)

        if plat.superficie is not None:
            superficie.blit(plat.superficie, rect_cam.topleft)

    for p in pinchos:
        rect_cam = camara.aplicar_rect(p)
        if not rect_cam.colliderect(pygame.Rect(0, 0, ANCHO_PANTALLA, ALTO_PANTALLA)):
            continue
        paso = 18
        num_pinchos = max(1, rect_cam.width // paso)
        for i in range(num_pinchos):
            px = rect_cam.x + i * paso
            py = rect_cam.bottom
            puntos = [(px, py), (px + paso // 2, rect_cam.y), (px + paso, py)]
            pygame.draw.polygon(superficie, COLOR_PINCHOS, puntos)
            pygame.draw.polygon(superficie, (255, 120, 120), puntos, 1)
