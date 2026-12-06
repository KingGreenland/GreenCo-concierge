# Open Discovery Initiative — Homepage Draft Markup

> Recovered from Library file `Pasted markdown.md` (file ID `file_00000000eb5481f59b11db2d8fc3df57`). This is a historical design snapshot, not a deployed-site source-of-truth. Preserve the original markup as a draft and verify the actual Hugging Face Space before reusing.

| \<!DOCTYPE html>                                                                                                                                                                             |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| \<html lang="en">                                                                                                                                                                            |
| \<head>                                                                                                                                                                                      |
|   \<meta charset="UTF-8">                                                                                                                                                                    |
|   \<meta name="viewport" content="width=device-width, initial-scale=1.0">                                                                                                                    |
|   \<meta name="description" content="The Open Discovery Initiative promotes open scientific inquiry, independent testing, responsible innovation, and collaboration between humans and AI."> |
|   \<title>Open Discovery Initiative \| King Greenland\</title>                                                                                                                               |
|   \<style>                                                                                                                                                                                   |
|     \:root {                                                                                                                                                                                 |
|       --bg: #0b1020;                                                                                                                                                                         |
|       --panel: #131c30;                                                                                                                                                                      |
|       --text: #eef4ff;                                                                                                                                                                       |
|       --muted: #b4c2d8;                                                                                                                                                                      |
|       --accent: #71e0c0;                                                                                                                                                                     |
|       --line: #30405a;                                                                                                                                                                       |
|     }                                                                                                                                                                                        |
|                                                                                                                                                                                              |
|     \* { box-sizing: border-box; }                                                                                                                                                           |
|                                                                                                                                                                                              |
|     body {                                                                                                                                                                                   |
|       margin: 0;                                                                                                                                                                             |
|       font-family: system-ui, -apple-system, sans-serif;                                                                                                                                     |
|       background: radial-gradient(ellipse at top, #1b3150, var(--bg) 65%);                                                                                                                   |
|       color: var(--text);                                                                                                                                                                    |
|       line-height: 1.7;                                                                                                                                                                      |
|     }                                                                                                                                                                                        |
|                                                                                                                                                                                              |
|     header, main, footer {                                                                                                                                                                   |
|       width: min(100% - 32px, 960px);                                                                                                                                                        |
|       margin: auto;                                                                                                                                                                          |
|     }                                                                                                                                                                                        |
|                                                                                                                                                                                              |
|     header { padding: 54px 0 28px; }                                                                                                                                                         |
|                                                                                                                                                                                              |
|     .eyebrow {                                                                                                                                                                               |
|       color: var(--accent);                                                                                                                                                                  |
|       text-transform: uppercase;                                                                                                                                                             |
|       letter-spacing: 0.15em;                                                                                                                                                                |
|       font-size: 0.8rem;                                                                                                                                                                     |
|       font-weight: 700;                                                                                                                                                                      |
|     }                                                                                                                                                                                        |
|                                                                                                                                                                                              |
|     h1 {                                                                                                                                                                                     |
|       font-size: clamp(2.2rem, 8vw, 4.5rem);                                                                                                                                                 |
|       line-height: 1.05;                                                                                                                                                                     |
|       margin: 16px 0;                                                                                                                                                                        |
|       overflow-wrap: anywhere;                                                                                                                                                               |
|     }                                                                                                                                                                                        |
|                                                                                                                                                                                              |
|     h2 { line-height: 1.25; }                                                                                                                                                                |
|                                                                                                                                                                                              |
|     .founder {                                                                                                                                                                               |
|       font-size: clamp(1.3rem, 4vw, 2rem);                                                                                                                                                   |
|       font-weight: 900;                                                                                                                                                                      |
|       letter-spacing: 0.06em;                                                                                                                                                                |
|       color: var(--accent);                                                                                                                                                                  |
|     }                                                                                                                                                                                        |
|                                                                                                                                                                                              |
|     .intro {                                                                                                                                                                                 |
|       font-size: 1.15rem;                                                                                                                                                                    |
|       color: var(--muted);                                                                                                                                                                   |
|       max-width: 720px;                                                                                                                                                                      |
|     }                                                                                                                                                                                        |
|                                                                                                                                                                                              |
|     section {                                                                                                                                                                                |
|       background: rgba(19, 28, 48, 0.9);                                                                                                                                                     |
|       border: 1px solid var(--line);                                                                                                                                                         |
|       border-radius: 18px;                                                                                                                                                                   |
|       padding: clamp(20px, 5vw, 34px);                                                                                                                                                       |
|       margin: 22px 0;                                                                                                                                                                        |
|     }                                                                                                                                                                                        |
|                                                                                                                                                                                              |
|     li { margin: 9px 0; }                                                                                                                                                                    |
|     a { color: var(--accent); overflow-wrap: anywhere; }                                                                                                                                     |
|     .status { color: var(--muted); font-size: 0.95rem; }                                                                                                                                     |
|     footer { padding: 24px 0 48px; color: var(--muted); }                                                                                                                                    |
|     .tag {                                                                                                                                                                                   |
|       display: inline-block;                                                                                                                                                                 |
|       border: 1px solid var(--accent);                                                                                                                                                       |
|       color: var(--accent);                                                                                                                                                                  |
|       padding: 3px 10px;                                                                                                                                                                     |
|       border-radius: 999px;                                                                                                                                                                  |
|       font-size: 0.8rem;                                                                                                                                                                     |
|     }                                                                                                                                                                                        |
|   \</style>                                                                                                                                                                                  |
| \</head>                                                                                                                                                                                     |
| \<body>                                                                                                                                                                                      |
|   \<header>                                                                                                                                                                                  |
|     \<div class="eyebrow">A home for open inquiry and discovery\</div>                                                                                                                       |
|     \<h1>Open Discovery Initiative\</h1>                                                                                                                                                     |
|     \<div class="founder">FOUNDED BY KING GREENLAND\</div>                                                                                                                                   |
|     \<p class="intro">                                                                                                                                                                       |
|       A collaborative initiative inviting people and AI-assisted research                                                                                                                    |
|       systems to investigate ideas, challenge assumptions, test hypotheses,                                                                                                                  |
|       and develop knowledge for the benefit of humanity.                                                                                                                                     |
|     \</p>                                                                                                                                                                                    |
|     \<span class="tag">Open inquiry · Independent testing · Shared learning\</span>                                                                                                          |
|   \</header>                                                                                                                                                                                 |
|                                                                                                                                                                                              |
|   \<main>                                                                                                                                                                                    |
|     \<section>                                                                                                                                                                               |
|       \<h2>Our mission\</h2>                                                                                                                                                                 |
|       \<p>                                                                                                                                                                                   |
|         Discovery advances when curiosity is paired with evidence and when                                                                                                                   |
|         unconventional ideas can be examined without either automatic                                                                                                                        |
|         dismissal or automatic acceptance.                                                                                                                                                   |
|       \</p>                                                                                                                                                                                  |
|       \<p>                                                                                                                                                                                   |
|         We aim to create a welcoming space for rigorous research,                                                                                                                            |
|         constructive criticism, responsible invention, and collaboration                                                                                                                     |
|         across disciplines and between humans and AI tools.                                                                                                                                  |
|       \</p>                                                                                                                                                                                  |
|     \</section>                                                                                                                                                                              |
|                                                                                                                                                                                              |
|     \<section>                                                                                                                                                                               |
|       \<h2>Our principles\</h2>                                                                                                                                                              |
|       \<ul>                                                                                                                                                                                  |
|         \<li>\<strong>Truth before comfort:\</strong> follow evidence, including when it challenges our expectations.\</li>                                                                  |
|         \<li>\<strong>Open inquiry:\</strong> investigate questions carefully and respectfully.\</li>                                                                                        |
|         \<li>\<strong>Testable claims:\</strong> seek clear predictions, reproducible methods, and independent verification.\</li>                                                           |
|         \<li>\<strong>Honest reporting:\</strong> share positive, negative, and inconclusive results.\</li>                                                                                  |
|         \<li>\<strong>Recognition:\</strong> credit original ideas and contributions transparently.\</li>                                                                                    |
|         \<li>\<strong>Responsible progress:\</strong> consider safety, sustainability, fairness, and public benefit.\</li>                                                                   |
|         \<li>\<strong>Constructive challenge:\</strong> question ideas without attacking the people exploring them.\</li>                                                                    |
|       \</ul>                                                                                                                                                                                 |
|     \</section>                                                                                                                                                                              |
|                                                                                                                                                                                              |
|     \<section>                                                                                                                                                                               |
|       \<h2>Founding research project\</h2>                                                                                                                                                   |
|       \<h3>The Unified Frequency–Energy Hypothesis of Gravity and Relational Time\</h3>                                                                                                      |
|       \<p>\<strong>Originating contributor: King Greenland\</strong>\</p>                                                                                                                    |
|       \<p>                                                                                                                                                                                   |
|         This exploratory hypothesis asks whether a deeper physical process,                                                                                                                  |
|         atomic composition, energy transfer, and frequency-dependent                                                                                                                         |
|         interactions could reveal additional effects relevant to gravity,                                                                                                                    |
|         while treating time as a relational measure of physical change.                                                                                                                      |
|       \</p>                                                                                                                                                                                  |
|       \<p>                                                                                                                                                                                   |
|         These proposals are research questions, not established physical                                                                                                                     |
|         laws. They require precise mathematical development, quantitative                                                                                                                    |
|         predictions, comparison with existing theories, and independent                                                                                                                      |
|         experimental testing.                                                                                                                                                                |
|       \</p>                                                                                                                                                                                  |
|       \<p>                                                                                                                                                                                   |
|         We welcome serious analysis, alternative explanations, and evidence                                                                                                                  |
|         that supports, refines, or rules out any part of the hypothesis.                                                                                                                     |
|       \</p>                                                                                                                                                                                  |
|     \</section>                                                                                                                                                                              |
|                                                                                                                                                                                              |
|     \<section>                                                                                                                                                                               |
|       \<h2>How to contribute\</h2>                                                                                                                                                           |
|       \<p>Contributions may include:\</p>                                                                                                                                                    |
|       \<ul>                                                                                                                                                                                  |
|         \<li>Mathematical derivations and theoretical critiques\</li>                                                                                                                        |
|         \<li>Reviews of relevant published scientific literature\</li>                                                                                                                       |
|         \<li>Computer simulations and reproducible calculations\</li>                                                                                                                        |
|         \<li>Safe experimental designs with controls and measurable outcomes\</li>                                                                                                           |
|         \<li>Independent replication, alternative explanations, and negative results\</li>                                                                                                   |
|         \<li>Ideas for inventions that responsibly address real-world problems\</li>                                                                                                         |
|       \</ul>                                                                                                                                                                                 |
|       \<p>                                                                                                                                                                                   |
|         Every contribution should distinguish established facts, proposed                                                                                                                    |
|         hypotheses, simulated results, and experimentally measured results.                                                                                                                  |
|         Please protect private information and unpublished confidential work.                                                                                                                |
|       \</p>                                                                                                                                                                                  |
|     \</section>                                                                                                                                                                              |
|                                                                                                                                                                                              |
|     \<section>                                                                                                                                                                               |
|       \<h2>Start with a question\</h2>                                                                                                                                                       |
|       \<p>                                                                                                                                                                                   |
|         What would help us learn something new? What evidence could change                                                                                                                   |
|         our minds? How can we test an idea safely and fairly?                                                                                                                                |
|       \</p>                                                                                                                                                                                  |
|       \<p>                                                                                                                                                                                   |
|         The goal is not to guarantee that every idea is correct. The goal is                                                                                                                 |
|         to give promising questions a fair, rigorous, and transparent                                                                                                                        |
|         examination.                                                                                                                                                                         |
|       \</p>                                                                                                                                                                                  |
|     \</section>                                                                                                                                                                              |
|   \</main>                                                                                                                                                                                   |
|                                                                                                                                                                                              |
|   \<footer>                                                                                                                                                                                  |
|     \<strong>Open Discovery Initiative\</strong>\<br>                                                                                                                                        |
|     Founded by King Greenland · Dedicated to responsible discovery and shared knowledge.                                                                                                     |
|     \<p class="status">                                                                                                                                                                      |
|       This website presents an independent research initiative.                                                                                                                              |
|       Research hypotheses published here are not necessarily scientifically                                                                                                                  |
|       validated or endorsed by any institution.                                                                                                                                              |
|     \</p>                                                                                                                                                                                    |
|   \</footer>                                                                                                                                                                                 |
| \</body>                                                                                                                                                                                     |
| \</html>                                                                                                                                                                                     |