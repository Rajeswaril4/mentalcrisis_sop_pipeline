# Crisis SOP Pipeline
 
A multi-agent web application that drafts **Mental Wellness Crisis Response Standard Operating Procedures (SOPs)** from synthetic scenarios.
 
> **Safety notice:** All output is draft guidance that needs qualified human review. This is not an emergency service, gives no diagnosis or treatment advice, and never contacts anyone. Use synthetic data only.
 
## Features
 
- Nine specialised agents run in a dependency-based workflow
- FastAPI backend and Gradio dashboard
- Human approval gate before QA, documentation and release
- Internal 100-point rubric with chapter audit and regeneration
- Source registry with verification status
- Immediate-danger step and a separate publication gate
- SQLite persistence with version history
- Markdown, JSON and PDF export
- Offline mock mode, with Gemini and OpenRouter support
 
## Architecture
 
```text
Requirements + Research
        ↓
Architect → Generation → Safety → Validation
        ↓
   Human review (approve / reject)
        ↓
QA → Documentation → Release
```
 
## Project structure
 
```text
agents/        Specialised agents
api/           FastAPI application
ui/            Gradio dashboard
web/           Lightweight local web dashboard
orchestrator/  Workflow management
providers/     LLM providers and privacy guard
validators/    Rubric, citation, safety and publication checks
generators/    Markdown and PDF rendering
research/      Source registry, emergency and publication settings
database/      SQLite schema and migrations
data/          Synthetic scenarios (university, workplace, helpline)
tests/         Automated tests
docs/          Manuals and reports
```
 
## Quick start
 
Requires Python 3.11 or later.
 
```bash
git clone https://github.com/Rajeswaril4/mentalcrisis_sop_pipeline.git
cd mentalcrisis_sop_pipeline
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m cli.main init-db
python app.py
```
 
Open http://127.0.0.1:8000. No API key is needed in mock mode.
 
## Command line
 
```bash
python -m cli.main run --run-id my-run-1     # run the pipeline (mock)
python -m cli.main demo                      # run all synthetic scenarios
python -m cli.main serve                     # API and dashboard
python -m cli.main list-runs                 # list previous runs
python -m cli.main --help                    # all commands
```
 
## Using real models
 
Create a `.env` file in the project root. Never commit it.
 
```dotenv
GEMINI_API_KEY=your-gemini-key
 
AUDIT_PROVIDER=openrouter
AUDIT_MODEL=deepseek/deepseek-chat
OPENROUTER_API_KEY=your-openrouter-key
 
# Optional
QDRANT_URL=
QDRANT_API_KEY=
QDRANT_COLLECTION=crisis_sop_evidence
```
 
```bash
python -m cli.main run --provider gemini --run-id real-run-1
```
 
A real run sends scenario and SOP text to the selected providers. The privacy scan can miss personal data.
 
## Immediate-danger settings
 
Fill in `research/emergency.json`: acting role, backup role, after-hours cover, emergency number, crisis line and who verified them. The check fails while a field is empty.
 
## Publication check
 
```bash
python -m validators.publish_gate <validation_report.json> <final_sop.json>
```
 
The gate lists what blocks publication, including unverified sources, a mock auditor, missing publication evidence (`research/publication.json`) and incomplete emergency settings.
 
## Scoring
 
Chapters are scored out of 100 on structure and completeness, such as metadata, purpose, step ownership, decision table, checklist, human review and citations. The default threshold is 95.
 
**A high score does not show clinical accuracy, legal compliance or publisher approval.** Check the `publishable` result and have a qualified person review the SOP.
 
## Testing
 
```bash
pytest -q
```
 
## Limitations
 
- Sources need human verification before claims can be relied on
- Mock mode does not assess content quality
- Legal and clinical obligations are not asserted
- Output is for drafting and demonstration, not live crisis use
 
## Documentation
 
See [`docs/`](docs/) for architecture, operator, developer, testing and troubleshooting guides.
 