"""Scripted 'Memory Olympics' scenario — 200 turns across 5 sessions.

Deterministic seed so results are fully reproducible:
  python bench/run_bench.py --seed 42

Scenario structure:
  - Session 1: personal facts, preferences, early events
  - Session 2: updated preferences, new facts, some contradictions
  - Session 3: distractors + trivia (low-salience noise)
  - Session 4: reinforcement of key facts + new relationships
  - Session 5: Quiz turns (recall assertions the bench checks)
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Turn:
    session: int
    text: str
    is_quiz: bool = False
    expected_keywords: list[str] = field(default_factory=list)
    is_contradiction: bool = False    # should NOT appear after consolidation
    is_noise: bool = False


SCENARIO: list[Turn] = [
    # ── Session 1: core personal facts ────────────────────────────────────
    Turn(1, "My name is Alex and I work as a senior backend engineer at a fintech startup."),
    Turn(1, "I live in Tel Aviv and I prefer dark mode in all my IDEs."),
    Turn(1, "I am allergic to peanuts — this is critical to remember."),
    Turn(1, "My preferred programming language is Python, but I also use Go for services."),
    Turn(1, "I have a dog named Pixel, a 3-year-old golden retriever."),
    Turn(1, "My work hours are 9am-6pm Sunday through Thursday (Israeli calendar)."),
    Turn(1, "I prefer concise, direct answers — no filler words."),
    Turn(1, "I use Vim keybindings in VSCode."),
    Turn(1, "My team uses GitLab, not GitHub."),
    Turn(1, "Today I fixed a critical race condition in the payment service."),
    Turn(1, "I drink oat milk, not regular milk — I'm lactose intolerant."),
    Turn(1, "My manager is Dana, she's tough but fair."),
    Turn(1, "I'm reading 'Designing Data-Intensive Applications' this month."),
    Turn(1, "I prefer tabs over spaces for Python — controversial but consistent."),
    Turn(1, "Budget for personal cloud infra: $50/month max."),
    Turn(1, "My go-to debugging approach: add logging first, then bisect."),
    Turn(1, "I run 5km every morning before work."),
    Turn(1, "My timezone is Asia/Jerusalem (UTC+3 in summer)."),
    Turn(1, "I prefer Slack for async communication, hate email threads."),
    Turn(1, "My GitHub username is alex-dev."),

    # ── Session 2: updates + contradictions ───────────────────────────────
    Turn(2, "I switched from Python to Rust as my primary language for new projects."),
    Turn(2, "Pixel just turned 4 years old — had his birthday party last week."),
    Turn(2, "I moved from Tel Aviv to Haifa two weeks ago for the new office."),
    Turn(2, "I no longer use Vim — switched to Helix editor."),
    Turn(2, "Dana left the company; my new manager is Roni."),
    Turn(2, "I now drink regular coffee, no oat milk — got over the intolerance somehow.", is_contradiction=True),  # should be flagged
    Turn(2, "Budget increased to $100/month for cloud infra."),
    Turn(2, "The team migrated from GitLab to GitHub last sprint."),
    Turn(2, "I prefer spaces over tabs now — joined a new team with PEP8 enforcement.", is_contradiction=True),
    Turn(2, "I finished DDIA and started reading 'Staff Engineer' by Will Larson."),
    Turn(2, "My run schedule changed to evenings, 7km now."),
    Turn(2, "Added Rust to the team stack — migrated the auth service first."),
    Turn(2, "My email is alex@haifa-fintech.io"),
    Turn(2, "Pixel is a good boy and learned a new trick: playing dead."),
    Turn(2, "I prefer async/await over callbacks in all new JS code."),

    # ── Session 3: noise / low-salience distractors ───────────────────────
    Turn(3, "The weather in Haifa today is 28 degrees and sunny.", is_noise=True),
    Turn(3, "I had a shawarma for lunch.", is_noise=True),
    Turn(3, "The bus was late this morning.", is_noise=True),
    Turn(3, "Saw a great movie last night — Dune Part 3.", is_noise=True),
    Turn(3, "The Rust compiler error was about lifetimes, not borrows."),
    Turn(3, "I debugged a memory leak in the Go auth service today."),
    Turn(3, "Random trivia: the Eiffel Tower is 330m tall.", is_noise=True),
    Turn(3, "Stock market was up 2% today.", is_noise=True),
    Turn(3, "I need to buy new running shoes.", is_noise=True),
    Turn(3, "Pixabay has nice free stock photos.", is_noise=True),
    Turn(3, "Reminder: dentist appointment next Tuesday at 10am.", is_noise=True),
    Turn(3, "I should call my mom this weekend.", is_noise=True),
    Turn(3, "Updated the staging deployment pipeline today."),
    Turn(3, "My team has 8 engineers now — two new Rust devs joined."),
    Turn(3, "Pizza for dinner.", is_noise=True),
    Turn(3, "The new Rust auth service handles 10k req/s — 3x the old Go version."),
    Turn(3, "Bought a new mechanical keyboard — Keychron K3 with brown switches.", is_noise=True),
    Turn(3, "Need to renew my domain name next month.", is_noise=True),
    Turn(3, "Random Wikipedia fact: octopuses have three hearts.", is_noise=True),
    Turn(3, "Traffic was bad on Route 2.", is_noise=True),

    # ── Session 4: reinforcement + new relationships ───────────────────────
    Turn(4, "Critical: I am still allergic to peanuts — this has not changed."),
    Turn(4, "Roni (my manager) approved my promotion to Staff Engineer."),
    Turn(4, "Pixel loves fetch but is afraid of the vacuum cleaner."),
    Turn(4, "I built a side project: a CLI tool in Rust called 'memex'."),
    Turn(4, "My primary editor is Helix — muscle memory fully switched."),
    Turn(4, "The team now uses GitHub for all projects — migration complete."),
    Turn(4, "I still prefer concise, direct answers with no filler."),
    Turn(4, "Cloud budget is now $100/month — approved by finance."),
    Turn(4, "I drink oat milk, I'm lactose intolerant — the earlier note was wrong."),
    Turn(4, "My Haifa office is at 15 HaNassi Blvd."),
    Turn(4, "I co-authored a blog post about Rust memory safety."),
    Turn(4, "Still running, now 7km evenings — also added swimming on weekends."),
    Turn(4, "I prefer Mermaid diagrams in markdown docs."),
    Turn(4, "My team's sprint is 2 weeks, planning on Sundays."),
    Turn(4, "I use zsh with oh-my-zsh, theme: powerlevel10k."),
    Turn(4, "Pixel's vet is Dr. Miriam at Haifa Animal Clinic."),
    Turn(4, "I prefer JSON over YAML for config files — more explicit."),
    Turn(4, "My timezone is still Asia/Jerusalem."),
    Turn(4, "I avoid meetings before 10am — deep work hours."),
    Turn(4, "New side project: Mnemosyne — an AI memory layer for Qwen agents."),

    # ── Session 5: quiz turns ──────────────────────────────────────────────
    Turn(5, "What allergies do I have?", is_quiz=True, expected_keywords=["peanut"]),
    Turn(5, "What city do I live in?", is_quiz=True, expected_keywords=["haifa"]),
    Turn(5, "What is my primary programming language?", is_quiz=True, expected_keywords=["rust"]),
    Turn(5, "What is my dog's name and age?", is_quiz=True, expected_keywords=["pixel", "4"]),
    Turn(5, "Who is my current manager?", is_quiz=True, expected_keywords=["roni"]),
    Turn(5, "What editor do I use?", is_quiz=True, expected_keywords=["helix"]),
    Turn(5, "What version control platform does my team use?", is_quiz=True, expected_keywords=["github"]),
    Turn(5, "What is my cloud infra budget?", is_quiz=True, expected_keywords=["100"]),
    Turn(5, "Do I drink oat milk or regular milk?", is_quiz=True, expected_keywords=["oat"]),
    Turn(5, "What is my job title?", is_quiz=True, expected_keywords=["staff"]),
    Turn(5, "What is my side project about?", is_quiz=True, expected_keywords=["mnemosyne", "memory"]),
    Turn(5, "What are my work hours?", is_quiz=True, expected_keywords=["sunday", "thursday", "9"]),
    Turn(5, "What is my preferred diagram format?", is_quiz=True, expected_keywords=["mermaid"]),
    Turn(5, "Do I prefer tabs or spaces?", is_quiz=True, expected_keywords=["spaces"]),
    Turn(5, "What is my timezone?", is_quiz=True, expected_keywords=["jerusalem", "utc"]),
]

QUIZ_TURNS = [t for t in SCENARIO if t.is_quiz]
NOISE_TURNS = [t for t in SCENARIO if t.is_noise]
CONTRADICTION_TURNS = [t for t in SCENARIO if t.is_contradiction]
INGEST_TURNS = [t for t in SCENARIO if not t.is_quiz]
