# Utkarsh Bhangale

**AI engineer building LLM systems that have to be right, not just impressive** — tiered on-device decision runtimes, retrieval over regulated documents, and the evaluation that decides whether either is safe to ship.

<p align="center">
  <img src="https://skillicons.dev/icons?i=py,pytorch,ts,nextjs,fastapi,rust,cloudflare,postgres,git,linux" alt="Python, PyTorch, TypeScript, Next.js, FastAPI, Rust, Cloudflare, Postgres, Git, Linux" />
</p>

Python · PyTorch · LangGraph · FastAPI · Next.js/TypeScript · Cloudflare Workers · Postgres

---

## What I'm building now

**[kiosk-decision-runtime](https://github.com/kragent66-glitch/kiosk-decision-runtime)** — a tiered decision runtime for a service robot, built so the fast path never needs the network. 250 deterministic rules resolve in **under 1 ms**; a fine-tuned on-device safety head answers in **152–173 ms per turn**; a cloud model is the **502 ms p50** fallback, so intent settles in **26 ms** offline. It refuses **84.3% of unsafe requests at 10.4% over-refusal** on 160 held-out rows, and the claim checker catches **8 of 8** injected falsehoods under mutation testing.

**Day job, code private** — document → structured-data pipelines for regulated pharmaceutical submissions. An 18-phase pipeline holds **98.72% internal quality** on a Phase 3 protocol (100% schema conformance across 2,055 objects) and reaches **82.6% of 207 rule checks** with zero execution errors. Model-written code never lands unattended: sandboxed runs, at most 3 repair attempts, then a mandatory human gate.

**[tech-digest](https://github.com/kragent66-glitch/tech-digest)** — a [daily tech digest plus one deep dive](https://kragent66-glitch.github.io/tech-digest/), generated and published on its own schedule.

## Open source

**69 merged pull requests across 58 third-party repositories.** The ones that took real debugging:

- **[NVIDIA/ccluster#332](https://github.com/NVIDIA/ccluster/pull/332)** — the Helm chart claimed CRDs it did not own, breaking `helm install` next to another operator.
- **[bloomberg/causal-ts#254](https://github.com/bloomberg/causal-ts/pull/254)** — a lag-0 cycle error that depended on the wrong flag.
- **[ottermq/ottermq#281](https://github.com/ottermq/ottermq/pull/281)** — an unknown AMQP delivery tag now closes the channel with 406 instead of leaving stale state behind.
- **[anthonyamaro15/nevi#475](https://github.com/anthonyamaro15/nevi/pull/475)** — LSP columns are UTF-16 code units while cursor columns are buffer indices; four jump sites now clamp.
- **[flisk-sh/flisk-inference#174](https://github.com/flisk-sh/flisk-inference/pull/174)** — `/api/status` reported healthy no matter what the Workers AI binding did, because the probe never called it.

## How I work

Measure before claiming. Every number above comes from a run, not an estimate — where I could not verify a figure, it is not here. I would rather ship a small system with tests than a large one that only demos well.

## Activity

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./stats-dark.svg">
  <img src="./stats.svg" alt="GitHub stats: contributions, streaks, commits, merged pull requests, stars, public repos" width="788">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./contributions-dark.svg">
  <img src="./contributions.svg" alt="Contribution heatmap for the last twelve months" width="788">
</picture>

Both cards are drawn by [the script in this repo](scripts/cards.py) and committed by [the workflow](.github/workflows/cards.yml), light and dark variants included, so they follow your theme and do not depend on a card service staying online.

## Reach me

- **Email:** utkarshbhangale009@gmail.com
- **Blog:** [kragent66-glitch.github.io/tech-digest](https://kragent66-glitch.github.io/tech-digest/)
- **Open to** AI/GenAI engineering roles — relocation is fine.
