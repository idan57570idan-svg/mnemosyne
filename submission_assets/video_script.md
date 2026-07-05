# Mnemosyne — Demo Video Script (3 minutes)

## Scene 1 — Hook (0:00–0:20)
"Every AI agent forgets. The moment a conversation ends, everything learned is gone.
What if your agent could remember — not just recent messages, but preferences, facts, relationships — 
across days, weeks, sessions? And what if it could forget the right things at the right time?
This is Mnemosyne."

## Scene 2 — The Problem (0:20–0:40)
"Today's agents face a brutal trade-off: either dump everything into the context window —
expensive, noisy, and unsustainable — or lose important history forever.
Mnemosyne solves this with a biologically-inspired memory architecture powered by Qwen Cloud."

## Scene 3 — Architecture (0:40–1:10)
"Mnemosyne has four memory tiers. Working memory holds recent turns.
Episodic memory stores events with embeddings and salience scores, powered by Qwen's text-embedding-v3.
A consolidation engine — the sleep phase — runs Qwen-plus to distill episodes into semantic facts,
and uses QwQ reasoning to detect and resolve contradictions.
And at the core: a forgetting engine based on Ebbinghaus's forgetting curve —
memories that aren't accessed or reinforced decay naturally, keeping the store clean and focused."

## Scene 4 — Live Demo: Remember (1:10–1:35)
"Let's see it in action. We store a critical preference — the user is allergic to peanuts.
Qwen scores this 0.95 salience — critical. It's embedded and persisted.
Now we store some noise: the weather today, what the user had for lunch.
These score below 0.2 salience — low priority."

## Scene 5 — Live Demo: Recall under budget (1:35–1:55)
"We recall with a 512-token budget. Mnemosyne runs hybrid retrieval —
cosine similarity on Qwen embeddings, weighted by salience and retention —
then asks Qwen to rerank the top candidates for the specific query.
The critical allergy fact surfaces first. The lunch order? Gone."

## Scene 6 — Benchmark: Memory Olympics (1:55–2:30)
"Here's the scientific proof. We ran the Memory Olympics benchmark —
a 200-turn scripted scenario across 5 sessions, with 15 quiz questions.
We compared three strategies: Mnemosyne, naive full-context, and vanilla RAG.
Look at the recall vs. token budget curve.
Mnemosyne achieves competitive recall at a fraction of the token cost.
And the forgetting quality chart? It correctly drops 80% of low-salience noise
while retaining the high-salience facts that matter."

## Scene 7 — Alibaba Cloud (2:30–2:50)
"The entire stack runs on Alibaba Cloud.
DashScope powers all Qwen inference — chat, embeddings, reasoning.
Tair provides Redis-compatible vector search for fast retrieval.
ApsaraDB RDS stores the episodic event log.
And Function Compute hosts the FastAPI backend — serverless, globally available."

## Scene 8 — Outro (2:50–3:00)
"Mnemosyne: a production-ready, biologically-inspired memory layer for Qwen agents.
Track 1: MemoryAgent. Built for the Global AI Hackathon with Qwen Cloud 2026."
