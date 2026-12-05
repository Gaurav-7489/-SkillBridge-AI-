"""Personalised learning-roadmap generation (pure function, no DB access).

Algorithm
1. Order the skills to learn: prerequisites first (topological), then easier before harder, then
   higher gap priority first.
2. Time needed per skill = catalogue estimate (est_hours) x factor (1.0 missing / 0.5 improve), scaled
   by the learner's experience level.
3. Stage = beginner / intermediate / advanced from skill difficulty, never earlier than prerequisites.
4. Each skill becomes study tasks (one per topic), up to two resource tasks (ONLY resources that exist
   in the curated catalogue), a practice exercise and, per stage, one mini-project.
5. Tasks are laid out sequentially against the weekly study budget to assign week numbers.
"""
import math

STAGES = ["beginner", "intermediate", "advanced"]
LEVEL_FACTOR = {"fresher": 1.15, "junior": 1.0, "mid": 0.85}


def _stage_idx(difficulty: int) -> int:
    return 0 if difficulty <= 2 else 1 if difficulty == 3 else 2


def order_skills(items: list[dict]) -> list[dict]:
    by_slug = {i["slug"]: i for i in items}
    pending = sorted(items, key=lambda i: (i["difficulty"], -i["priority_score"]))
    ordered: list[dict] = []
    done: set[str] = set()
    while pending:
        progressed = False
        for it in list(pending):
            deps = [p for p in it.get("prerequisites", []) if p in by_slug]
            if all(d in done for d in deps):
                ordered.append(it)
                done.add(it["slug"])
                pending.remove(it)
                progressed = True
        if not progressed:  # cyclic / unresolved - append the rest
            ordered.extend(pending)
            break
    return ordered


def generate_plan(gap_items: list[dict], resources: dict[int, list[dict]], hours_per_week: int, experience_level: str = "fresher") -> dict:
    hours_per_week = max(2, min(60, hours_per_week))
    factor_lvl = LEVEL_FACTOR.get(experience_level, 1.0)
    ordered = order_skills(gap_items)
    stage_of: dict[str, int] = {}
    for it in ordered:
        s = _stage_idx(it["difficulty"])
        for p in it.get("prerequisites", []):
            if p in stage_of:
                s = max(s, stage_of[p])
        stage_of[it["slug"]] = s
    ordered.sort(key=lambda i: stage_of[i["slug"]])  # stable: keeps prerequisite order within a stage

    tasks: list[dict] = []
    stage_skills: dict[int, list[str]] = {0: [], 1: [], 2: []}
    cum = 0.0
    pos = 0

    def add(stage, skill_id, ttype, title, desc, hours, resource_id=None):
        nonlocal cum, pos
        hours = round(max(0.5, hours), 1)
        week = int(cum // hours_per_week) + 1
        pos += 1
        tasks.append({
            "stage": STAGES[stage], "week": week, "position": pos, "skill_id": skill_id, "resource_id": resource_id,
            "task_type": ttype, "title": title, "description": desc, "est_hours": hours,
        })
        cum += hours

    def flush_project(stage):
        names = stage_skills[stage]
        if not names:
            return
        uniq = list(dict.fromkeys(names))[:4]
        add(stage, None, "project", f"Mini-project: combine {', '.join(uniq)}",
            f"Build and publish a small project on GitHub that uses {', '.join(uniq)}. Write a README explaining what it does, "
            "how to run it and what you learned. Only list these skills on your resume once you have genuinely used them.", 6)

    current_stage = 0
    for it in ordered:
        st = stage_of[it["slug"]]
        while current_stage < st:
            flush_project(current_stage)
            current_stage += 1
        total = max(4.0, it["est_hours"] * (1.0 if it["status"] == "missing" else 0.5) * factor_lvl)
        topics = it.get("topics") or [f"Core concepts of {it['name']}"]
        res = resources.get(it["skill_id"], [])[:2]
        study_h = total * 0.55 / len(topics)
        for t in topics:
            add(st, it["skill_id"], "study", f"{it['name']}: {t}", f"Study '{t}' and take notes in your own words.", study_h)
        for r in res:
            add(st, it["skill_id"], "resource", f"{r['title']} ({r['provider']})", f"Work through this {r['resource_type']}: {r['url']}", total * 0.15 / max(len(res), 1), r["id"])
        ex_topics = ", ".join(topics[:3])
        add(st, it["skill_id"], "practice", f"Practice: {it['name']} exercises",
            f"Write 5 small exercises that apply {ex_topics}. Solve them without copying, then review your solutions.", total * 0.30)
        stage_skills[st].append(it["name"])
    while current_stage <= max(stage_of.values(), default=0):
        flush_project(current_stage)
        current_stage += 1

    total_hours = round(sum(t["est_hours"] for t in tasks), 1)
    return {"tasks": tasks, "total_hours": total_hours, "total_weeks": max(1, math.ceil(total_hours / hours_per_week)) if tasks else 0}
