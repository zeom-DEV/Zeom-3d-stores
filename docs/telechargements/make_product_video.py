#!/usr/bin/env python3
"""Vidéo produit à partir d'une scène Saql — ajout IA Box / zeom-DEV.

Base d'origine : Saql, par Pythonation (Python Arabic Community),
dépôt https://github.com/Pythonation/saql-3d-stores — licence MIT.
Ce script est un ajout de notre fork : il rend la scène 3D image par image
avec le moteur natif Saql (engine/render.cpp), compose fond, halo et textes
avec Pillow, puis assemble le MP4 avec ffmpeg. Aucune image générée par IA,
aucun crédit vidéo consommé.

Usage :
    python make_product_video.py --config config.example.json
    python make_product_video.py --format horizontal --duration 6 --fps 24
    python make_product_video.py --help

Prérequis : Python 3.10+, Pillow, ffmpeg dans le PATH, compilateur C++17
(g++, clang++, MSVC cl ou zig) pour compiler engine/render.cpp une fois.
La scène est lue dans generated/scene.js (produite par build.py du dépôt
Saql) ; si elle est absente et que product.cpp existe, elle est régénérée.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
from array import array
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:
    raise SystemExit("Pillow manquant. Installez : pip install -r requirements.txt")

HERE = Path(__file__).resolve().parent
REPO = HERE.parent  # racine du fork (engine/, product.cpp, generated/ y vivent)

FORMATS = {
    "vertical": (1080, 1920),
    "horizontal": (1920, 1080),
    "carre": (1080, 1080),
}

DEFAULT_CONFIG = {
    "brand": "FENOUSS",
    "title": "FENOUSS",
    "subtitles": [
        {"until": 0.20, "text": "Produit 3D — tournez-le dans tous les sens"},
        {"until": 0.45, "text": "La pièce mobile se soulève"},
        {"until": 0.65, "text": "Deux palettes de couleur"},
        {"until": 1.01, "text": "Boutique 3D par le code — zéro image générée"},
    ],
    "footer": "360°  ·  rendu par le code",
    "animated_part": None,          # id de la pièce qui bouge (travel), ex. "shade"
    "color_part": None,             # id de la pièce qui change de couleur
    "color_from": "#E9DCC0",
    "color_to": "#1E4D3B",
    "bg_from": "#171512",
    "bg_to": "#10261D",
    "accent": "#D4AF37",
    "text_color": "#F5EFE2",
    "distance": 4.4,
}

# ---------------------------------------------------------------- compilation

def find_compiler() -> str:
    cxx = os.getenv("CXX") or next(
        (shutil.which(k) for k in ("c++", "g++", "clang++", "cl", "zig")
         if shutil.which(k)), None)
    if not cxx:
        raise SystemExit(
            "Compilateur C++17 introuvable (g++, clang++, cl ou zig). "
            "Installez-en un ou définissez la variable CXX. Aucun rendu promis.")
    return cxx


def compile_cpp(cxx: str, source: Path, out_exe: Path, include: Path) -> Path:
    out_exe.parent.mkdir(parents=True, exist_ok=True)
    compiler = Path(cxx).stem.lower()
    if compiler == "cl":
        args = ["/nologo", "/std:c++17", "/EHsc", "/O2",
                "/I" + str(include), str(source), "/Fe:" + str(out_exe)]
    else:
        args = (["c++"] if compiler == "zig" else []) + [
            "-std=c++17", "-O2", "-I", str(include), str(source),
            "-o", str(out_exe)]
    print(f"Compilation de {source.name} avec {Path(cxx).name} …")
    subprocess.run([cxx, *args], check=True)
    return out_exe


def ensure_renderer(repo: Path) -> Path:
    exe = repo / ".cache" / ("render.exe" if os.name == "nt" else "render")
    source = repo / "engine" / "render.cpp"
    if not source.exists():
        raise SystemExit(f"Moteur introuvable : {source}. "
                         "Lancez le script depuis le fork Saql complet.")
    if not exe.exists() or exe.stat().st_mtime < source.stat().st_mtime:
        compile_cpp(find_compiler(), source, exe, repo)
    return exe


def ensure_scene(repo: Path) -> dict:
    scene_js = repo / "generated" / "scene.js"
    if not scene_js.exists():
        product = repo / "product.cpp"
        if not product.exists():
            raise SystemExit(
                "Ni generated/scene.js ni product.cpp : lancez d'abord "
                "python build.py dans le dépôt Saql.")
        exe = repo / ".cache" / ("product.exe" if os.name == "nt" else "product")
        compile_cpp(find_compiler(), product, exe, repo)
        data = json.loads(subprocess.check_output([str(exe)]))
        scene_js.parent.mkdir(parents=True, exist_ok=True)
        scene_js.write_text("window.SAQL_SCENE=" +
                            json.dumps(data, separators=(",", ":")) + ";\n",
                            encoding="utf-8")
        print(f"Scène régénérée depuis product.cpp : {scene_js}")
    raw = scene_js.read_text(encoding="utf-8")
    return json.loads(raw.split("=", 1)[1].rstrip(";\n "))


# ------------------------------------------------------------------- polices

FONT_CANDIDATES = {
    "serif": [
        "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/timesbd.ttf",
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/Library/Fonts/Georgia Bold.ttf",
    ],
    "sans": [
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
    ],
}


def load_font(kind: str, size: int, custom: str | None = None):
    for path in ([custom] if custom else []) + FONT_CANDIDATES[kind]:
        if path and Path(path).exists():
            return ImageFont.truetype(path, size)
    try:  # Pillow récent : police embarquée redimensionnable
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


# -------------------------------------------------------------------- rendu

def hex_color(value: str) -> tuple[int, int, int]:
    v = value.lstrip("#")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Renderer:
    """Prépare les tampons binaires des pièces et appelle le moteur Saql."""

    def __init__(self, scene: dict, exe: Path, distance: float):
        self.exe = exe
        self.distance = distance
        self.parts = []
        for p in scene["parts"]:
            n = len(p["vertices"]) // 6
            detail = p.get("detail")
            if detail is not None:
                det = array("f", (v for i in range(0, len(detail), 4)
                                  for v in (detail[i] / 255.,
                                            detail[i + 1] / 180.))).tobytes()
            else:
                det = struct.pack("<ff", 1, 1) * n
            self.parts.append((p, n, array("f", p["vertices"]).tobytes(), det,
                               array("I", p["indices"]).tobytes()))

    def render(self, w, h, yaw, pitch, progress, colors) -> Image.Image:
        buf = bytearray(struct.pack("<IIIfff", w, h, len(self.parts),
                                    yaw, pitch, self.distance))
        for p, n, verts, det, idx in self.parts:
            c = colors.get(p["id"], p["color"])
            buf.extend(struct.pack("<III13f", n, len(p["indices"]), c,
                                   p["rough"], p["metal"], *p["pivot"],
                                   *p["travel"], *p["axis"], p["angle"],
                                   progress))
            buf.extend(verts)
            buf.extend(det)
            buf.extend(idx)
        rgba = subprocess.run([str(self.exe)], input=bytes(buf),
                              stdout=subprocess.PIPE, check=True).stdout
        if len(rgba) != w * h * 4:
            raise RuntimeError(f"Rendu incomplet : {len(rgba)} octets, "
                               f"{w * h * 4} attendus")
        return Image.frombytes("RGBA", (w, h), rgba)


# -------------------------------------------------------------------- frames

class Job:
    """Tout ce qu'un processus worker doit connaître (picklable)."""

    def __init__(self, cfg, width, height, fps, duration, repo):
        self.cfg = cfg
        self.w, self.h, self.fps, self.dur = width, height, fps, duration
        self.repo = str(repo)
        self._renderer = None

    def renderer(self) -> Renderer:
        if self._renderer is None:
            repo = Path(self.repo)
            self._renderer = Renderer(ensure_scene(repo),
                                      ensure_renderer(repo),
                                      float(self.cfg["distance"]))
        return self._renderer


