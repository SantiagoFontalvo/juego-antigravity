"""
Punto de Entrada Principal del Juego Metroidvania 2D.
Integra y coordina todos los módulos:
- config.py          -> Parámetros de pantalla, mundo y colores.
- personaje.py       -> Lógica del jugador, movimiento, saltos, ataque y animaciones.
- sprites_espada.py  -> Generador de sprites del tajo de la espada (Slash VFX).
- escenario.py       -> Plataformas (sólidas y flotantes/one-way), pinchos y orbes.
- enemigos.py        -> Patrullaje de criaturas, daño e inteligencia artificial.
- camara.py          -> Desplazamiento cinemático de la vista.
- particulas.py      -> Efectos visuales de polvo, impactos y estelas.
- interfaz.py        -> HUD, vida, estamina de dash y mini-mapa.
- audio.py           -> Efectos sonoros retro en tiempo real.
"""
   
import os
import sys
import pygame

from config import ANCHO_PANTALLA, ALTO_PANTALLA, FPS, MUNDO_ANCHO, MUNDO_ALTO, COLOR_ORO
from camara import Camara
from particulas import SistemaParticulas
from personaje import Jugador
from sprites_espada import crear_sprites_espada
from escenario import (
    construir_mundo, dibujar_fondo_parallax, dibujar_plataformas_y_pinchos,
    obtener_dimensiones_sala, obtener_nombre_sala, Moneda
)
from interfaz import dibujar_hud, dibujar_game_over, dibujar_menu_principal, dibujar_pantalla_controles, dibujar_mapa_completo
from audio import GestorAudio


def cargar_frames_jugador():
    """Carga los fotogramas de movimiento (caminar/idle/salto) del spritesheet de 256x256."""
    posibles_rutas = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ImagenesJuego", "spriteJugador.png"),
        os.path.join("ImagenesJuego", "spriteJugador.png"),
        os.path.join("..", "proyecto", "ImagenesJuego", "spriteJugador.png")
    ]
    ruta_encontrada = None
    for r in posibles_rutas:
        if os.path.exists(r):
            ruta_encontrada = r
            break

    if not ruta_encontrada:
        print(f"Error: No se encontró la imagen en {posibles_rutas}")
        pygame.quit()
        sys.exit(1)

    spritesheet = pygame.image.load(ruta_encontrada).convert_alpha()
    frame_ancho = 64
    frame_alto = 64
    escala = 2
    frames = []

    for fila in range(4):
        for col in range(4):
            rect = pygame.Rect(col * frame_ancho, fila * frame_alto, frame_ancho, frame_alto)
            sub = spritesheet.subsurface(rect)
            if sub.get_bounding_rect().width > 0:
                frame_escalado = pygame.transform.scale(sub, (frame_ancho * escala, frame_alto * escala))
                frames.append(frame_escalado)

    return frames


def cargar_frames_ataque():
    """Carga los fotogramas del spritesheet de ataque del jugador (spriteJugadorAtaque.png)."""
    posibles_rutas = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ImagenesJuego", "spriteJugadorAtaque.png"),
        os.path.join("ImagenesJuego", "spriteJugadorAtaque.png"),
        os.path.join("..", "proyecto", "ImagenesJuego", "spriteJugadorAtaque.png")
    ]
    ruta_encontrada = None
    for r in posibles_rutas:
        if os.path.exists(r):
            ruta_encontrada = r
            break

    if not ruta_encontrada:
        print(f"Aviso: No se encontró spriteJugadorAtaque.png en {posibles_rutas}")
        return []

    spritesheet = pygame.image.load(ruta_encontrada).convert_alpha()
    frame_ancho = 64
    frame_alto = 64
    escala = 2
    frames_atk = []

    # La hoja de ataque es de 128x128 con 4 cuadros (2x2 de 64x64)
    for fila in range(2):
        for col in range(2):
            rect = pygame.Rect(col * frame_ancho, fila * frame_alto, frame_ancho, frame_alto)
            sub = spritesheet.subsurface(rect)
            if sub.get_bounding_rect().width > 0:
                frame_escalado = pygame.transform.scale(sub, (frame_ancho * escala, frame_alto * escala))
                frames_atk.append(frame_escalado)

    return frames_atk


