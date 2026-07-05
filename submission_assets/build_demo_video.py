"""Build the Mnemosyne demo video.

Pipeline:
  1. edge-tts  → voiceover.mp3
  2. Pillow    → slide frames (1280x720, 24fps)
  3. ffmpeg    → raw_visuals.mp4
  4. ffmpeg    → Mnemosyne_Demo.mp4  (video + audio muxed)

Run from project root:
  python submission_assets/build_demo_video.py
"""
from __future__ import annotations
import sys
import re
import os
import asyncio
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FFMPEG = "ffmpeg"

ROOT = Path(__file__).parent.parent
OUT_DIR = ROOT / "submission_assets"
OUT_DIR.mkdir(exist_ok=True)

W, H = 1280, 720
FPS = 24
FADE_FRAMES = int(0.8 * FPS)

# ── Colours ──────────────────────────────────────────────────────────────────
BG       = (13, 17, 23)       # GitHub dark
ACCENT   = (88, 166, 255)     # blue
GREEN    = (86, 211, 100)
ORANGE   = (240, 136, 62)
WHITE    = (201, 209, 217)
DIM      = (139, 148, 158)
PURPLE   = (188, 140, 255)
RED      = (248, 81, 73)

# ── Fonts ────────────────────────────────────────────────────────────────────
def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    if bold:
        candidates = [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ] + candidates
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _text_center(draw, text, y, font, color=WHITE, x=None):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = x if x is not None else (W - tw) // 2
    draw.text((x, y), text, font=font, fill=color)