JOB: Job | None = None


def init_worker(job: Job):
    global JOB
    JOB = job


def make_frame(i: int) -> bytes:
    job = JOB
    cfg, W, H, FPS, DUR = job.cfg, job.w, job.h, job.fps, job.dur
    t = i / FPS
    frac = t / DUR if DUR else 0
    vertical = H >= W
    unit = min(W, H) / 1080.0  # échelle typographique

    yaw = 0.35 + 2 * math.pi * smooth(frac * 1.04)
    pitch = 0.14 + 0.20 * math.sin(frac * 2 * math.pi)
    lift = smooth((frac - 0.20) / 0.175) - 0.65 * smooth((frac - 0.80) / 0.15)
    pal = smooth((frac - 0.45) / 0.175)

    colors = {}
    if cfg.get("color_part"):
        c = lerp_color(hex_color(cfg["color_from"]),
                       hex_color(cfg["color_to"]), pal)
        colors[cfg["color_part"]] = (c[0] << 16) | (c[1] << 8) | c[2]

    bg = lerp_color(hex_color(cfg["bg_from"]), hex_color(cfg["bg_to"]), pal)
    accent = hex_color(cfg["accent"])
    text_col = hex_color(cfg["text_color"])
    img = Image.new("RGB", (W, H), bg)

    # Halo radial derrière le produit
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    cx, cy = W / 2, H * (0.44 if vertical else 0.52)
    r = min(W, H) * 0.52
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(max(8, int(160 * unit))))
    img = Image.composite(
        Image.new("RGB", (W, H), lerp_color(bg, accent, 0.55)), img, glow)
    d = ImageDraw.Draw(img, "RGBA")

    # Mot géant en contour derrière le produit
    f_giant = load_font("serif", max(24, int(205 * unit)), cfg.get("font_serif"))
    d.text((cx, cy), cfg["brand"], font=f_giant, anchor="mm",
           stroke_width=max(1, int(2 * unit)), stroke_fill=accent + (110,),
           fill=bg + (255,))

    # Produit 3D rendu par le moteur Saql
    side = int(min(W, H) * (0.89 if vertical else 0.70))
    prod = job.renderer().render(side, side, yaw, pitch,
                                 lift if cfg.get("animated_part") else 0.0,
                                 colors)
    img.paste(prod, (int(cx - side / 2), int(cy - side / 2)), prod)
    d = ImageDraw.Draw(img, "RGBA")

    # Titre, filet, sous-titre temporel, pied de page
    f_title = load_font("serif", max(20, int(92 * unit)), cfg.get("font_serif"))
    f_sub = load_font("sans", max(14, int(44 * unit)), cfg.get("font_sans"))
    f_small = load_font("sans", max(12, int(36 * unit)), cfg.get("font_sans"))
    title_y = H * (0.078 if vertical else 0.10)
    d.text((W / 2, title_y), cfg["title"], font=f_title, anchor="mm",
           fill=text_col)
    line_w = 120 * unit
    line_y = title_y + 62 * unit
    d.line([W / 2 - line_w, line_y, W / 2 + line_w, line_y],
           fill=accent, width=max(2, int(4 * unit)))

    sub = ""
    for entry in cfg.get("subtitles", []):
        if frac < float(entry["until"]):
            sub = entry["text"]
            break
    sub_y = H * (0.78 if vertical else 0.86)
    if sub:
        d.text((W / 2, sub_y), sub, font=f_sub, anchor="mm", fill=accent)
    if cfg.get("footer"):
        d.text((W / 2, sub_y + 78 * unit), cfg["footer"], font=f_small,
               anchor="mm", fill=text_col + (200,))

    # Barre de progression
    d.rectangle([0, H - max(4, int(10 * unit)),
                 W * (i + 1) / max(1, round(FPS * DUR)), H], fill=accent)

    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


