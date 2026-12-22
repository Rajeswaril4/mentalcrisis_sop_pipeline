"""Integration tests verifying the Gradio frontend mounts and communicates strictly via ApiClient."""
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_full_app
from tests.helpers import tmpdir
from ui.api_client import ApiClient


def test_gradio_dashboard_mounts_and_api_client_drives_full_workflow():
    with tmpdir() as tmp:
        app = create_full_app(db_path=Path(tmp) / "ui.db", output_root=Path(tmp) / "out")
        http = TestClient(app)
        home = http.get("/")
        assert home.status_code == 200
        assert "Crisis SOP" in home.text

        api = ApiClient(app=app)
        proj = api.create_project(
            {
                "project_name": "UI Integration Campus",
                "sop_title": "UI Integration SOP",
                "organization_type": "University",
                "jurisdiction": "UNSPECIFIED",
                "sop_scope": "Synthetic scenario driven via ApiClient.",
                "mock_mode": True,
                "synthetic": True,
            }
        )
        started = api.run_pipeline({"project_id": proj["project_id"], "require_human_approval": True})
        eid = started["execution_id"]
        app.state.service.wait_for_execution(eid, timeout=20)

        st = api.get_status(eid)
        assert st["status"] == "AWAITING_HUMAN_REVIEW"

        api.approve_execution(eid, "UI Reviewer", "Approved in UI test")
        app.state.service.wait_for_execution(eid, timeout=20)

        res = api.get_results(eid)
        assert res["status"] == "COMPLETED"
        doc_id = res["document"]["document_id"]
        pdf_file = api.download_document_to_temp(doc_id, "pdf")
        assert Path(pdf_file).exists() and Path(pdf_file).stat().st_size > 500


def test_render_helpers_escape_and_group_workflow_lanes():
    from ui.app import LANES, STAGE_ORDER, _badge, _nav_updates, _render_logs_html, _render_progress_and_dag_html

    # every real stage appears in exactly one lane, plus the human gate
    lane_ids = [i for _, _, ids in LANES for i in ids]
    assert sorted(i for i in lane_ids if i != "gate") == sorted(k for k, _ in STAGE_ORDER)
    assert lane_ids.count("gate") == 1

    assert "&lt;script&gt;" in _badge("PENDING", "<script>")
    assert "Human approval" in _render_progress_and_dag_html({"human_review_status": "PENDING"}, [])
    assert "&lt;b&gt;" in _render_logs_html([{"level": "info", "message": "<b>x</b>"}])
    assert [u["elem_classes"] for u in _nav_updates(1)][1] == ["nav-btn", "nav-btn-active"]


def test_review_requires_named_reviewer_and_reject_reason():
    import gradio as gr
    from ui.app import build_ui

    with tmpdir() as tmp:
        app = create_full_app(db_path=Path(tmp) / "r.db", output_root=Path(tmp) / "out")
        demo = build_ui(ApiClient(app=app))
        fns = {f.fn.__name__: f.fn for f in demo.fns.values() if f.fn}
        assert "name" in fns["_approve_review"]("exec-x", "", "").lower()
        assert "reason" in fns["_reject_review"]("exec-x", "A. Reviewer", "").lower()
        validation_report = {
            "validation_score": 90,
            "rubric_threshold": 95,
            "passed": False,
            "rubric_results": [{
                "chapter_id": "triage",
                "score": 90,
                "max_score": 100,
                "passed": False,
                "errors": [],
                "criteria": [{
                    "name": "Purpose Clarity",
                    "score": 0,
                    "max_score": 10,
                    "passed": False,
                    "note": "Purpose missing",
                    "recommendation": "Describe purpose and limits.",
                }],
            }],
            "audit_report": {
                "rubric_threshold": 95,
                "rubric_target_score": 100,
                "avg_chapter_rubric_score": 90,
                "all_chapters_meet_threshold": False,
                "all_chapters_meet_target": False,
                "chapter_audits": [{
                    "chapter_id": "triage",
                    "rubric_score": 90,
                    "rubric_max_score": 100,
                    "approved": False,
                    "verdict": "NEEDS_RAG_RECHECK",
                    "confidence": 0.9,
                    "strengths": [{"criterion": "Human Review Safeguard", "evidence": "human_review_required=true"}],
                    "improvements": [{
                        "criterion": "Purpose Clarity",
                        "points_lost": 10,
                        "recommendation": "Describe purpose and limits.",
                    }],
                    "rag_sources": [],
                    "issues": [],
                }],
            },
        }
        _, review_html, _, _ = fns["_load_review"](
            "exec-x", {"validation_report": validation_report, "status": "FAILED"}
        )
        assert "Per-chapter rubric marks and evidence" in review_html
        assert "Purpose Clarity" in review_html
        assert "Human Review Safeguard" in review_html
        assert "10 points lost" in review_html
        assert isinstance(gr.skip(), object)
