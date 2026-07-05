"""Render the Mnemosyne architecture diagram as a PNG using Pillow."""
from __future__ import annotations
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1400, 860
BG     = (13, 17, 23)
ACCENT = (88, 166, 255)
GREEN  = (86, 211, 100)
ORANGE = (240, 136, 62)
PURPLE = (188, 140, 255)
RED    = (248, 81, 73)
WHITE  = (201, 209, 217)
DIM    = (80, 90, 100)
DARK2  = (22, 27, 34)

OUT = Path(__file__).parent / "architecture.png"


def _font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf"  if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def box(draw, x1, y1, x2, y2, color, fill=None, width=2):
    draw.rectangle([x1, y1, x2, y2], outline=color, fill=fill or DARK2, width=width)


def label(draw, text, x, y, font, color=WHITE):
    draw.text((x, y), text, font=font, fill=color)


def arrow(draw, x1, y1, x2, y2, color=DIM):
    draw.line([x1, y1, x2, y2], fill=color, width=2)
    # arrowhead (simple)
    if x2 > x1:
        draw.polygon([(x2, y2), (x2-10, y2-5), (x2-10, y2+5)], fill=color)
    elif x2 < x1:
        draw.polygon([(x2, y2), (x2+10, y2-5), (x2+10, y2+5)], fill=color)
    elif y2 > y1:
        draw.polygon([(x2, y2), (x2-5, y2-10), (x2+5, y2-10)], fill=color)
    else:
        draw.polygon([(x2, y2), (x2-5, y2+10), (x2+5, y2+10)], fill=color)


