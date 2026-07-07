"""Build Mnemosyne hackathon presentation (PPTX) for Devpost submission."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

OUT = os.path.join(os.path.dirname(__file__), "Mnemosyne_Presentation.pptx")

# Color palette
BG      = RGBColor(0x0D, 0x11, 0x17)   # near-black
ACCENT  = RGBColor(0x4A, 0x9E, 0xFF)   # Qwen blue
GREEN   = RGBColor(0x3D, 0xD6, 0x8C)   # success green
TEXT    = RGBColor(0xE8, 0xEA, 0xF0)   # light text
SUBTEXT = RGBColor(0x8B, 0x92, 0xA5)   # dimmed text
ORANGE  = RGBColor(0xFF, 0x8C, 0x42)   # highlight

W = Inches(13.33)   # widescreen 16:9
H = Inches(7.5)


def new_prs():
    prs = Presentation()
    prs.slide_width  = W
    prs.slide_height = H
    return prs


def blank_slide(prs):
    layout = prs.slide_layouts[6]  # blank
    return prs.slides.add_slide(layout)


def bg(slide):
    """Fill slide background with BG color."""
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG


def add_text(slide, text, left, top, width, height,
             size=24, bold=False, color=TEXT,
             align=PP_ALIGN.LEFT, wrap=True):
    txb = slide.shapes.add_textbox(left, top, width, height)
    tf  = txb.text_frame
    tf.word_wrap = wrap
    p   = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.color.rgb = color
    return txb


def add_rect(slide, left, top, width, height, color, alpha=None):
    rect = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        left, top, width, height
    )
    rect.fill.solid()
    rect.fill.fore_color.rgb = color
    rect.line.fill.background()
    return rect


# ─────────────────────────────────────────────
# Slide 1: Title
# ─────────────────────────────────────────────
def slide_title(prs):
    sl = blank_slide(prs); bg(sl)
    # accent bar left
    add_rect(sl, Inches(0), Inches(2.8), Inches(0.15), Inches(1.8), ACCENT)
    add_text(sl, "Mnemosyne", Inches(0.4), Inches(2.5), Inches(9), Inches(1.4),
             size=64, bold=True, color=TEXT)
    add_text(sl, "Cognitive Memory Fabric for Qwen Agents",
             Inches(0.4), Inches(3.7), Inches(9), Inches(0.7),
             size=26, color=ACCENT)
    add_text(sl, "Global AI Hackathon with Qwen Cloud 2026  ·  Track 1: MemoryAgent",
             Inches(0.4), Inches(4.5), Inches(9), Inches(0.5),
             size=16, color=SUBTEXT)
    # badge row
    badges = [("24/24 Tests", GREEN), ("MIT License", ACCENT), ("Ebbinghaus Decay", ORANGE)]
    x = Inches(0.4)
    for label, col in badges:
        add_rect(sl, x, Inches(5.5), Inches(1.9), Inches(0.45), col)
        add_text(sl, label, x + Inches(0.08), Inches(5.52), Inches(1.75), Inches(0.4),
                 size=13, bold=True, color=BG, align=PP_ALIGN.CENTER)
        x += Inches(2.05)


# ─────────────────────────────────────────────
# Slide 2: The Problem
# ─────────────────────────────────────────────
def slide_problem(prs):
    sl = blank_slide(prs); bg(sl)
    add_text(sl, "The Problem", Inches(0.6), Inches(0.4), Inches(12), Inches(0.8),
             size=36, bold=True, color=ACCENT)
    add_rect(sl, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.04), ACCENT)

    problems = [
        ("Amnesia", "Every session starts from zero — agents forget everything."),
        ("Context Bloat", "Dumping full history is expensive and noisy."),
        ("No Prioritization", "Naive RAG treats all memories equally — allergies = small-talk."),
    ]
    y = Inches(1.5)
    for title, desc in problems:
        add_rect(sl, Inches(0.6), y, Inches(0.08), Inches(0.55), ORANGE)
        add_text(sl, title, Inches(0.85), y - Inches(0.05), Inches(3.5), Inches(0.55),
                 size=20, bold=True, color=ORANGE)
        add_text(sl, desc, Inches(0.85), y + Inches(0.28), Inches(11.5), Inches(0.5),
                 size=17, color=TEXT)
        y += Inches(1.1)

    add_text(sl, "Solution: Memory that works like a brain — remembers what matters, forgets what doesn't.",
             Inches(0.6), Inches(5.0), Inches(12), Inches(0.8),
             size=22, bold=True, color=GREEN, align=PP_ALIGN.CENTER)


# ─────────────────────────────────────────────
# Slide 3: Architecture
# ─────────────────────────────────────────────
def slide_arch(prs):
    sl = blank_slide(prs); bg(sl)
    add_text(sl, "Architecture", Inches(0.6), Inches(0.4), Inches(12), Inches(0.8),
             size=36, bold=True, color=ACCENT)
    add_rect(sl, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.04), ACCENT)

    # 4 pillars
    cols = [
        ("INGEST", ACCENT, ["Qwen-turbo salience", "text-embedding-v3", "SQLite / RDS"]),
        ("RECALL", GREEN,  ["Cosine × salience × retention", "Qwen-plus rerank", "Token budget packing"]),
        ("CONSOLIDATE", ORANGE, ["Episode clustering", "Qwen-plus fact extraction", "QwQ contradiction resolve"]),
        ("FORGET", RGBColor(0xFF,0x5C,0x5C), ["Ebbinghaus decay", "Salience + access boost", "ACTIVE→ARCHIVED→PRUNED"]),
    ]
    x = Inches(0.4)
    for title, col, items in cols:
        add_rect(sl, x, Inches(1.5), Inches(2.9), Inches(4.8), RGBColor(0x16,0x1C,0x2A))
        add_text(sl, title, x + Inches(0.1), Inches(1.6), Inches(2.7), Inches(0.55),
                 size=17, bold=True, color=col, align=PP_ALIGN.CENTER)
        y2 = Inches(2.3)
        for item in items:
            add_text(sl, f"• {item}", x + Inches(0.15), y2, Inches(2.6), Inches(0.5),
                     size=14, color=TEXT)
            y2 += Inches(0.55)
        x += Inches(3.1)

    add_text(sl, "Alibaba Cloud: DashScope · Function Compute · Tair · ApsaraDB RDS",
             Inches(0.6), Inches(6.6), Inches(12), Inches(0.5),
             size=15, color=SUBTEXT, align=PP_ALIGN.CENTER)


# ─────────────────────────────────────────────
# Slide 4: Ebbinghaus Forgetting
# ─────────────────────────────────────────────
def slide_forgetting(prs):
    sl = blank_slide(prs); bg(sl)
    add_text(sl, "The Forgetting Engine", Inches(0.6), Inches(0.4), Inches(12), Inches(0.8),
             size=36, bold=True, color=ACCENT)
    add_rect(sl, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.04), ACCENT)

    add_text(sl, "retention(t) = exp( -t / ( S × salience_boost × access_boost ) )",
             Inches(1.0), Inches(1.5), Inches(11), Inches(0.9),
             size=22, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

    rows = [
        ("Threshold", "Status", "Action"),
        ("> 0.25", "ACTIVE", "Normal decay"),
        ("0.10 – 0.25", "SOFT_DELETED", "Excluded from recall"),
        ("0.02 – 0.10", "ARCHIVED", "Archived tier"),
        ("< 0.02", "PRUNED", "Deleted from store"),
    ]
    y = Inches(2.6)
    header = True
    for row in rows:
        col = ACCENT if header else TEXT
        bg_c = RGBColor(0x16,0x1C,0x2A) if not header else RGBColor(0x1A,0x27,0x3A)
        add_rect(sl, Inches(1.5), y, Inches(9.5), Inches(0.5), bg_c)
        x_off = [Inches(1.6), Inches(4.2), Inches(7.5)]
        for txt, xo in zip(row, x_off):
            add_text(sl, txt, xo, y + Inches(0.05), Inches(3), Inches(0.4),
                     size=15, bold=header, color=col)
        y += Inches(0.52)
        header = False

    add_text(sl, "Memories accessed frequently stay sharp. Forgotten items never pollute recall.",
             Inches(0.6), Inches(6.3), Inches(12), Inches(0.6),
             size=16, color=SUBTEXT, align=PP_ALIGN.CENTER)


# ─────────────────────────────────────────────
# Slide 5: Qwen Models
# ─────────────────────────────────────────────
def slide_qwen(prs):
    sl = blank_slide(prs); bg(sl)
    add_text(sl, "Qwen Cloud Models Used", Inches(0.6), Inches(0.4), Inches(12), Inches(0.8),
             size=36, bold=True, color=ACCENT)
    add_rect(sl, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.04), ACCENT)

    models = [
        ("qwen-turbo",         ORANGE, "Per-turn salience scoring — every ingest call. Fast + cheap."),
        ("text-embedding-v3",  ACCENT, "1536-dim episodic + query embeddings. Powers all retrieval."),
        ("qwen-plus",          GREEN,  "Consolidation, fact extraction, budget-bounded reranking."),
        ("qwq-32b",            RGBColor(0xC7,0x7D,0xFF), "Reasoning-based contradiction resolution in semantic store."),
        ("qwen-long",          SUBTEXT,"Long-context baseline for benchmark comparison."),
    ]
    y = Inches(1.5)
    for model, col, desc in models:
        add_rect(sl, Inches(0.6), y, Inches(3.5), Inches(0.65), RGBColor(0x16,0x1C,0x2A))
        add_text(sl, model, Inches(0.7), y + Inches(0.08), Inches(3.3), Inches(0.55),
                 size=17, bold=True, color=col, align=PP_ALIGN.CENTER)
        add_text(sl, desc, Inches(4.3), y + Inches(0.1), Inches(8.7), Inches(0.55),
                 size=15, color=TEXT)
        y += Inches(0.9)


# ─────────────────────────────────────────────
# Slide 6: Benchmark
# ─────────────────────────────────────────────
def slide_bench(prs):
    sl = blank_slide(prs); bg(sl)
    add_text(sl, "Memory Olympics Benchmark", Inches(0.6), Inches(0.4), Inches(12), Inches(0.8),
             size=36, bold=True, color=ACCENT)
    add_rect(sl, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.04), ACCENT)

    add_text(sl, "200-turn scenario · 5 sessions · 24/24 tests pass · one-command reproducible",
             Inches(0.6), Inches(1.4), Inches(12), Inches(0.5),
             size=16, color=SUBTEXT, align=PP_ALIGN.CENTER)

    strategies = [
        ("Mnemosyne", GREEN,
         ["Tiered memory + Ebbinghaus decay", "Qwen-plus reranking", "Semantic consolidation"]),
        ("Full Context", ORANGE,
         ["Dump all history until budget fills", "No prioritization", "Expensive at scale"]),
        ("Vanilla RAG", SUBTEXT,
         ["Cosine similarity only", "No decay or salience", "No contradiction handling"]),
    ]
    x = Inches(0.5)
    for name, col, pts in strategies:
        add_rect(sl, x, Inches(2.2), Inches(3.9), Inches(3.8), RGBColor(0x16,0x1C,0x2A))
        add_text(sl, name, x + Inches(0.1), Inches(2.3), Inches(3.7), Inches(0.6),
                 size=20, bold=True, color=col, align=PP_ALIGN.CENTER)
        y2 = Inches(3.0)
        for p in pts:
            add_text(sl, f"• {p}", x + Inches(0.15), y2, Inches(3.6), Inches(0.5),
                     size=14, color=TEXT)
            y2 += Inches(0.55)
        x += Inches(4.15)

    add_text(sl, "python main.py bench  →  bench/results/benchmark_results.png",
             Inches(0.6), Inches(6.4), Inches(12), Inches(0.5),
             size=14, color=SUBTEXT, align=PP_ALIGN.CENTER, bold=True)


# ─────────────────────────────────────────────
# Slide 7: Alibaba Cloud
# ─────────────────────────────────────────────
def slide_cloud(prs):
    sl = blank_slide(prs); bg(sl)
    add_text(sl, "Alibaba Cloud Infrastructure", Inches(0.6), Inches(0.4), Inches(12), Inches(0.8),
             size=36, bold=True, color=ACCENT)
    add_rect(sl, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.04), ACCENT)

    services = [
        ("DashScope / Model Studio", ACCENT,
         "Primary AI inference — all 5 Qwen model calls route through the international DashScope endpoint."),
        ("Function Compute", GREEN,
         "Serverless WSGI handler (deploy/fc_handler.py) exposes FastAPI as an HTTP-triggered function."),
        ("Tair (Redis-compatible)", ORANGE,
         "Working memory buffer with 300s TTL + vector similarity search for hot episodic lookups."),
        ("ApsaraDB RDS (PostgreSQL)", RGBColor(0xC7,0x7D,0xFF),
         "Full episodic event store with embeddings, salience, retention, and access metadata persisted."),
    ]
    y = Inches(1.5)
    for name, col, desc in services:
        add_rect(sl, Inches(0.6), y, Inches(0.1), Inches(0.7), col)
        add_text(sl, name, Inches(0.85), y, Inches(4), Inches(0.5),
                 size=17, bold=True, color=col)
        add_text(sl, desc, Inches(0.85), y + Inches(0.35), Inches(11.8), Inches(0.5),
                 size=14, color=TEXT)
        y += Inches(1.2)

    add_text(sl, "Proof: ALIBABA_CLOUD.md + alibaba_cloud_proof.py in the repo",
             Inches(0.6), Inches(6.5), Inches(12), Inches(0.5),
             size=14, color=SUBTEXT, align=PP_ALIGN.CENTER)


# ─────────────────────────────────────────────
# Slide 8: What's Next
# ─────────────────────────────────────────────
def slide_next(prs):
    sl = blank_slide(prs); bg(sl)
    add_text(sl, "What's Next", Inches(0.6), Inches(0.4), Inches(12), Inches(0.8),
             size=36, bold=True, color=ACCENT)
    add_rect(sl, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.04), ACCENT)

    nexts = [
        ("Multi-modal Memory", "Qwen-VL embeddings — agents remember images, charts, screenshots."),
        ("Agent SDK Middleware", "Drop-in LangGraph/LangChain node — one import gives any agent a brain."),
        ("Adaptive Stability", "Qwen estimates the 'half-life' of each fact by category (health > weather)."),
        ("Multi-Agent Sharing", "Shared semantic store across agent instances — collective memory."),
    ]
    y = Inches(1.6)
    for title, desc in nexts:
        add_rect(sl, Inches(0.6), y, Inches(0.08), Inches(0.55), ACCENT)
        add_text(sl, title, Inches(0.85), y, Inches(3.5), Inches(0.5),
                 size=18, bold=True, color=ACCENT)
        add_text(sl, desc, Inches(0.85), y + Inches(0.35), Inches(11.5), Inches(0.45),
                 size=15, color=TEXT)
        y += Inches(1.1)


# ─────────────────────────────────────────────
# Slide 9: Outro / Links
# ─────────────────────────────────────────────
def slide_outro(prs):
    sl = blank_slide(prs); bg(sl)
    add_rect(sl, Inches(0), Inches(2.7), Inches(0.2), Inches(2.0), ACCENT)
    add_text(sl, "Mnemosyne", Inches(0.4), Inches(2.5), Inches(9), Inches(1.0),
             size=56, bold=True, color=TEXT)
    add_text(sl, "Give your Qwen agent a brain — not a scratchpad.",
             Inches(0.4), Inches(3.5), Inches(9), Inches(0.6),
             size=22, color=ACCENT)

    links = [
        ("GitHub", "github.com/idan57570idan-svg/mnemosyne"),
        ("Track",  "Track 1: MemoryAgent"),
        ("License","MIT"),
        ("Tests",  "24/24 passing"),
    ]
    y = Inches(4.6)
    for label, val in links:
        add_text(sl, f"{label}:", Inches(0.4), y, Inches(2), Inches(0.45),
                 size=15, bold=True, color=SUBTEXT)
        add_text(sl, val, Inches(2.1), y, Inches(10), Inches(0.45),
                 size=15, color=TEXT)
        y += Inches(0.5)

    add_text(sl, "Global AI Hackathon with Qwen Cloud 2026",
             Inches(0), Inches(6.9), W, Inches(0.4),
             size=13, color=SUBTEXT, align=PP_ALIGN.CENTER)


def main():
    prs = new_prs()
    slide_title(prs)
    slide_problem(prs)
    slide_arch(prs)
    slide_forgetting(prs)
    slide_qwen(prs)
    slide_bench(prs)
    slide_cloud(prs)
    slide_next(prs)
    slide_outro(prs)
    prs.save(OUT)
    print(f"Saved: {OUT}  ({os.path.getsize(OUT):,} bytes, {len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
