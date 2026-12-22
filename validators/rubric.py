"""Rubric validation of generated SOP chapters."""
from schemas.validation import validate_against

CHAPTER_SCHEMA = {
    "id": "str", "title": "str", "purpose": "str",
    "steps": "list[dict]", "checklist": "list[str]", "decision_table": "list[dict]",
    "references": "list[str]", "jurisdiction_placeholders": "list[str]",
    "human_review_required": "bool", "claims": "?list[dict]",
}
STEP_SCHEMA = {"step": "str", "owner": "str", "human_approval_required": "bool"}
ROW_SCHEMA = {"condition": "str", "risk_level": "str", "action": "str",
              "escalate_to": "str", "human_decision_required": "bool"}
RISK_LEVELS = {"low", "moderate", "high", "unknown"}

RUBRIC_CRITERIA = [
    {
        "name": "Schema & Metadata",
        "max_score": 15.0,
        "full_credit": "All required chapter fields are present with the expected types.",
    },
    {
        "name": "Purpose Clarity",
        "max_score": 10.0,
        "full_credit": "The purpose is at least 10 non-whitespace characters; describe its real scope and limits, not filler.",
    },
    {
        "name": "Procedure Steps & Ownership",
        "max_score": 20.0,
        "full_credit": "At least one step has step text, an owner, and human_approval_required.",
    },
    {
        "name": "Decision Table & Risk Coverage",
        "max_score": 20.0,
        "full_credit": "At least one row has condition, a supported risk_level, action, escalate_to, and human_decision_required.",
    },
    {
        "name": "Actionable Checklist",
        "max_score": 10.0,
        "full_credit": "At least one checklist item is a non-empty string and expresses an action to verify.",
    },
    {
        "name": "Human Review Safeguard",
        "max_score": 15.0,
        "full_credit": "human_review_required is true; high-risk and uncertain decisions remain with a human.",
    },
    {
        "name": "Citation Grounding",
        "max_score": 10.0,
        "full_credit": "At least one reference ID exists in the supplied, non-rejected source registry.",
    },
]
RUBRIC_POINTS = {item["name"]: item["max_score"] for item in RUBRIC_CRITERIA}

CHAPTER_FOCUS = {
    "purpose_scope": "Make the intended setting, users, inclusion/exclusion boundaries, limitations, and jurisdiction placeholders explicit.",
    "roles": "Assign each action to a role, identify backup/authority boundaries, and avoid assigning unqualified clinical decisions.",
    "recognition": "Describe observable concerns and factual reporting; avoid diagnosis, unsupported indicators, and assumptions.",
    "triage": "Show priority decision points, an uncertainty route, and human ownership; do not invent clinical thresholds.",
    "escalation": "Show escalation levels, responsible roles, fallback when a contact is unavailable, and who decides next steps.",
    "handoff": "Cover factual/minimum-necessary records, receiving-role acknowledgement, open actions, and secure storage.",
    "privacy": "Cover access, minimum-necessary sharing, retention placeholders, and counsel review where jurisdiction-specific law applies.",
    "review": "Cover qualified approval, role-holder training, post-use learning, review ownership, and version control.",
}

_CHAPTER_FIELDS = (
    "id, title, purpose, steps, checklist, decision_table, references, "
    "jurisdiction_placeholders, human_review_required; claims is optional"
)


def rubric_generation_guidance(chapter_id: str) -> str:
    """Return generation instructions derived from the same weighted rubric used to score chapters."""
    criteria = "\n".join(
        f"- {item['name']} ({int(item['max_score'])} points): {item['full_credit']}"
        for item in RUBRIC_CRITERIA
    )
    focus = CHAPTER_FOCUS.get(
        chapter_id,
        "Address the chapter's stated purpose with clear role ownership, decision points, and safe escalation.",
    )
    return (
        "AUDIT RUBRIC (100 points total; these are the exact structural scoring rules):\n"
        f"{criteria}\n"
        f"Required chapter fields: {_CHAPTER_FIELDS}.\n"
        f"Chapter-specific content focus: {focus}\n"
        "Write concise, usable, internally consistent instructions. Use only supplied source IDs; "
        "never invent citations, legal obligations, clinical thresholds, or response timeframes. "
        "Use explicit placeholders for unknown requirements. A high score is not clinical, legal, "
        "or publication approval; preserve qualified human review."
    )


def validate_chapter(ch: dict, registry_ids: set) -> list:
    errs = validate_against(ch, CHAPTER_SCHEMA)
    if errs:
        return errs
    if not ch["purpose"].strip():
        errs.append("purpose is empty")
    if not ch["steps"]:
        errs.append("no procedure steps")
    if not ch["checklist"]:
        errs.append("no checklist items")
    if not ch["decision_table"]:
        errs.append("no decision table rows")
    for i, s in enumerate(ch["steps"], 1):
        errs += [f"step {i}: {e}" for e in validate_against(s, STEP_SCHEMA)]
    for i, r in enumerate(ch["decision_table"], 1):
        errs += [f"decision row {i}: {e}" for e in validate_against(r, ROW_SCHEMA)]
        if isinstance(r, dict) and r.get("risk_level") not in RISK_LEVELS:
            errs.append(f"decision row {i}: invalid risk_level '{r.get('risk_level')}'")
    if ch["human_review_required"] is not True:
        errs.append("human_review_required must be true")
    for ref in ch["references"]:
        if ref not in registry_ids:
            errs.append(f"unknown source reference '{ref}'")
    if not ch["references"]:
        errs.append("no source references")
    return errs


def validate_set(chapters: list, planned_ids: list) -> list:
    errs = []
    ids = [c.get("id") for c in chapters]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        errs.append(f"duplicate chapter ids: {sorted(dup)}")
    missing = [i for i in planned_ids if i not in ids]
    if missing:
        errs.append(f"planned chapters not generated: {missing}")
    return errs


