"""Genera el ícono de la aplicación (.png, .ico y .icns en macOS) a partir de los sprites del tanque."""

import os
import shutil
import struct
import subprocess
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame


def build_base_icon(out_png: str, size: int = 512) -> None:
    pygame.init()
    pygame.display.set_mode((1, 1))

    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    margin = int(size * 0.04)
    radius = int(size * 0.22)
    rect = pygame.Rect(margin, margin, size - 2 * margin, size - 2 * margin)

    # Fondo azul táctico + borde dorado estilo Puntos Suspensivos
    pygame.draw.rect(surf, (18, 26, 44, 255), rect, border_radius=radius)
    pygame.draw.rect(surf, (245, 184, 46, 255), rect, width=int(size * 0.032), border_radius=radius)

    body_path = os.path.join("Source", "Sprites", "Player", "tank_body_1.png")
    turret_path = os.path.join("Source", "Sprites", "Player", "tank_turret_1.png")

    if os.path.exists(body_path) and os.path.exists(turret_path):
        raw_body = pygame.image.load(body_path).convert_alpha()
        body_crop = raw_body.subsurface(raw_body.get_bounding_rect()).copy()
        bw = int(size * 0.44)
        bh = max(1, int(body_crop.get_height() * (bw / body_crop.get_width())))
        body = pygame.transform.smoothscale(body_crop, (bw, bh))

        raw_turret = pygame.image.load(turret_path).convert_alpha()
        tw = int(size * 0.68)
        th = max(1, int(raw_turret.get_height() * (tw / raw_turret.get_width())))
        turret = pygame.transform.smoothscale(raw_turret, (tw, th))

        tank = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        tank.blit(body, body.get_rect(center=center))
        pivot_dy = int(th * 0.035)
        tank.blit(turret, turret.get_rect(center=(center[0], center[1] - pivot_dy)))

        rotated = pygame.transform.rotozoom(tank, -35, 1.0)
        surf.blit(rotated, rotated.get_rect(center=center))

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    pygame.image.save(surf, out_png)
    pygame.quit()


def write_windows_ico(src_png: str, out_ico: str) -> None:
    """Empaqueta una imagen PNG de 256x256 dentro de un archivo .ico válido sin dependencias externas."""
    pygame.init()
    pygame.display.set_mode((1, 1))
    img = pygame.image.load(src_png).convert_alpha()
    img256 = pygame.transform.smoothscale(img, (256, 256))
    tmp_png = out_ico + ".256.png"
    pygame.image.save(img256, tmp_png)
    pygame.quit()

    with open(tmp_png, "rb") as f:
        png_data = f.read()
    os.remove(tmp_png)

    # Cabecera ICONDIR (6 bytes) + ICONDIRENTRY (16 bytes) + datos PNG
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png_data), 22)
    with open(out_ico, "wb") as f:
        f.write(header + entry + png_data)


def write_macos_icns(src_png: str, out_icns: str) -> None:
    iconset = out_icns.replace(".icns", ".iconset")
    if os.path.exists(iconset):
        shutil.rmtree(iconset)
    os.makedirs(iconset, exist_ok=True)

    sizes = [
        (16, "icon_16x16.png"),
        (32, "icon_16x16@2x.png"),
        (32, "icon_32x32.png"),
        (64, "icon_32x32@2x.png"),
        (128, "icon_128x128.png"),
        (256, "icon_128x128@2x.png"),
        (256, "icon_256x256.png"),
        (512, "icon_256x256@2x.png"),
        (512, "icon_512x512.png"),
    ]
    for px, fname in sizes:
        subprocess.run(
            ["sips", "-z", str(px), str(px), src_png, "--out", os.path.join(iconset, fname)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    subprocess.run(
        ["iconutil", "-c", "icns", iconset, "-o", out_icns],
        check=True,
    )
    shutil.rmtree(iconset, ignore_errors=True)


def main() -> None:
    os.makedirs("build", exist_ok=True)
    png_path = os.path.join("build", "icon.png")
    ico_path = os.path.join("build", "icon.ico")
    icns_path = os.path.join("build", "icon.icns")

    build_base_icon(png_path, size=512)
    write_windows_ico(png_path, ico_path)
    if sys.platform == "darwin" and shutil.which("iconutil") and shutil.which("sips"):
        write_macos_icns(png_path, icns_path)
    print("Íconos generados en build/")


if __name__ == "__main__":
    main()
