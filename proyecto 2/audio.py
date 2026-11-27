"""
Módulo de Sonido y Efectos de Audio Sintetizados en Tiempo Real.
Genera efectos sonoros realistas (pasos en piedra, ráfaga de dash, corte de acero e impactos)
sin requerir archivos .wav o .mp3 externos.
"""

import math
import random
import pygame


class GestorAudio:
    def __init__(self):
        self.disponible = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            self.disponible = True
            self.pasos = [
                self._generar_paso(0.92),
                self._generar_paso(1.00),
                self._generar_paso(1.08),
            ]
            self.sonidos = {
                "dash": self._generar_dash(),
                "ataque": self._generar_ataque(),
                "golpe": self._generar_golpe(),
                "herido": self._generar_herido(),
                "moneda": self._generar_moneda(),
            }
        except Exception as e:
            print(f"Aviso: Audio no disponible ({e}), el juego continuará sin sonido.")

    def reproducir(self, nombre):
        if not self.disponible:
            return
        try:
            if nombre == "paso":
                random.choice(self.pasos).play()
            elif nombre in self.sonidos and self.sonidos[nombre]:
                self.sonidos[nombre].play()
        except Exception:
            pass

    def _crear_sound(self, muestras):
        bytes_data = bytearray()
        for s in muestras:
            val = int(max(-32767, min(32767, s)))
            bytes_data.extend(val.to_bytes(2, byteorder="little", signed=True))
            bytes_data.extend(val.to_bytes(2, byteorder="little", signed=True))  # Estéreo
        return pygame.mixer.Sound(buffer=bytes(bytes_data))

    def _generar_paso(self, tono=1.0):
        """Sonido realista de pisada sobre piedra/grava con golpe sordo y fricción breve."""
        sr = 22050
        dur = 0.068
        num_muestras = int(sr * dur)
        muestras = []
        filtro = 0.0
        fase = 0.0
        freq_thud = 88.0 * tono
        for i in range(num_muestras):
            t = i / sr
            prog = i / num_muestras
            # Envolvente rápida de pisada
            env = (min(1.0, prog / 0.08)) * math.exp(-t * 52.0)
            # Ruido suavizado (fricción de suela sobre piedra)
            ruido_crudo = random.uniform(-1.0, 1.0)
            filtro = filtro * 0.62 + ruido_crudo * 0.38
            # Peso sordo del talón
            fase += 2 * math.pi * freq_thud / sr
            thud = math.sin(fase) * math.exp(-t * 70.0)
            muestra = (filtro * 0.65 + thud * 0.55) * env * 11500
            muestras.append(muestra)
        return self._crear_sound(muestras)

    def _generar_dash(self):
        """Ráfaga de viento / aire al desplazarse rápido."""
        sr = 22050
        dur = 0.18
        num_muestras = int(sr * dur)
        muestras = []
        filtro = 0.0
        for i in range(num_muestras):
            prog = i / num_muestras
            amp = math.sin(prog * math.pi) * 9000
            ruido = random.uniform(-1.0, 1.0)
            filtro = filtro * 0.45 + ruido * 0.55
            muestras.append(filtro * amp)
        return self._crear_sound(muestras)

    def _generar_ataque(self):
        """Corte realista de hoja de acero cortando el aire (sin barridos caricaturescos)."""
        sr = 22050
        dur = 0.11
        num_muestras = int(sr * dur)
        muestras = []
        prev = 0.0
        for i in range(num_muestras):
            t = i / sr
            prog = i / num_muestras
            env = math.sin(min(1.0, prog * 3.0) * math.pi * 0.5) * math.exp(-t * 28.0)
            ruido = random.uniform(-1.0, 1.0)
            # Filtro pasa-altos suave para simular filo en el aire
            aire = ruido - prev * 0.55
            prev = ruido
            muestras.append(aire * env * 11000)
        return self._crear_sound(muestras)

    def _generar_golpe(self):
        """Impacto seco y realista."""
        sr = 22050
        dur = 0.09
        num_muestras = int(sr * dur)
        muestras = []
        fase = 0.0
        filtro = 0.0
        for i in range(num_muestras):
            t = i / sr
            env = math.exp(-t * 42.0)
            fase += 2 * math.pi * 105.0 / sr
            filtro = filtro * 0.5 + random.uniform(-1.0, 1.0) * 0.5
            muestras.append((math.sin(fase) * 0.7 + filtro * 0.5) * env * 14500)
        return self._crear_sound(muestras)

    def _generar_herido(self):
        """Impacto grave sordo al recibir daño."""
        sr = 22050
        dur = 0.14
        num_muestras = int(sr * dur)
        muestras = []
        fase = 0.0
        filtro = 0.0
        for i in range(num_muestras):
            t = i / sr
            env = math.exp(-t * 28.0)
            fase += 2 * math.pi * 78.0 / sr
            filtro = filtro * 0.65 + random.uniform(-1.0, 1.0) * 0.35
            muestras.append((math.sin(fase) * 0.75 + filtro * 0.4) * env * 15000)
        return self._crear_sound(muestras)

    def _generar_moneda(self):
        """Sonido sutil y seco de metal al recoger una moneda."""
        sr = 22050
        dur = 0.06
        num_muestras = int(sr * dur)
        muestras = []
        f1 = 0.0
        f2 = 0.0
        for i in range(num_muestras):
            t = i / sr
            env = math.exp(-t * 58.0)
            f1 += 2 * math.pi * 1850.0 / sr
            f2 += 2 * math.pi * 2780.0 / sr
            muestras.append((math.sin(f1) * 0.5 + math.sin(f2) * 0.3) * env * 6500)
        return self._crear_sound(muestras)