def score_chapter(ch: dict, registry_ids: set) -> dict:
    """Compute a detailed per-chapter rubric score (0-100) across 7 quality criteria."""
    errs = validate_chapter(ch, registry_ids)
    criteria: list[dict] = []

    def add(
        name: str,
        max_pts: float,
        passed: bool,
        note: str,
        recommendation: str,
        earned: float | None = None,
    ):
        pts = max_pts if passed else (0.0 if earned is None else max(0.0, min(max_pts, earned)))
        item = {
            "name": name,
            "score": round(pts, 1),
            "max_score": max_pts,
            "passed": bool(passed),
            "note": note,
            "points_lost": round(max_pts - pts, 1),
        }
        if passed:
            item["strength"] = note
        else:
            item["recommendation"] = recommendation
        criteria.append(item)

    schema_errs = validate_against(ch, CHAPTER_SCHEMA)
    add(
        "Schema & Metadata",
        RUBRIC_POINTS["Schema & Metadata"],
        not schema_errs,
        "All required fields present" if not schema_errs else "; ".join(schema_errs[:3]),
        f"Provide the required chapter fields with the expected types: {_CHAPTER_FIELDS}.",
    )

    purpose = str(ch.get("purpose") or "").strip() if isinstance(ch.get("purpose"), str) else ""
    add(
        "Purpose Clarity",
        RUBRIC_POINTS["Purpose Clarity"],
        len(purpose) >= 10,
        f"Purpose length: {len(purpose)} chars" if len(purpose) >= 10 else "Purpose is missing or too brief",
        "Write a meaningful purpose of at least 10 non-whitespace characters and state the chapter's scope and limits.",
    )

    steps = ch.get("steps") if isinstance(ch.get("steps"), list) else []
    bad_steps = [i for i, s in enumerate(steps, 1) if validate_against(s, STEP_SCHEMA)]
    steps_ok = bool(steps) and not bad_steps
    add(
        "Procedure Steps & Ownership",
        RUBRIC_POINTS["Procedure Steps & Ownership"],
        steps_ok,
        f"{len(steps)} valid step(s) with owners" if steps_ok else (
            "No procedure steps" if not steps else f"Invalid step schema at positions {bad_steps[:3]}"
        ),
        "Add at least one ordered step with step text, an accountable owner, and human_approval_required.",
        earned=10.0 if (steps and bad_steps) else 0.0,
    )

    drows = ch.get("decision_table") if isinstance(ch.get("decision_table"), list) else []
    bad_rows = [
        i for i, r in enumerate(drows, 1)
        if not isinstance(r, dict) or validate_against(r, ROW_SCHEMA) or r.get("risk_level") not in RISK_LEVELS
    ]
    rows_ok = bool(drows) and not bad_rows
    add(
        "Decision Table & Risk Coverage",
        RUBRIC_POINTS["Decision Table & Risk Coverage"],
        rows_ok,
        f"{len(drows)} valid decision row(s)" if rows_ok else (
            "No decision table rows" if not drows else f"Invalid decision row(s) at positions {bad_rows[:3]}"
        ),
        "Add at least one complete decision row and use only low, moderate, high, or unknown risk levels.",
        earned=10.0 if (drows and bad_rows) else 0.0,
    )

    checklist = ch.get("checklist") if isinstance(ch.get("checklist"), list) else []
    chk_ok = bool(checklist) and all(isinstance(x, str) and x.strip() for x in checklist)
    add(
        "Actionable Checklist",
        RUBRIC_POINTS["Actionable Checklist"],
        chk_ok,
        f"{len(checklist)} checklist item(s)" if chk_ok else "Checklist missing or empty",
        "Add at least one non-empty, actionable checklist item.",
    )

    hr_ok = ch.get("human_review_required") is True
    add(
        "Human Review Safeguard",
        RUBRIC_POINTS["Human Review Safeguard"],
        hr_ok,
        "human_review_required=true" if hr_ok else "human_review_required must be true",
        "Set human_review_required to true and keep high-risk/uncertain decisions with a human.",
    )

    refs = ch.get("references") if isinstance(ch.get("references"), list) else []
    unknown_refs = [r for r in refs if not isinstance(r, str) or r not in registry_ids]
    refs_ok = bool(refs) and not unknown_refs
    add(
        "Citation Grounding",
        RUBRIC_POINTS["Citation Grounding"],
        refs_ok,
        f"{len(refs)} grounded source reference(s)" if refs_ok else (
            "No source references" if not refs else f"Unknown references: {', '.join(str(ref) for ref in unknown_refs[:3])}"
        ),
        "Cite at least one allowed source ID from the supplied registry; do not fabricate or promote unverified sources.",
    )

    total = round(sum(c["score"] for c in criteria), 1)
    max_total = round(sum(c["max_score"] for c in criteria), 1)
    strengths = [
        {"criterion": c["name"], "evidence": c["strength"], "score": c["score"], "max_score": c["max_score"]}
        for c in criteria
        if c.get("passed")
    ]
    improvements = [
        {
            "criterion": c["name"],
            "score": c["score"],
            "max_score": c["max_score"],
            "points_lost": c["points_lost"],
            "evidence": c["note"],
            "recommendation": c["recommendation"],
        }
        for c in criteria
        if not c.get("passed")
    ]
    return {
        "chapter_id": ch.get("id", "?"),
        "title": ch.get("title", ch.get("id", "?")),
        "score": total,
        "max_score": max_total,
        "passed": not errs,
        "errors": errs,
        "criteria": criteria,
        "strengths": strengths,
        "improvements": improvements,
    }
