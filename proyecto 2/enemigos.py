"""
Módulo de Enemigos.
Contiene:
- EnemigoPatrulla: Criaturas terrestres que patrullan plataformas.
- EnemigoVolador: Murciélagos/Espectros celestes que vuelan con movimiento ondulatorio,
  persiguen al jugador al acercarse y son ideales para derrotar con el ataque hacia arriba.
"""

import io
import math
import os
import random
import pygame
from config import MUNDO_ANCHO, MUNDO_ALTO

_CACHE_FRAMES_ENEMIGO = None


def _saltar_subbloques(datos, pos):
    while pos < len(datos) and datos[pos] != 0:
        pos += 1 + datos[pos]
    return pos + 1


def _extraer_frames_gif(ruta):
    """Divide un GIF animado de fotogramas independientes en superficies de Pygame."""
    with open(ruta, "rb") as f:
        datos = f.read()

    if len(datos) < 13 or datos[:3] != b"GIF":
        return []

    packed = datos[10]
    pos = 13
    if packed & 0x80:
        pos += 3 * (1 << ((packed & 0x07) + 1))

    cabecera_gct = datos[:pos]
    ultimo_gce = b""
    frames = []
    hay_pantalla = pygame.display.get_surface() is not None

    while pos < len(datos):
        bloque = datos[pos]
        if bloque == 0x21:
            etiqueta = datos[pos + 1] if pos + 1 < len(datos) else 0
            inicio = pos
            pos = _saltar_subbloques(datos, pos + 2)
            if etiqueta == 0xF9:
                ultimo_gce = datos[inicio:pos]
        elif bloque == 0x2C:
            inicio_img = pos
            if pos + 9 >= len(datos):
                break
            packed_local = datos[pos + 9]
            pos += 10
            if packed_local & 0x80:
                pos += 3 * (1 << ((packed_local & 0x07) + 1))
            pos += 1  # Tamaño mínimo LZW
            pos = _saltar_subbloques(datos, pos)

            gif_individual = cabecera_gct + ultimo_gce + datos[inicio_img:pos] + b";"
            surf = pygame.image.load(io.BytesIO(gif_individual), "frame.gif")
            if hay_pantalla:
                surf = surf.convert_alpha()
            frames.append(surf)
        elif bloque == 0x3B:
            break
        else:
            break

    return frames


def cargar_frames_enemigo(escala=1.5):
    """Carga y cachea los fotogramas de ImagenesJuego/SpriteEnemigo.gif escalados."""
    global _CACHE_FRAMES_ENEMIGO
    if _CACHE_FRAMES_ENEMIGO is not None:
        return _CACHE_FRAMES_ENEMIGO

    posibles_rutas = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ImagenesJuego", "SpriteEnemigo.gif"),
        os.path.join("ImagenesJuego", "SpriteEnemigo.gif"),
        os.path.join("..", "proyecto", "ImagenesJuego", "SpriteEnemigo.gif"),
    ]

    ruta_encontrada = next((r for r in posibles_rutas if os.path.exists(r)), None)
    frames_escalados = []

    if ruta_encontrada:
        frames_base = _extraer_frames_gif(ruta_encontrada)
        if not frames_base:
            surf = pygame.image.load(ruta_encontrada)
            if pygame.display.get_surface() is not None:
                surf = surf.convert_alpha()
            frames_base = [surf]

        for surf in frames_base:
            w, h = surf.get_size()
            frames_escalados.append(pygame.transform.scale(surf, (int(w * escala), int(h * escala))))

    _CACHE_FRAMES_ENEMIGO = frames_escalados
    return _CACHE_FRAMES_ENEMIGO