def _wrap(text: str, font, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    dummy_img = Image.new("RGB", (1, 1))
    dummy_draw = ImageDraw.Draw(dummy_img)
    for word in words:
        test = (current + " " + word).strip()
        bb = dummy_draw.textbbox((0, 0), test, font=font)
        if bb[2] - bb[0] > max_w and current:
            lines.append(current)
            current = word
        else:
            current = test
    if current:
        lines.append(current)
    return lines


# ── Slide builders ───────────────────────────────────────────────────────────

def slide_intro(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_big  = _font(72, bold=True)
    f_sub  = _font(32)
    f_tag  = _font(22)
    alpha = min(1.0, t * 2)
    draw.text((W//2 - 320, H//2 - 120), "Mnemosyne", font=f_big, fill=ACCENT)
    draw.text((W//2 - 290, H//2 + 0),  "Cognitive Memory Fabric", font=f_sub, fill=WHITE)
    draw.text((W//2 - 200, H//2 + 60), "for Qwen Agents", font=f_sub, fill=PURPLE)
    draw.text((W//2 - 260, H//2 + 130), "Global AI Hackathon · Qwen Cloud · Track 1: MemoryAgent", font=f_tag, fill=DIM)
    # decorative bar
    draw.rectangle([120, H//2 - 20, 120 + int(1040 * min(1.0, t * 1.5)), H//2 - 17], fill=ACCENT)
    return img


def slide_problem(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _font(44, bold=True)
    f_body  = _font(26)
    f_small = _font(22)
    draw.text((80, 60), "The Problem", font=f_title, fill=ORANGE)
    draw.rectangle([80, 118, 1200, 120], fill=ORANGE)
    items = [
        ("❌", "Agents forget everything between sessions"),
        ("💸", "Naive full-context: expensive + degrades with noise"),
        ("🔇", "Irrelevant history drowns out important facts"),
        ("⚡", "No principled way to decide what to keep vs. forget"),
    ]
    y = 160
    for icon, text in items[:max(1, int(t * 5))]:
        draw.text((80, y), icon + "  " + text, font=f_body, fill=WHITE)
        y += 60
    if t > 0.8:
        draw.text((80, y + 20), "→  Mnemosyne solves this with biologically-inspired tiered memory", font=f_small, fill=GREEN)
    return img


def slide_architecture(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _font(38, bold=True)
    f_tier  = _font(22, bold=True)
    f_desc  = _font(18)
    draw.text((80, 40), "Architecture — Four Memory Tiers", font=f_title, fill=ACCENT)
    draw.rectangle([80, 90, 1200, 92], fill=ACCENT)

    tiers = [
        ("WORKING", "Raw recent turns · Short TTL", PURPLE),
        ("EPISODIC", "Events + Qwen embeddings + Ebbinghaus decay", ACCENT),
        ("SEMANTIC", "Qwen-distilled facts · Persistent until superseded", GREEN),
        ("ARCHIVED", "Low-retention memories · Soft-pruned", DIM),
    ]
    y = 120
    for i, (name, desc, color) in enumerate(tiers):
        if i >= max(1, int(t * 5)):
            break
        draw.rectangle([80, y, 380, y+70], outline=color, width=2)
        draw.text((100, y+10), name, font=f_tier, fill=color)
        draw.text((100, y+38), desc, font=f_desc, fill=WHITE)
        if i < 3:
            draw.text((390, y+25), "↓", font=_font(28), fill=DIM)
        y += 100

    if t > 0.7:
        draw.rectangle([500, 120, 1190, 490], outline=DIM, width=1)
        draw.text((520, 130), "Qwen Cloud (DashScope)", font=_font(20, True), fill=ACCENT)
        models = [
            ("qwen-turbo", "salience scoring"),
            ("qwen-plus", "consolidation + rerank"),
            ("text-embedding-v3", "semantic embeddings"),
            ("qwq-32b", "contradiction reasoning"),
        ]
        my = 170
        for model, role in models:
            draw.text((520, my), f"  {model}", font=_font(18, True), fill=GREEN)
            draw.text((780, my), f"→ {role}", font=_font(18), fill=WHITE)
            my += 36
        draw.rectangle([500, 500, 1190, 700], outline=DIM, width=1)
        draw.text((520, 510), "Alibaba Cloud", font=_font(20, True), fill=ORANGE)
        infra = ["DashScope  ·  Function Compute  ·  Tair (Redis)  ·  ApsaraDB RDS"]
        draw.text((520, 545), infra[0], font=_font(18), fill=WHITE)
    return img


def slide_forgetting(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _font(38, bold=True)
    f_body  = _font(22)
    f_code  = _font(20)
    draw.text((80, 40), "Forgetting Engine — Ebbinghaus Decay", font=f_title, fill=RED)
    draw.rectangle([80, 90, 1200, 92], fill=RED)

    formula = "retention(t) = exp( -t / (S × salience_boost × access_boost) )"
    draw.rectangle([80, 110, 1200, 165], fill=(30, 10, 10))
    draw.text((100, 122), formula, font=f_code, fill=RED)

    lines = [
        ("t", "hours since last access"),
        ("S", "base stability = 24h"),
        ("salience_boost", "1 + salience × 3   (important decays slower)"),
        ("access_boost", "1 + log(1 + accesses) × 0.5"),
    ]
    y = 185
    for var, desc in lines:
        draw.text((100, y), f"  {var}", font=_font(20, True), fill=ACCENT)
        draw.text((380, y), f"→ {desc}", font=_font(20), fill=WHITE)
        y += 38

    # Status flow
    if t > 0.5:
        statuses = [("ACTIVE", GREEN), ("SOFT_DELETED", ORANGE), ("ARCHIVED", RED), ("PRUNED", DIM)]
        sx = 100
        for i, (status, color) in enumerate(statuses):
            draw.rectangle([sx, 370, sx+160, 410], outline=color, width=2)
            tw_bb = draw.textbbox((0, 0), status, font=_font(18))
            tw = tw_bb[2] - tw_bb[0]
            draw.text((sx + (160 - tw)//2, 380), status, font=_font(18), fill=color)
            if i < 3:
                draw.text((sx+165, 385), "→", font=_font(22), fill=DIM)
            sx += 200

    # Thresholds
    if t > 0.75:
        draw.text((100, 440), "Thresholds:  active >0.25  |  soft_deleted >0.10  |  archived >0.02  |  pruned <0.02",
                  font=_font(18), fill=DIM)

    return img


def slide_recall(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _font(38, bold=True)
    f_body  = _font(22)
    draw.text((80, 40), "Budget-Bounded Recall", font=f_title, fill=GREEN)
    draw.rectangle([80, 90, 1200, 92], fill=GREEN)

    steps = [
        ("1", "Embed query with Qwen text-embedding-v3",          ACCENT),
        ("2", "Cosine similarity over episodic + semantic tiers", ACCENT),
        ("3", "Composite score = sim × retention × salience",     ACCENT),
        ("4", "Take top-15 candidates → Qwen-plus final rerank",  GREEN),
        ("5", "Pack into token budget (FIFO by Qwen rank)",       GREEN),
    ]
    y = 120
    for i, (num, text, color) in enumerate(steps):
        if i >= max(1, int(t * 6)):
            break
        draw.ellipse([80, y, 110, y+30], fill=color)
        draw.text((88, y+3), num, font=_font(18, True), fill=BG)
        draw.text((130, y+3), text, font=f_body, fill=WHITE)
        y += 58

    if t > 0.85:
        draw.rectangle([80, 430, 1200, 700], fill=(10, 25, 10), outline=GREEN, width=1)
        draw.text((100, 445), "POST /recall  { query: '...', token_budget: 512 }", font=_font(20), fill=GREEN)
        resp_lines = [
            '{ "memories": [',
            '    { "content": "I am allergic to peanuts", "retention": 0.94, "_recall_score": 0.89 },',
            '    { "content": "I prefer dark mode",       "retention": 0.71, "_recall_score": 0.61 }',
            '  ],',
            '  "tokens_used": 48,  "budget_remaining": 464,  "strategy": "hybrid+qwen_rerank" }',
        ]
        ry = 475
        for line in resp_lines:
            draw.text((100, ry), line, font=_font(17), fill=WHITE)
            ry += 28
    return img


def slide_benchmark(t: float) -> Image.Image:
    """Embed the actual benchmark chart image."""
    chart_path = ROOT / "bench" / "results" / "benchmark_results.png"
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _font(38, bold=True)
    draw.text((80, 20), "Memory Olympics Benchmark", font=f_title, fill=ACCENT)
    draw.rectangle([80, 72, 1200, 74], fill=ACCENT)

    if chart_path.exists() and t > 0.2:
        chart = Image.open(chart_path).convert("RGB")
        # Scale to fit
        cw, ch = chart.size
        scale = min((W - 160) / cw, (H - 100) / ch)
        new_size = (int(cw * scale), int(ch * scale))
        chart = chart.resize(new_size, Image.LANCZOS)
        x = (W - new_size[0]) // 2
        y = 90
        img.paste(chart, (x, y))
    else:
        draw.text((W//2 - 200, H//2), "Loading benchmark chart...", font=_font(28), fill=DIM)

    if t > 0.8:
        draw.rectangle([0, H-60, W, H], fill=(10, 20, 10))
        draw.text((80, H-45), "Mock mode shown — live Qwen embeddings produce semantic-accurate results",
                  font=_font(18), fill=DIM)
    return img


def slide_cloud(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _font(38, bold=True)
    f_body  = _font(22)
    f_small = _font(18)
    draw.text((80, 40), "Alibaba Cloud Deployment", font=f_title, fill=ORANGE)
    draw.rectangle([80, 90, 1200, 92], fill=ORANGE)

    services = [
        ("DashScope / Model Studio", "Qwen-turbo, qwen-plus, text-embedding-v3, qwq-32b"),
        ("Function Compute",         "Serverless FastAPI host — public endpoint, auto-scale"),
        ("Tair (Redis-compatible)",  "Working memory buffer + vector search"),
        ("ApsaraDB RDS",             "PostgreSQL — episodic event store"),
    ]
    y = 120
    for i, (svc, desc) in enumerate(services):
        if i >= max(1, int(t * 5)):
            break
        draw.rectangle([80, y, 90, y+50], fill=ORANGE)
        draw.text((110, y+5), svc, font=f_body, fill=ORANGE)
        draw.text((110, y+35), desc, font=f_small, fill=WHITE)
        y += 80

    if t > 0.85:
        draw.rectangle([80, 460, 1200, 520], fill=(30, 15, 0), outline=ORANGE, width=1)
        draw.text((100, 475), "python alibaba_cloud_proof.py --all  →  DashScope ✓  Tair ✓  FunctionCompute ✓",
                  font=_font(20), fill=ORANGE)
    return img


def slide_outro(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_big  = _font(64, bold=True)
    f_sub  = _font(28)
    f_tag  = _font(20)
    alpha = min(1.0, t * 3)
    draw.text((W//2 - 310, H//2 - 120), "Mnemosyne", font=f_big, fill=ACCENT)
    items = [
        "24/24 tests pass  ·  Full mock mode  ·  Reproducible benchmark",
        "Qwen Cloud (DashScope)  +  Alibaba Cloud infrastructure",
        "Track 1: MemoryAgent  ·  Global AI Hackathon 2026",
    ]
    y = H//2 + 20
    for item in items:
        bb = draw.textbbox((0, 0), item, font=f_tag)
        tw = bb[2] - bb[0]
        draw.text(((W - tw)//2, y), item, font=f_tag, fill=DIM)
        y += 36

    draw.rectangle([120, H//2 - 15, 120 + int(1040 * min(1.0, t * 2)), H//2 - 12], fill=ACCENT)
    return img


SLIDES = [
    (slide_intro,        3.5),
    (slide_problem,      5.0),
    (slide_architecture, 8.0),
    (slide_forgetting,   6.0),
    (slide_recall,       7.0),
    (slide_benchmark,    8.0),
    (slide_cloud,        6.5),
    (slide_outro,        5.0),
]


def build_frames(tmp_dir: Path) -> int:
    frame_idx = 0
    for slide_fn, duration in SLIDES:
        n_frames = int(duration * FPS)
        for f in range(n_frames):
            t = f / n_frames
            frame = slide_fn(t)
            frame.save(tmp_dir / f"frame_{frame_idx:06d}.png")
            frame_idx += 1
    return frame_idx


async def build_voiceover(script: str, out_path: Path) -> None:
    import edge_tts
    communicate = edge_tts.Communicate(script, voice="en-US-AndrewNeural", rate="+5%", pitch="-2Hz")
    await communicate.save(str(out_path))


def get_audio_duration(path: Path) -> float:
    result = subprocess.run(
        [FFMPEG, "-i", str(path), "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", result.stderr)
    if m:
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return 0.0


def main() -> None:
    narration = (
        "Every AI agent forgets. The moment a conversation ends, everything learned is gone. "
        "What if your agent could remember — preferences, facts, relationships — across days, weeks, sessions? "
        "And what if it could forget the right things at the right time? This is Mnemosyne. "

        "Today's agents face a brutal trade-off: either dump everything into the context window — "
        "expensive, noisy, and unsustainable — or lose important history forever. "
        "Mnemosyne solves this with a biologically-inspired memory architecture powered by Qwen Cloud. "

        "Mnemosyne has four memory tiers. Working memory holds recent turns. "
        "Episodic memory stores events with embeddings and salience scores, powered by Qwen text-embedding. "
        "A consolidation engine runs Qwen-plus to distill episodes into semantic facts, "
        "and uses QwQ reasoning to detect and resolve contradictions. "
        "At the core: a forgetting engine based on Ebbinghaus forgetting curve — "
        "memories that are not accessed or reinforced decay naturally, keeping the store clean and focused. "

        "Watch it in action. We store a critical fact — the user is allergic to peanuts. "
        "Qwen scores this zero-point-nine-five salience — critical. "
        "It is embedded and persisted in the episodic store. "

        "We recall with a five-hundred-twelve token budget. Mnemosyne runs hybrid retrieval — "
        "cosine similarity on Qwen embeddings, weighted by salience and retention — "
        "then Qwen reranks the top candidates for the specific query. "
        "The critical allergy fact surfaces first. "

        "Here is the scientific proof: the Memory Olympics benchmark. "
        "A two-hundred-turn scripted scenario across five sessions, with fifteen quiz questions. "
        "We compared Mnemosyne against naive full-context and vanilla RAG. "
        "Mnemosyne achieves competitive recall while correctly forgetting low-salience noise. "

        "The entire stack runs on Alibaba Cloud. "
        "DashScope powers all Qwen inference — chat, embeddings, and reasoning. "
        "Tair provides Redis-compatible vector search for fast retrieval. "
        "Function Compute hosts the FastAPI backend — serverless and globally available. "

        "Mnemosyne. A production-ready, biologically-inspired memory layer for Qwen agents. "
        "Twenty-four tests pass. Full benchmark. Complete Alibaba Cloud deployment. "
        "Track one: MemoryAgent. Global AI Hackathon with Qwen Cloud."
    )

    voiceover_path = OUT_DIR / "voiceover.mp3"
    raw_video_path = OUT_DIR / "raw_visuals.mp4"
    final_path     = OUT_DIR / "Mnemosyne_Demo.mp4"

    print("[1/4] Generating voiceover...")
    if not voiceover_path.exists():
        asyncio.run(build_voiceover(narration, voiceover_path))
        print(f"      Saved: {voiceover_path}")
    else:
        print("      Cached voiceover.mp3 found, skipping TTS")

    duration = get_audio_duration(voiceover_path)
    print(f"      Audio duration: {duration:.1f}s")

    print("[2/4] Rendering slide frames...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        n = build_frames(tmp_path)
        print(f"      Rendered {n} frames")

        print("[3/4] Encoding raw video...")
        subprocess.run([
            FFMPEG, "-y",
            "-framerate", str(FPS),
            "-i", str(tmp_path / "frame_%06d.png"),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "22",
            str(raw_video_path),
        ], check=True, capture_output=True)

    print("[4/4] Muxing video + audio...")
    subprocess.run([
        FFMPEG, "-y",
        "-i", str(raw_video_path),
        "-i", str(voiceover_path),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(final_path),
    ], check=True, capture_output=True)

    size_mb = final_path.stat().st_size / 1_000_000
    print(f"\n[DONE] {final_path}  ({size_mb:.1f} MB)")
    raw_video_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