def cargar_frames_caminar():
    """Carga los fotogramas de caminata del spritesheet spriteJugaCaminando.png (192x192, grilla 3x3 de 64x64)."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    posibles_rutas = [
        os.path.join(base_dir, "ImagenesJuego", "spriteJugaCaminando.png"),
        os.path.join("ImagenesJuego", "spriteJugaCaminando.png"),
        os.path.join(base_dir, "ImagenesJuego", "spriteJugadorCaminando.png"),
        os.path.join("ImagenesJuego", "spriteJugadorCaminando.png"),
    ]
    ruta_encontrada = next((r for r in posibles_rutas if os.path.exists(r)), None)
    if not ruta_encontrada:
        print(f"Aviso: No se encontró spriteJugaCaminando.png en {posibles_rutas}")
        return []

    spritesheet = pygame.image.load(ruta_encontrada).convert_alpha()
    frame_ancho = 64
    frame_alto = 64
    escala = 2
    cols = max(1, spritesheet.get_width() // frame_ancho)
    filas = max(1, spritesheet.get_height() // frame_alto)
    frames_walk = []

    for fila in range(filas):
        for col in range(cols):
            rect = pygame.Rect(col * frame_ancho, fila * frame_alto, frame_ancho, frame_alto)
            sub = spritesheet.subsurface(rect)
            if sub.get_bounding_rect().width > 0:
                frame_escalado = pygame.transform.scale(sub, (frame_ancho * escala, frame_alto * escala))
                frames_walk.append(frame_escalado)

    return frames_walk


visited_rooms = set()

pygame.init()
pygame.display.set_caption("Lord of the Void")
pantalla = pygame.display.set_mode((ANCHO_PANTALLA, ALTO_PANTALLA))
reloj = pygame.time.Clock()

fuente = pygame.font.Font(None, 20)
fuente_titulos = pygame.font.Font(None, 26)
fuente_victoria = pygame.font.Font(None, 46)
fuente_gameover = pygame.font.Font(None, 64)
fuente_media = pygame.font.Font(None, 28)
fuente_gran_titulo = pygame.font.Font(None, 78)
fuente_botones = pygame.font.Font(None, 34)

# Estado de la Aplicación: 'menu', 'controles', 'jugando'
estado_juego = "menu"
tiempo_menu = 0.0
botones_menu = {}
boton_volver_rect = None

# Cargar recursos gráficos y de audio
frames_jugador = cargar_frames_jugador()
frames_caminar = cargar_frames_caminar()
frames_ataque = cargar_frames_ataque()
frames_espada = crear_sprites_espada()
# Estado del Mundo y Carga de la Sala Inicial
sala_actual = 1
visited_rooms.add(sala_actual)
plataformas, pinchos, enemigos, orbes, portales, monedas, banco_actual = construir_mundo(sala_actual)

# Instanciar personaje con soporte completo de animación de caminata, ataque y espada
jugador = Jugador(
    120, 600, frames_jugador,
    frames_ataque=frames_ataque,
    frames_espada=frames_espada,
    frames_caminar=frames_caminar
)
camara = Camara(ANCHO_PANTALLA, ALTO_PANTALLA, MUNDO_ANCHO, MUNDO_ALTO)
sistema_particulas = SistemaParticulas()
audio = GestorAudio()

# Punto de control / Guardado en Banco
checkpoint_sala = 1
checkpoint_pos = (120, 600)
jugador_cerca_banco = False
toast_banco_timer = 0.0

orbes_recolectados = 0
total_orbes = len(orbes)
monedas_recolectadas = 0
ejecutando = True
boton_reintentar_rect = None

# Efecto de fundido entre salas (Screen Fade)
alfa_fade = 0.0
cambiando_sala = False
info_transicion = None

def reiniciar_todo(volver_al_inicio=False):
    global orbes_recolectados, total_orbes, monedas_recolectadas, plataformas, pinchos, enemigos, orbes, portales, monedas, banco_actual, sala_actual, cambiando_sala, alfa_fade, checkpoint_sala, checkpoint_pos
    if volver_al_inicio:
        checkpoint_sala = 1
        checkpoint_pos = (120, 600)

    # Reaparecer en la sala y punto de control del banco guardado
    sala_actual = checkpoint_sala
    cambiando_sala = False
    alfa_fade = 0.0

    ancho_s, alto_s = obtener_dimensiones_sala(sala_actual)
    camara.fijar_limites(ancho_s, alto_s)

    plataformas, pinchos, enemigos, orbes, portales, monedas, banco_actual = construir_mundo(sala_actual)
    jugador.reiniciar_partida(punto_inicio=checkpoint_pos)
    orbes_recolectados = 0
    total_orbes = len(orbes)
    monedas_recolectadas = 0
    camara.seguir(jugador.rect, suavizado=1.0)
    sistema_particulas.particulas.clear()
    sistema_particulas.estelas_dash.clear()

while ejecutando:
        dt = reloj.tick(FPS) / 1000.0
        dt = min(dt, 0.05)
        teclas = pygame.key.get_pressed()
        pos_mouse = pygame.mouse.get_pos()
        en_game_over = (jugador.vida <= 0)

        # 1. GESTIÓN DE EVENTOS
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False

            # --- EVENTOS EN MENÚ PRINCIPAL ---
            elif estado_juego == "menu":
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    if botones_menu.get("jugar") and botones_menu["jugar"].collidepoint(evento.pos):
                        estado_juego = "jugando"
                        reiniciar_todo(volver_al_inicio=True)
                        audio.reproducir("dash")
                    elif botones_menu.get("controles") and botones_menu["controles"].collidepoint(evento.pos):
                        estado_juego = "controles"
                        audio.reproducir("paso")
                    elif botones_menu.get("salir") and botones_menu["salir"].collidepoint(evento.pos):
                        ejecutando = False

                elif evento.type == pygame.KEYDOWN:
                    if evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                        estado_juego = "jugando"
                        reiniciar_todo(volver_al_inicio=True)
                        audio.reproducir("dash")
                    elif evento.key == pygame.K_c:
                        estado_juego = "controles"
                        audio.reproducir("paso")
                    elif evento.key == pygame.K_ESCAPE:
                        ejecutando = False

            # --- EVENTOS EN PANTALLA DE CONTROLES ---
            elif estado_juego == "controles":
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    if boton_volver_rect and boton_volver_rect.collidepoint(evento.pos):
                        estado_juego = "menu"
                        audio.reproducir("dash")
                elif evento.type == pygame.KEYDOWN:
                    if evento.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                        estado_juego = "menu"
                        audio.reproducir("dash")

            # --- EVENTOS EN JUEGO ---
            elif estado_juego == "jugando":
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    # Clic en el botón de volver a jugar
                    if en_game_over and boton_reintentar_rect and boton_reintentar_rect.collidepoint(evento.pos):
                        reiniciar_todo()

                elif evento.type == pygame.KEYDOWN:
                    # Si está en Game Over, permite reiniciar con ENTER o ESPACIO
                    if en_game_over:
                        if evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                            reiniciar_todo()
                        continue

                    # Pausa o regreso al menú con tecla ESC
                    if evento.key == pygame.K_ESCAPE:
                        estado_juego = "menu"
                        continue

                    # Si el jugador está sentado en el banco, cualquier tecla de acción o movimiento lo levanta
                    if jugador.sentado:
                        if evento.key in (pygame.K_a, pygame.K_d, pygame.K_LEFT, pygame.K_RIGHT,
                                          pygame.K_SPACE, pygame.K_s, pygame.K_DOWN,
                                          pygame.K_q, pygame.K_e, pygame.K_w, pygame.K_UP):
                            jugador.sentado = False
                            if banco_actual:
                                banco_actual.ocupado = False
                            audio.reproducir("dash")
                        continue

                    # Interacción con Banco de Descanso (W o Flecha Arriba al estar cerca)
                    if evento.key in (pygame.K_w, pygame.K_UP) and banco_actual and jugador_cerca_banco and not jugador.sentado:
                        banco_actual.interactuar(jugador, sistema_particulas, audio=audio)
                        checkpoint_sala = sala_actual
                        checkpoint_pos = (banco_actual.rect.centerx - 18, banco_actual.suelo_y - 70)
                        jugador.punto_reaparicion = checkpoint_pos
                        toast_banco_timer = 3.5
                    # Salto y descenso de plataformas
                    elif evento.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                        jugador.intentar_saltar(teclas, sistema_particulas, audio=audio)
                    # Ataque con espada (E) tanto en tierra como en el aire, apuntando arriba con Flecha Arriba / W
                    elif evento.key == pygame.K_e:
                        jugador.intentar_atacar(teclas, sistema_particulas, audio=audio)
                    # Esquiva rápida / Dash (Q)
                    elif evento.key == pygame.K_q:
                        jugador.intentar_dash(sistema_particulas, audio=audio)

                elif evento.type == pygame.KEYUP:
                    if not en_game_over and evento.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                        jugador.cortar_salto()

        # 2. ACTUALIZACIÓN DE ESTADOS Y FÍSICA (Solo si está jugando y sigue vivo)
        if estado_juego == "jugando" and not en_game_over:
            if not cambiando_sala:
                jugador.procesar_entrada(teclas, dt, sistema_particulas)
                jugador.actualizar(dt, plataformas, sistema_particulas, teclas, audio=audio)
            else:
                jugador.vx = 0
                jugador.vy = 0

            # Colisión con pinchos del abismo
            for pincho in pinchos:
                if jugador.rect.colliderect(pincho):
                    jugador.recibir_dano(25, -1 if jugador.mirando_derecha else 1, sistema_particulas, audio=audio)
                    if jugador.vida > 0:
                        jugador.rect.topleft = jugador.punto_reaparicion
                        jugador.vx = 0
                        jugador.vy = 0

            # Caída al vacío fuera del mapa
            _, alto_s = obtener_dimensiones_sala(sala_actual)
            limite_vacio = alto_s + 50
            if jugador.rect.top > limite_vacio:
                jugador.recibir_dano(35, 0, sistema_particulas, audio=audio)
                if jugador.vida > 0:
                    jugador.rect.topleft = jugador.punto_reaparicion
                    jugador.vx = 0
                    jugador.vy = 0

            # Verificación de Umbral / Pared de Cambio de Mapa (Metroidvania door)
            if not cambiando_sala:
                for portal in portales:
                    if jugador.rect.colliderect(portal.rect):
                        cambiando_sala = True
                        info_transicion = portal
                        audio.reproducir("dash")
                        break

            # Actualizar portales
            for portal in portales:
                portal.actualizar(dt)

            # Transición suave entre mapas (Fade In / Fade Out)
            if cambiando_sala and info_transicion:
                alfa_fade += 600 * dt
                if alfa_fade >= 255:
                    # Cambiar al destino
                    sala_actual = info_transicion.destino_mapa
                    ancho_s, alto_s = obtener_dimensiones_sala(sala_actual)
                    camara.fijar_limites(ancho_s, alto_s)
                    plataformas, pinchos, enemigos, orbes, portales, monedas, banco_actual = construir_mundo(sala_actual)
                    jugador.rect.x = info_transicion.spawn_x
                    jugador.rect.y = info_transicion.spawn_y
                    jugador.punto_reaparicion = (info_transicion.spawn_x, info_transicion.spawn_y)
                    jugador.vx = 0
                    jugador.vy = 0
                    jugador.en_suelo = False
                    jugador.sentado = False
                    camara.seguir(jugador.rect, suavizado=1.0)
                    cambiando_sala = False
                    info_transicion = None
            elif alfa_fade > 0:
                alfa_fade = max(0.0, alfa_fade - 500 * dt)

            # Actualización del Banco de Descanso
            if toast_banco_timer > 0:
                toast_banco_timer -= dt

            if banco_actual:
                jugador_cerca_banco = banco_actual.actualizar(dt, jugador)
            else:
                jugador_cerca_banco = False

            # Actualizar enemigos, verificar muerte en pinchos y soltar monedas al eliminarlos
            for ene in enemigos:
                ene.actualizar(dt, jugador, sistema_particulas, plataformas)
                if ene.vivo:
                    for pincho in pinchos:
                        if ene.rect.colliderect(pincho):
                            ene.recibir_dano(ene.vida_max, 0, sistema_particulas)
                            audio.reproducir("golpe")
                            break
                if not ene.vivo and not ene.recompensa_entregada:
                    ene.recompensa_entregada = True
                    cantidad_drop = getattr(ene, "monedas_drop", 5)
                    for _ in range(cantidad_drop):
                        monedas.append(Moneda(ene.rect.centerx, ene.rect.centery, soltada=True))

            # Actualizar monedas soltadas
            for moneda in monedas:
                if moneda.actualizar(dt, jugador, sistema_particulas):
                    monedas_recolectadas += 1
                    audio.reproducir("moneda")

            # Seguimiento de cámara
            camara.seguir(jugador.rect)

            # Actualizar orbes
            for orbe in orbes:
                if orbe.actualizar(dt, jugador, sistema_particulas):
                    orbes_recolectados += 1
                    audio.reproducir("moneda")

        # Actualizar partículas y estelas en juego
        if estado_juego == "jugando":
            sistema_particulas.actualizar(dt)

        # 3. RENDERIZADO
        if estado_juego == "menu":
            tiempo_menu += dt
            botones_menu = dibujar_menu_principal(pantalla, fuente_gran_titulo, fuente_botones, fuente, pos_mouse, tiempo_menu)

        elif estado_juego == "controles":
            tiempo_menu += dt
            dibujar_menu_principal(pantalla, fuente_gran_titulo, fuente_botones, fuente, None, tiempo_menu)
            boton_volver_rect = dibujar_pantalla_controles(pantalla, fuente_titulos, fuente, fuente_media, pos_mouse)

        elif estado_juego == "jugando":
            dibujar_fondo_parallax(pantalla, camara, id_mapa=sala_actual)
            dibujar_plataformas_y_pinchos(pantalla, plataformas, pinchos, camara)

            # Portales de paso entre paredes
            for portal in portales:
                portal.dibujar(pantalla, camara)

            # Banco de descanso
            if banco_actual:
                banco_actual.dibujar(pantalla, camara, fuente=fuente_media, jugador_cerca=jugador_cerca_banco)

            for orbe in orbes:
                orbe.dibujar(pantalla, camara)

            for moneda in monedas:
                moneda.dibujar(pantalla, camara)

            for ene in enemigos:
                ene.dibujar(pantalla, camara)

            sistema_particulas.dibujar(pantalla, camara)
            if not en_game_over:
                jugador.dibujar(pantalla, camara)

            dibujar_hud(pantalla, jugador, monedas_recolectadas, camara, fuente, fuente_titulos)
            # Detectar tecla M para mostrar el mapa completo
            mostrar_mapa = teclas[pygame.K_m]
            if mostrar_mapa:
                dibujar_mapa_completo(pantalla, jugador, camara, visited_rooms)

            # Banner de notificación al descansar en el banco
            if toast_banco_timer > 0:
                alfa_toast = min(255, int(toast_banco_timer * 180))
                surf_toast = pygame.Surface((560, 42), pygame.SRCALPHA)
                surf_toast.fill((15, 20, 35, min(230, alfa_toast)))
                pygame.draw.rect(surf_toast, (80, 200, 160, min(255, alfa_toast)), surf_toast.get_rect(), 2, border_radius=8)
                txt_toast = fuente.render("✦ BANCO DE DESCANSO — VIDA RESTAURADA Y CHECKPOINT GUARDADO ✦", True, (210, 245, 235))
                txt_toast.set_alpha(alfa_toast)
                surf_toast.blit(txt_toast, txt_toast.get_rect(center=(280, 21)))
                pantalla.blit(surf_toast, (ANCHO_PANTALLA // 2 - 280, 75))

            # Cortina de transición entre mapas (Metroidvania room change fade)
            if alfa_fade > 0:
                surf_fade = pygame.Surface((ANCHO_PANTALLA, ALTO_PANTALLA))
                surf_fade.fill((0, 0, 0))
                surf_fade.set_alpha(int(min(255, alfa_fade)))
                pantalla.blit(surf_fade, (0, 0))

            # Pantalla de GAME OVER cuando la vida es <= 0
            if en_game_over:
                boton_reintentar_rect = dibujar_game_over(pantalla, fuente_gameover, fuente_media, pos_mouse)

            # Victoria al explorar 100%
            elif orbes_recolectados == total_orbes:
                txt_win = fuente_victoria.render("¡ZONA EXPLORADA AL 100%!", True, COLOR_ORO)
                rect_win = txt_win.get_rect(center=(ANCHO_PANTALLA // 2, 70))
                pygame.draw.rect(pantalla, (10, 15, 25), rect_win.inflate(30, 14), border_radius=8)
                pygame.draw.rect(pantalla, COLOR_ORO, rect_win.inflate(30, 14), 2, border_radius=8)
                pantalla.blit(txt_win, rect_win)

        pygame.display.flip()

pygame.quit()


# Entry point removed – script runs at top level