class EnemigoPatrulla:
    def __init__(self, x, y, limite_izq, limite_der):
        # Hitbox más compacta alineada con la base original (y + 42)
        self.rect = pygame.Rect(x, y + 8, 34, 34)
        self.suelo_bottom = y + 42
        self.limite_izq = limite_izq
        self.limite_der = limite_der

        # Movimiento, salto y ataque
        self.velocidad = 110.0
        self.velocidad_salto_x = 250.0
        self.fuerza_salto = -490.0
        self.gravedad = 1400.0
        self.velocidad_caida_max = 900.0
        self.vy = 0.0
        self.vx_salto = 0.0
        self.en_suelo = True
        self.direccion = 1  # 1: derecha, -1: izquierda

        # Detección y estados de ataque por salto
        self.rango_deteccion_x = 280
        self.rango_deteccion_y = 160
        self.estado = "patrulla"  # patrulla | preparando | saltando | aterrizando
        self.tiempo_estado = 0.0
        self.cooldown_salto = 0.0

        # Salud y recompensa en monedas
        self.vida = 30
        self.vida_max = 30
        self.vivo = True
        self.recompensa_entregada = False
        self.monedas_drop = 5
        self.tiempo_herido = 0.0

        # Sprites separados por orientación:
        # En SpriteEnemigo.gif, los pares (0,2,4,6,8) miran a la izquierda y los impares (1,3,5,7,9) a la derecha.
        frames = cargar_frames_enemigo(escala=1.5)
        if len(frames) >= 10:
            self.frames_izq = [frames[0], frames[2], frames[4], frames[6], frames[8]]
            self.frames_der = [frames[1], frames[3], frames[5], frames[7], frames[9]]
        elif len(frames) >= 2:
            self.frames_izq = frames[0::2]
            self.frames_der = frames[1::2]
        elif len(frames) == 1:
            self.frames_izq = [frames[0]]
            self.frames_der = [pygame.transform.flip(frames[0], True, False)]
        else:
            self.frames_izq = []
            self.frames_der = []

        self.indice_anim = 0.0

    def _resolver_colisiones_horizontales(self, plataformas, mov_x):
        if self.rect.left < 0:
            self.rect.left = 0
            return True
        if self.rect.right > MUNDO_ANCHO:
            self.rect.right = MUNDO_ANCHO
            return True
        if not plataformas:
            return False

        choco = False
        for plat in plataformas:
            if plat.es_flotante:
                continue
            if self.rect.colliderect(plat.rect):
                if mov_x > 0:
                    self.rect.right = plat.rect.left
                    choco = True
                elif mov_x < 0:
                    self.rect.left = plat.rect.right
                    choco = True
        return choco

    def _tiene_soporte_en_suelo(self, plataformas):
        if not plataformas:
            return self.rect.bottom >= self.suelo_bottom
        sonda = self.rect.move(0, 2)
        for plat in plataformas:
            if sonda.colliderect(plat.rect):
                if plat.es_flotante and self.rect.bottom > plat.rect.top + 6:
                    continue
                return True
        return False

    def _actualizar_limites_al_aterrizar(self, plat):
        misma_plataforma = (
            plat.rect.top == self.suelo_bottom
            and self.rect.left >= self.limite_izq
            and self.rect.right <= self.limite_der
        )
        self.suelo_bottom = plat.rect.top
        if not misma_plataforma:
            self.limite_izq = plat.rect.left
            self.limite_der = plat.rect.right

    def actualizar(self, dt, jugador, sistema_particulas, plataformas=None):
        if not self.vivo:
            return

        if self.tiempo_herido > 0:
            self.tiempo_herido -= dt
        if self.cooldown_salto > 0:
            self.cooldown_salto -= dt

        dx = jugador.rect.centerx - self.rect.centerx
        dy = jugador.rect.centery - self.rect.centery
        jugador_cercano = abs(dx) <= self.rango_deteccion_x and abs(dy) <= self.rango_deteccion_y

        if self.estado == "patrulla":
            if plataformas and not self._tiene_soporte_en_suelo(plataformas):
                self.estado = "saltando"
                self.en_suelo = False
                self.vx_salto = 0.0
            elif jugador_cercano and self.en_suelo and self.cooldown_salto <= 0:
                self.direccion = 1 if dx >= 0 else -1
                self.estado = "preparando"
                self.tiempo_estado = 0.18
            else:
                mov_x = int(self.direccion * self.velocidad * dt)
                self.rect.x += mov_x
                if self._resolver_colisiones_horizontales(plataformas, mov_x):
                    self.direccion *= -1
                if self.rect.right >= self.limite_der:
                    self.rect.right = self.limite_der
                    self.direccion = -1
                elif self.rect.left <= self.limite_izq:
                    self.rect.left = self.limite_izq
                    self.direccion = 1
                self.indice_anim += 4.5 * dt

        elif self.estado == "preparando":
            self.direccion = 1 if dx >= 0 else -1
            self.tiempo_estado -= dt
            if self.tiempo_estado <= 0:
                self.estado = "saltando"
                self.en_suelo = False
                self.vy = self.fuerza_salto
                self.vx_salto = self.direccion * self.velocidad_salto_x
                sistema_particulas.emitir_polvo(self.rect.centerx, self.rect.bottom, cantidad=6, color=(150, 120, 200))

        elif self.estado == "saltando":
            prev_bottom = self.rect.bottom
            self.vy = min(self.velocidad_caida_max, self.vy + self.gravedad * dt)

            mov_x = int(self.vx_salto * dt)
            self.rect.x += mov_x
            if self._resolver_colisiones_horizontales(plataformas, mov_x):
                self.vx_salto = 0.0

            self.rect.y += int(self.vy * dt)

            aterrizo = False
            if plataformas:
                for plat in plataformas:
                    if not self.rect.colliderect(plat.rect):
                        continue
                    if plat.es_flotante:
                        if self.vy >= 0 and prev_bottom <= plat.rect.top + 14:
                            self.rect.bottom = plat.rect.top
                            self._actualizar_limites_al_aterrizar(plat)
                            aterrizo = True
                            break
                    else:
                        if self.vy >= 0 and prev_bottom <= plat.rect.top + 18:
                            self.rect.bottom = plat.rect.top
                            self._actualizar_limites_al_aterrizar(plat)
                            aterrizo = True
                            break
                        elif self.vy < 0:
                            self.rect.top = plat.rect.bottom
                            self.vy = 0.0
            elif self.rect.bottom >= self.suelo_bottom:
                self.rect.bottom = self.suelo_bottom
                aterrizo = True

            if aterrizo:
                self.vy = 0.0
                self.vx_salto = 0.0
                self.en_suelo = True
                self.estado = "aterrizando"
                self.tiempo_estado = 0.16
                self.cooldown_salto = 1.35
                sistema_particulas.emitir_polvo(self.rect.centerx, self.rect.bottom, cantidad=8, color=(150, 120, 200))
            elif self.rect.top > MUNDO_ALTO + 100:
                self.vivo = False
                return

        elif self.estado == "aterrizando":
            self.tiempo_estado -= dt
            if self.tiempo_estado <= 0:
                self.estado = "patrulla"

        # Detección de golpe del ataque del jugador
        if jugador.tiempo_ataque > 0 and not jugador.ha_golpeado_en_este_ataque:
            if self.rect.colliderect(jugador.hitbox_ataque):
                jugador.ha_golpeado_en_este_ataque = True
                self.recibir_dano(15, 1 if jugador.mirando_derecha else -1, sistema_particulas)

        # Colisión con el jugador (daño por contacto)
        if self.rect.colliderect(jugador.rect):
            dir_empuje = 1 if jugador.rect.centerx > self.rect.centerx else -1
            jugador.recibir_dano(20, dir_empuje, sistema_particulas)

    def recibir_dano(self, cantidad, empuje_x, sistema_particulas):
        self.vida -= cantidad
        self.tiempo_herido = 0.25
        self.rect.x = max(0, min(MUNDO_ANCHO - self.rect.width, self.rect.x + empuje_x * 20))
        sistema_particulas.emitir_chispas_golpe(self.rect.centerx, self.rect.centery, cantidad=14, color=(255, 120, 60))

        if self.vida <= 0:
            self.vivo = False
            sistema_particulas.emitir_chispas_golpe(self.rect.centerx, self.rect.centery, cantidad=25, color=(255, 80, 50))

    def _obtener_sprite_actual(self):
        conjunto = self.frames_der if self.direccion >= 0 else self.frames_izq
        if not conjunto:
            return None

        if len(conjunto) < 5:
            return conjunto[int(self.indice_anim) % len(conjunto)]

        # Índices dentro del conjunto direccional:
        # 0: normal, 1: paso/caída, 2: estirado/salto, 3: comprimido medio, 4: comprimido fuerte
        if self.estado == "preparando":
            idx = 4 if self.tiempo_estado < 0.10 else 3
        elif self.estado == "saltando":
            idx = 2 if self.vy < 0 else 1
        elif self.estado == "aterrizando":
            idx = 4 if self.tiempo_estado > 0.08 else 3
        else:
            ciclo_patrulla = (0, 1, 3, 1)
            idx = ciclo_patrulla[int(self.indice_anim) % len(ciclo_patrulla)]

        return conjunto[idx]

    def dibujar(self, superficie, camara):
        if not self.vivo:
            return
        rect_cam = camara.aplicar_rect(self.rect)

        sprite = self._obtener_sprite_actual()
        if sprite is not None:
            dib_x = rect_cam.centerx - (sprite.get_width() // 2)
            dib_y = rect_cam.bottom - sprite.get_height() + 3
            if self.tiempo_herido > 0:
                sprite_dib = sprite.copy()
                sprite_dib.fill((160, 160, 160, 0), special_flags=pygame.BLEND_RGBA_ADD)
                superficie.blit(sprite_dib, (dib_x, dib_y))
            else:
                superficie.blit(sprite, (dib_x, dib_y))
            by = dib_y - 4
        else:
            color_cuerpo = (230, 230, 230) if self.tiempo_herido > 0 else (75, 45, 60)
            pygame.draw.rect(superficie, color_cuerpo, rect_cam, border_radius=6)
            pygame.draw.rect(superficie, (180, 50, 70), rect_cam, 2, border_radius=6)
            by = rect_cam.top - 9

        # Barra de salud superior
        bw = rect_cam.width
        bh = 5
        bx = rect_cam.x
        pygame.draw.rect(superficie, (30, 30, 30), (bx, by, bw, bh))
        vida_w = int((self.vida / self.vida_max) * bw)
        pygame.draw.rect(superficie, (240, 70, 70), (bx, by, vida_w, bh))


# Cache for EnemigoVolador frames
_GLOBAL_CACHE_FRAMES_VOLADOR = None

def cargar_frames_volador(tamano=(52, 78)):
    """Carga y cachea los fotogramas del sprite sheet SpriteEnemigoVolador.png.
    El sheet tiene 2 filas y 3 columnas de 48x48 píxeles.
    Cada fotograma se escala al tamaño especificado.
    """
    global _GLOBAL_CACHE_FRAMES_VOLADOR
    if _GLOBAL_CACHE_FRAMES_VOLADOR is not None:
        return _GLOBAL_CACHE_FRAMES_VOLADOR
    posibles_rutas = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ImagenesJuego", "SpriteEnemigoVolador.png"),
        os.path.join("ImagenesJuego", "SpriteEnemigoVolador.png"),
        os.path.join("..", "proyecto", "ImagenesJuego", "SpriteEnemigoVolador.png"),
    ]
    ruta = next((r for r in posibles_rutas if os.path.exists(r)), None)
    frames = []
    if ruta:
        sheet = pygame.image.load(ruta)
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert_alpha()
        frame_w, frame_h = 48, 48
        cols = sheet.get_width() // frame_w
        rows = sheet.get_height() // frame_h
        for row in range(rows):
            for col in range(cols):
                rect = pygame.Rect(col * frame_w, row * frame_h, frame_w, frame_h)
                frame = sheet.subsurface(rect).copy()
                frame = pygame.transform.scale(frame, tamano)
                frames.append(frame)
    _GLOBAL_CACHE_FRAMES_VOLADOR = frames
    return _GLOBAL_CACHE_FRAMES_VOLADOR