def main():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    f_title  = _font(32, True)
    f_h2     = _font(20, True)
    f_body   = _font(16)
    f_small  = _font(14)
    f_tiny   = _font(12)

    # Title
    draw.text((W//2 - 300, 16), "Mnemosyne — Architecture Diagram", font=f_title, fill=ACCENT)
    draw.rectangle([40, 56, W-40, 58], fill=ACCENT)

    # ── Left: User/Agent ─────────────────────────────────────────────────
    box(draw, 40, 80, 200, 200, PURPLE)
    label(draw, "User /", 75, 105, f_h2, PURPLE)
    label(draw, "Agent", 80, 130, f_h2, PURPLE)

    arrow(draw, 200, 140, 290, 140, PURPLE)  # → Core

    # ── Center top: Core ─────────────────────────────────────────────────
    box(draw, 290, 70, 780, 620, ACCENT, fill=(10, 16, 26))
    label(draw, "Mnemosyne Core", 320, 80, f_h2, ACCENT)
    label(draw, "FastAPI  +  LangGraph State Machine", 320, 108, f_small, DIM)
    draw.rectangle([290, 130, 780, 132], fill=ACCENT)

    # Write path
    box(draw, 310, 145, 530, 290, GREEN, fill=(10, 22, 14))
    label(draw, "WRITE PATH", 325, 155, _font(14, True), GREEN)
    for i, s in enumerate(["ingest turn", "Qwen score_salience()", "embed text-embedding-v3", "store episodic"]):
        label(draw, f"  {i+1}. {s}", 320, 178 + i*26, f_small, WHITE)

    # Read path
    box(draw, 545, 145, 765, 290, ACCENT, fill=(10, 16, 30))
    label(draw, "RECALL PATH", 560, 155, _font(14, True), ACCENT)
    for i, s in enumerate(["embed query", "cosine × retention × salience", "Qwen rerank top-15", "pack into token budget"]):
        label(draw, f"  {i+1}. {s}", 552, 178 + i*26, f_small, WHITE)

    # Consolidation
    box(draw, 310, 310, 530, 430, PURPLE, fill=(20, 14, 30))
    label(draw, "SLEEP (Consolidation)", 318, 318, _font(13, True), PURPLE)
    for i, s in enumerate(["cluster episodes", "Qwen distill → semantic facts", "QwQ resolve contradictions"]):
        label(draw, f"  • {s}", 318, 338 + i*26, f_small, WHITE)

    # Forgetting
    box(draw, 545, 310, 765, 430, RED, fill=(25, 10, 10))
    label(draw, "FORGETTING ENGINE", 552, 318, _font(13, True), RED)
    label(draw, "  retention = exp(-t/S·sal·acc)", 552, 340, f_small, WHITE)
    label(draw, "  ACTIVE → SOFT_DELETED →", 552, 363, f_small, ORANGE)
    label(draw, "  ARCHIVED → PRUNED", 552, 386, f_small, RED)

    # Memory tiers
    box(draw, 310, 450, 765, 610, DIM, fill=(15, 18, 22))
    label(draw, "MEMORY TIERS", 318, 458, _font(14, True), WHITE)
    tiers = [
        ("Working",  "raw recent turns · TTL",              PURPLE),
        ("Episodic", "events + embeddings + Ebbinghaus",     ACCENT),
        ("Semantic", "Qwen-distilled facts · persistent",    GREEN),
        ("Archived", "low-retention · soft-pruned",          DIM),
    ]
    for i, (name, desc, color) in enumerate(tiers):
        tx = 320 + (i % 2) * 230
        ty = 480 + (i // 2) * 60
        draw.rectangle([tx, ty, tx+220, ty+50], outline=color, width=1, fill=(10,12,16))
        label(draw, name, tx+8, ty+5, _font(14, True), color)
        label(draw, desc, tx+8, ty+26, f_tiny, WHITE)

    # ── Right: Qwen Cloud ────────────────────────────────────────────────
    box(draw, 830, 70, 1150, 400, ORANGE, fill=(20, 12, 4))
    label(draw, "Qwen Cloud", 865, 80, f_h2, ORANGE)
    label(draw, "(DashScope / Model Studio)", 865, 106, f_small, DIM)
    draw.rectangle([830, 128, 1150, 130], fill=ORANGE)
    models = [
        ("qwen-turbo",         "salience scoring",      ORANGE),
        ("qwen-plus",          "consolidation + rerank", GREEN),
        ("text-embedding-v3",  "semantic embeddings",   ACCENT),
        ("qwq-32b",            "contradiction reasoning",PURPLE),
        ("qwen-long",          "long-context baseline", DIM),
    ]
    my = 140
    for model, role, color in models:
        draw.rectangle([845, my, 855, my+16], fill=color)
        label(draw, model, 865, my, _font(15, True), color)
        label(draw, role,  865, my+18, f_small, WHITE)
        my += 50

    # ── Right: Alibaba Cloud infra ───────────────────────────────────────
    box(draw, 830, 430, 1150, 700, ACCENT, fill=(6, 14, 24))
    label(draw, "Alibaba Cloud", 865, 440, f_h2, ACCENT)
    label(draw, "(Infrastructure)", 865, 466, f_small, DIM)
    draw.rectangle([830, 488, 1150, 490], fill=ACCENT)
    infra = [
        ("Function Compute", "Serverless FastAPI host",   GREEN),
        ("Tair (Redis)",     "Vector search + buffer",    PURPLE),
        ("ApsaraDB RDS",     "Episodic event store",      ORANGE),
        ("OSS (optional)",   "Multimodal image memories", DIM),
    ]
    iy = 500
    for svc, desc, color in infra:
        label(draw, svc,  865, iy, _font(15, True), color)
        label(draw, desc, 865, iy+18, f_small, WHITE)
        iy += 50

    # ── Arrows core ↔ cloud ──────────────────────────────────────────────
    arrow(draw, 780, 200, 830, 200, ORANGE)
    arrow(draw, 780, 360, 830, 530, ACCENT)
    label(draw, "API calls", 784, 185, f_tiny, DIM)
    label(draw, "Persist",   784, 520, f_tiny, DIM)

    # ── Bottom: API surface ──────────────────────────────────────────────
    box(draw, 40, 640, 800, 820, DIM, fill=(15, 16, 18))
    label(draw, "REST API  (FastAPI)", 55, 650, f_h2, WHITE)
    endpoints = [
        ("POST /remember",      "store + embed + salience score",   GREEN),
        ("POST /recall",        "budget-bounded hybrid retrieval",   ACCENT),
        ("POST /consolidate",   "sleep-phase Qwen distillation",     PURPLE),
        ("POST /forget",        "Ebbinghaus decay pass",             RED),
        ("GET  /memory/inspect","browse episodic / semantic store",  ORANGE),
        ("GET  /stats",         "store statistics",                  DIM),
    ]
    ex = 55
    ey = 680
    for ep, desc, color in endpoints:
        label(draw, ep,   ex, ey, _font(14, True), color)
        label(draw, desc, ex + 260, ey, f_small, WHITE)
        ey += 24

    # ── Bottom right: tests + mock ────────────────────────────────────────
    box(draw, 830, 720, 1350, 820, GREEN, fill=(10, 20, 10))
    label(draw, "24/24 pytest tests pass  ·  Full offline mock mode  ·  Reproducible benchmark",
          845, 758, f_body, GREEN)

    img.save(str(OUT), quality=95)
    print(f"Architecture diagram saved: {OUT}")


if __name__ == "__main__":
    main()