# ---------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Vidéo produit depuis une scène Saql (fork IA Box).")
    ap.add_argument("--config", type=Path, default=HERE / "config.example.json",
                    help="Fichier JSON de réglages (textes, couleurs, pièces)")
    ap.add_argument("--repo", type=Path, default=REPO,
                    help="Racine du fork Saql (engine/, product.cpp, generated/)")
    ap.add_argument("--format", choices=FORMATS, default="vertical")
    ap.add_argument("--width", type=int, help="Largeur (remplace --format)")
    ap.add_argument("--height", type=int, help="Hauteur (remplace --format)")
    ap.add_argument("--duration", type=float, default=8.0, help="Secondes")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1),
                    help="Processus de rendu en parallèle")
    ap.add_argument("--output", type=Path, default=Path("video-produit.mp4"))
    args = ap.parse_args()

    cfg = dict(DEFAULT_CONFIG)
    if args.config and args.config.exists():
        cfg.update(json.loads(args.config.read_text(encoding="utf-8")))
    elif args.config and args.config.name != "config.example.json":
        raise SystemExit(f"Configuration introuvable : {args.config}")

    width, height = FORMATS[args.format]
    width = args.width or width
    height = args.height or height
    if width % 2 or height % 2:
        raise SystemExit("Largeur et hauteur doivent être paires (H.264).")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg introuvable dans le PATH. "
                         "Installez-le : https://ffmpeg.org/download.html")

    repo = args.repo.resolve()
    ensure_renderer(repo)   # compile le moteur si besoin, avant les workers
    ensure_scene(repo)      # régénère la scène si besoin
    job = Job(cfg, width, height, args.fps, args.duration, repo)
    total = max(1, round(args.fps * args.duration))
    print(f"{total} images, {width}x{height}, {args.fps} i/s, "
          f"{args.duration:g} s, {args.jobs} processus")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-vcodec", "png",
         "-r", str(args.fps), "-i", "-", "-an", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
         "-movflags", "+faststart", str(args.output)],
        stdin=subprocess.PIPE)
    t0 = time.time()
    try:
        if args.jobs > 1:
            from multiprocessing import Pool
            with Pool(args.jobs, initializer=init_worker, initargs=(job,)) as pool:
                for done, png in enumerate(
                        pool.imap(make_frame, range(total), chunksize=1), 1):
                    ffmpeg.stdin.write(png)
                    if done % args.fps == 0 or done == total:
                        print(f"  {done}/{total} images, "
                              f"{time.time() - t0:.1f} s", flush=True)
        else:
            init_worker(job)
            for i in range(total):
                ffmpeg.stdin.write(make_frame(i))
    finally:
        if ffmpeg.stdin:
            ffmpeg.stdin.close()
    if ffmpeg.wait() != 0:
        raise SystemExit("Échec de l'assemblage ffmpeg.")
    print(f"Terminé en {time.time() - t0:.1f} s : {args.output} "
          f"({args.output.stat().st_size} octets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