class EnemigoVolador:
    """Criatura alada que usa SpriteEnemigoVolador con alas animadas a juego y acecha al jugador."""
    def __init__(self, x, y, rango_patrulla_x=220):
        self.centro_x = float(x)
        self.centro_y = float(y)
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.prev_x = float(x)
        self.rango_x = rango_patrulla_x
        self.rect = pygame.Rect(x - 20, y - 28, 40, 56)

        self.velocidad = 125.0
        self.tiempo_vuelo = random.uniform(0.0, 10.0)
        self.vida = 30
        self.vida_max = 30
        self.vivo = True
        self.recompensa_entregada = False
        self.monedas_drop = 5
        self.tiempo_herido = 0.0
        self.aleteo = random.uniform(0.0, math.pi * 2)
        self.mirando_derecha = True
        self.frames = cargar_frames_volador((40, 60))
        self.sprite = None  # legacy placeholder


    def actualizar(self, dt, jugador, sistema_particulas, plataformas=None):
        if not self.vivo:
            return

        if self.tiempo_herido > 0:
            self.tiempo_herido -= dt

        self.prev_x = self.pos_x
        # Update speed of wing/flap animation (slower)
        self.aleteo += dt * 5.0  # slower than before

        # Calcular distancia al jugador
        dist_x = jugador.rect.centerx - self.pos_x
        dist_y = (jugador.rect.centery - 35) - self.pos_y
        dist = math.hypot(dist_x, dist_y)
        self.jugador_cerca = dist < 200  # comienza a seguir al jugador cuando está cerca

        # Si el jugador está cerca (menos de 200px), el volador lo acecha suavemente
        if self.jugador_cerca and dist > 1:
            # Persecución en picada suave
            self.pos_x += (dist_x / dist) * self.velocidad * dt
            self.pos_y += (dist_y / dist) * (self.velocidad * 0.85) * dt
            # Mirar hacia la dirección del jugador solo cuando está cerca
            self.mirando_derecha = dist_x > 0
        else:

            # Patrulla ondulante en reposo
            self.pos_x = self.centro_x + math.sin(self.tiempo_vuelo * 0.7) * self.rango_x
            self.pos_y = self.centro_y + math.sin(self.tiempo_vuelo * 2.0) * 35

        if abs(self.pos_x - self.prev_x) > 0.2:
            self.mirando_derecha = self.pos_x > self.prev_x

        self.rect.center = (int(self.pos_x), int(self.pos_y))

        # Detección de impacto del ataque del jugador (horizontal o hacia arriba)
        if jugador.tiempo_ataque > 0 and not jugador.ha_golpeado_en_este_ataque:
            if self.rect.colliderect(jugador.hitbox_ataque):
                jugador.ha_golpeado_en_este_ataque = True
                empuje = 1 if jugador.mirando_derecha else -1
                if jugador.direccion_ataque == "arriba":
                    empuje = 0
                    self.pos_y -= 35  # Rebote hacia arriba al ser golpeado desde abajo
                self.recibir_dano(20, empuje, sistema_particulas)

        # Daño por contacto con el jugador
        if self.rect.colliderect(jugador.rect):
            dir_empuje = 1 if jugador.rect.centerx > self.rect.centerx else -1
            jugador.recibir_dano(16, dir_empuje, sistema_particulas)

    def recibir_dano(self, cantidad, empuje_x, sistema_particulas):
        self.vida -= cantidad
        self.tiempo_herido = 0.25
        self.pos_x += empuje_x * 25
        sistema_particulas.emitir_chispas_golpe(self.rect.centerx, self.rect.centery, cantidad=14, color=(200, 60, 60))

        if self.vida <= 0:
            self.vivo = False
            sistema_particulas.emitir_chispas_golpe(self.rect.centerx, self.rect.centery, cantidad=25, color=(180, 30, 30))

    def _dibujar_alas_estilo_enemigo(self, superficie, cx, cy):
        """Dibuja alas membranosas en carmesí oscuro (114,8,8) y contorno negro (0,0,0) a juego con SpriteEnemigoVolador."""
        batida = math.sin(self.aleteo)
        dy_punta = int(batida * 18) - 10
        dy_medio = int(batida * 10) - 4

        color_ala = (114, 8, 8)
        color_sombra = (66, 14, 14)
        color_borde = (0, 0, 0)

        # Ala izquierda (membrana puntiaguda estilo murciélago/demonio)
        pts_izq = [
            (cx - 10, cy - 6),
            (cx - 32, cy - 22 + dy_medio),
            (cx - 50, cy - 16 + dy_punta),
            (cx - 38, cy + 2 + dy_medio // 2),
            (cx - 26, cy + 10),
            (cx - 12, cy + 8),
        ]
        # Ala derecha
        pts_der = [
            (cx + 10, cy - 6),
            (cx + 32, cy - 22 + dy_medio),
            (cx + 50, cy - 16 + dy_punta),
            (cx + 38, cy + 2 + dy_medio // 2),
            (cx + 26, cy + 10),
            (cx + 12, cy + 8),
        ]

        for pts, signo in ((pts_izq, -1), (pts_der, 1)):
            pygame.draw.polygon(superficie, color_ala, pts)
            # Nervadura interna oscura
            pygame.draw.line(superficie, color_sombra, (cx + 10 * signo, cy - 4), (cx + 36 * signo, cy - 8 + dy_medio), 2)
            pygame.draw.line(superficie, color_sombra, (cx + 10 * signo, cy + 2), (cx + 26 * signo, cy + 10), 2)
            # Contorno negro idéntico al sprite
            pygame.draw.polygon(superficie, color_borde, pts, 2)

    def dibujar(self, superficie, camara):
        if not self.vivo:
            return
        rect_cam = camara.aplicar_rect(self.rect)
        cx, cy = rect_cam.centerx, rect_cam.centery

        # Sombra tenue proyectada debajo
        sombra_x, sombra_y = camara.aplicar_pos(self.rect.centerx, self.rect.centery + 75)
        pygame.draw.ellipse(superficie, (10, 12, 20), (sombra_x - 16, sombra_y - 4, 32, 8))

        # Dibujar alas detrás del cuerpo del enemigo  # (alas removed per user request)
        # self._dibujar_alas_estilo_enemigo(superficie, cx, cy - 4)

        # Dibujar sprite animado del volador
        if self.frames:
            # Seleccionar fotograma según aleteo (velocidad de animación)
            frame_idx = int(self.aleteo * 2) % len(self.frames)  # 2 ciclos por radian de aleteo
            img = self.frames[frame_idx]
            if not self.mirando_derecha:
                img = pygame.transform.flip(img, True, False)
            if self.tiempo_herido > 0:
                img = img.copy()
                img.fill((255, 160, 160, 255), special_flags=pygame.BLEND_RGBA_MULT)
            superficie.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))
        else:
            # Fallback dibujar círculo simple si no hay frames
            color_cuerpo = (255, 255, 255) if self.tiempo_herido > 0 else (114, 8, 8)
            pygame.draw.circle(superficie, color_cuerpo, (cx, cy), 16)
            pygame.draw.circle(superficie, (0, 0, 0), (cx, cy), 16, 2)


        # Barra de vida superior
        bw = 36
        bh = 4
        bx = cx - bw // 2
        by = cy - 44
        pygame.draw.rect(superficie, (20, 20, 30), (bx, by, bw, bh))
        v_w = int((self.vida / self.vida_max) * bw)
        pygame.draw.rect(superficie, (220, 40, 50), (bx, by, v_w, bh))
