# Scoring methodology and honest limits

Nothing here is a validated psychometric or hiring instrument. Scores are transparent heuristics intended for self-guided practice. Every score shown in the UI is computed from the stored inputs described below — no random or placeholder numbers.

## Resume completeness (0–100)
Weighted presence checks: contact 15, summary 10, education 15, experience 15, projects 15, skills 15, certifications 8, achievements 7 (see `app/ml/resume_parser/analysis.py`). It also reports the share of bullet points that start with an action verb or contain a number. It measures **how complete the document is**, not how good the candidate is.

## Skill extraction
A curated taxonomy of 83 skills with aliases. Matching is word-boundary based with case rules (e.g. "Go", "R", "C" need exact case or list context; "Excel" the verb is excluded). Each hit carries confidence (from where it appears: skills section, project, experience) and an *estimated* level 1–4 from simple evidence rules: 1 = listed only, 2 = used once, 3 = used repeatedly, 4 = explicit experience claim. Levels are heuristic and the student can correct them.

## Job match score
`score = 0.45·required-skill coverage + 0.15·optional coverage + 0.25·semantic similarity + 0.15·TF-IDF similarity` (weights configurable via `MATCH_WEIGHT_*`; users can also adjust them per query in the UI). The API returns every component, matched/missing skills and an explanation. Semantic similarity uses Sentence-Transformers (`all-MiniLM-L6-v2`) when installed and downloadable; otherwise it falls back to LSA (TruncatedSVD over TF-IDF), and on very small corpora to plain TF-IDF. **A match score is not a hiring probability**; the API response carries a disclaimer.

## Skill gap
For a target job (or role family) each skill's required minimum level is compared with the user's level: *possessed* (level ≥ minimum), *improve* (has the skill but below the minimum) or *missing*. A priority score from importance, required/optional and gap size ranks the gaps (high / medium / low). The coverage figure credits *improve* skills proportionally to user level ÷ minimum level.

## Learning roadmap
Missing/to-improve skills are ordered by prerequisites (topological sort over the taxonomy), grouped into stages, and laid out week by week using each skill's `est_hours` and the student's hours per week. Resources come only from the curated `learning_resources` table; if a skill has no resource the task says so instead of inventing one. Hours are estimates. Completing a task credits the skill with `source = roadmap`.

## Mock interview evaluation
Per answer, five rubric criteria (relevance, technical correctness, completeness, clarity, problem solving) are scored 0–100 with category-specific weights. Key evidence: coverage of the question's key-point keywords (stemmed), similarity to the reference answer, length and structure heuristics, STAR-structure cues for behavioural questions. Feedback names the matched and missed key points. If `LLM_*` variables are set, an optional LLM pass can add narrative feedback; the core works without it. **It is a practice aid, not a validated assessment of interview ability**; it can reward keyword coverage over genuine insight.

## Career readiness
`0.30·skill coverage + 0.20·learning progress + 0.20·interview performance (avg of last 3) + 0.15·project completion + 0.15·resume completeness`. Components with no data score 0 and are flagged "no data yet" rather than hidden. One snapshot per day is stored for the trend chart.

## Resume improver
Only deterministic, safe rewrites: flag first-person/weak phrasing, missing action verbs, missing measurable results. Suggested text uses `[bracketed placeholders]` for facts only the student knows (numbers, tools); such a suggestion cannot be accepted until the placeholder is replaced. Missing job keywords are shown as "tick only if you genuinely have this skill". The PDF contains only the student's original content plus the edits they accepted.

## Known limits
- Heuristic NLP; unusual resume layouts (multi-column, graphics-heavy) can parse imperfectly. Scanned PDFs need OCR, which is not included.
- The skill taxonomy covers 83 skills; anything outside it is not detected.
- Seeded jobs are **fictional samples** (flagged `is_sample`), not live vacancies.
- Learning resources are official-documentation URLs curated at build time; use `python -m app.scripts.verify_resources` to check reachability.
