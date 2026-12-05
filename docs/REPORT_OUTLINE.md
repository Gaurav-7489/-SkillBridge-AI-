# Final-year report outline (BCA — AI/ML)

Use this as the skeleton. Sections marked **[Your input]** need your own findings; nothing below contains invented results, user studies or citations.

1. **Title page, certificate, declaration, acknowledgements** **[Your input]**
2. **Abstract** — problem, approach (hybrid matching, rubric evaluation), what was built and tested (63 backend + 16 frontend tests).
3. **Introduction** — motivation (students lack feedback on resume–job fit), objectives, scope, out-of-scope (hiring prediction, OCR).
4. **Literature survey** **[Your input]** — survey resume parsing, TF-IDF/LSA, sentence embeddings, skill-gap and recommender work. Cite only papers you have read.
5. **Requirement analysis** — functional (11 modules; see REQUIREMENTS_CHECKLIST.md), non-functional (security, accessibility, responsiveness, no paid APIs), actors (student, admin), use cases.
6. **System design** — architecture, ER diagram, data-flow diagrams (docs/ARCHITECTURE.md), API design (docs/openapi.json), UI wireframes (screenshots).
7. **Methodology** — resume parsing rules, skill taxonomy, hybrid match formula, gap model, roadmap ordering, interview rubric, readiness score (docs/METHODOLOGY.md).
8. **Implementation** — technology choices and why, module walkthroughs, security measures, challenges (e.g. LSA fallback on tiny corpora, case-sensitive short skills like "Go"/"R", false "Excel" verb).
9. **Testing** — unit, API/integration (real PostgreSQL), frontend, manual E2E. Report the real counts; describe what was *not* tested (SBERT weights, Docker build, SMTP, link checks).
10. **Evaluation** **[Your input]** — if you want accuracy claims, build a small labelled set of real (consented/anonymised) resumes, measure skill-extraction precision/recall and report it with the sample size. Do not report numbers you did not measure.
11. **Results & screenshots** — each module.
12. **Limitations & ethics** — heuristic scores, bias risk of keyword matching, privacy of resumes, not a hiring decision tool.
13. **Conclusion & future work** — SBERT fine-tuning, OCR, more taxonomy, real job feeds with licences, LLM feedback, route-level code splitting.
14. **References** **[Your input]**; **Appendices** — API list, sample outputs, test logs.
