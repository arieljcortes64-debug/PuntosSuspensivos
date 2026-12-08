import pygame
import os
import config as st

SFX_CACHE = {}
LAST_PLAYED = {}
SFX_VOLUME = 0.75
_SFX_CAPTURE_BUFFER = None


def enable_sfx_capture(enabled=True):
    """Activa o desactiva la captura de SFX disparados en el Host para sincronizarlos por LAN."""
    global _SFX_CAPTURE_BUFFER
    _SFX_CAPTURE_BUFFER = [] if enabled else None


def pop_captured_sfx():
    """Devuelve y limpia la lista de claves de SFX capturadas en el último frame."""
    global _SFX_CAPTURE_BUFFER
    if _SFX_CAPTURE_BUFFER is None:
        return []
    events = list(_SFX_CAPTURE_BUFFER)
    _SFX_CAPTURE_BUFFER.clear()
    return events


def init_audio(num_channels=24):
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.set_num_channels(num_channels)
        return True
    except pygame.error:
        return False


def sfx_volume(volume):
    global SFX_VOLUME
    SFX_VOLUME = max(0.0, min(1.0, float(volume)))


def get_sound(key):
    if key in SFX_CACHE:
        return SFX_CACHE[key]
    path = st.SFX.get(key)
    if not path or not os.path.exists(path):
        SFX_CACHE[key] = None
        return None
    try:
        sound = pygame.mixer.Sound(path)
    except pygame.error:
        sound = None
    SFX_CACHE[key] = sound
    return sound


def play_sfx(key, volume_mult=1.0):
    if _SFX_CAPTURE_BUFFER is not None:
        _SFX_CAPTURE_BUFFER.append(key)

    if SFX_VOLUME <= 0.0:
        return
    if not pygame.mixer.get_init():
        if not init_audio():
            return

    cooldown = st.SFX_DELAY.get(key, 0)
    now = pygame.time.get_ticks()
    if cooldown > 0 and (now - LAST_PLAYED.get(key, -cooldown)) < cooldown:
        return

    sound = get_sound(key)
    if sound is None:
        return

    gain = st.SFX_VOLUME.get(key, 1.0)
    sound.set_volume(max(0.0, min(1.0, SFX_VOLUME * gain * volume_mult)))
    sound.play()
    LAST_PLAYED[key] = now
