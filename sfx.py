import pygame
import os
import config as st

SFX_CACHE = {}
LAST_PLAYED = {}
SFX_VOLUME = 0.75


def init_audio(num_channels=24):
    if not pygame.mixer.get_init():
        pygame.mixer.init()
    pygame.mixer.set_num_channels(num_channels)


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
    if SFX_VOLUME <= 0.0:
        return
    if not pygame.mixer.get_init():
        init_audio()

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
