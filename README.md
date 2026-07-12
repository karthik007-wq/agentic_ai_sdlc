# Agentic Software Engineering Workflow

An intelligent requirement-to-code workflow powered by Google Gemini AI. This system automates the software engineering lifecycle by analyzing requirements, creating implementation plans, generating code, and validating solutions—all in a structured, explainable manner.

## Overview

This tool demonstrates agentic AI for software development by orchestrating multiple AI agents working in stages:

1. **Requirement Analyst** - Analyzes the requirement, identifies scope, functional/non-functional requirements, assumptions, and ambiguities
2. **Engineering Planner** - Creates a practical implementation plan with architecture, APIs, data design, and ordered tasks
3. **Code Generator** - Produces working MVP-sized Python application with matching unit tests
4. **Validation Reviewer** - Reviews the solution for risks, trade-offs, and production readiness

All outputs are human-readable Markdown files with clear explanations of decisions and next steps.

## Project Structure

```
.
├── main.py                    # Core workflow orchestration
├── requirements.txt           # Python dependencies
├── .env                      # API configuration (do not commit)
├── sample.env                # Environment template
├── README.md                 # This file
└── outputs/                  # Generated artifacts (per run)
    └── run_YYYYMMDD_HHMMSS/
        ├── app.py                  # Generated application
        ├── test_*.py              # Generated test suite
        ├── requirement_analysis.md # Stage 1 output
        ├── engineering_plan.md     # Stage 2 output (approved)
        ├── run_instructions.md     # Stage 3 output
        ├── final_report.md         # Generated code summary
        └── validation_review.md    # Stage 4 output
```

## Quick Start

### Prerequisites

- Python 3.8+
- Google Gemini API key ([get one here](https://aistudio.google.com/app/apikeys))

### Installation

1. **Clone or download this project:**
   ```bash
   cd agentic_ai_sdlc
   ```

2. **Create a Python virtual environment:**
   ```bash
   python -m venv .venv
   ```

3. **Activate the virtual environment:**
   - **macOS/Linux:**
     ```bash
     source .venv/bin/activate
     ```
   - **Windows (PowerShell):**
     ```powershell
     .venv\Scripts\Activate.ps1
     ```
   - **Windows (Command Prompt):**
     ```cmd
     .venv\Scripts\activate.bat
     ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Configure your API key:**
   ```bash
   cp sample.env .env
   ```
   Then edit `.env` and add your Gemini API key:
   ```
   GEMINI_API_KEY=your_actual_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```

## Usage

### Interactive Mode (Default)

Run with a manual requirement:
```bash
python main.py
```

The program will:
1. Prompt you to enter a requirement (or press Enter to use the default: URL shortener)
2. Generate a requirement analysis
3. Create an engineering plan and ask for your approval
4. If approved: generate code and validation review
5. If declined: stop and save the plan for review
6. Output all results to `outputs/run_YYYYMMDD_HHMMSS/`

### With Requirement File

Use a pre-written requirement:
```bash
python main.py --requirement-file path/to/requirement.txt
```

### Auto-Approve Mode

Skip manual approval steps (useful for demos):
```bash
python main.py --approve
```

### Default Requirement

If no requirement is provided:
```
Build a scalable URL shortener service with APIs, persistence, and analytics.
```

## Workflow Stages

### Stage 1: Requirement Analysis
- **Input:** Raw requirement text
- **Output:** `requirement_analysis.md`
- **Content:** Intent, functional requirements, non-functional requirements, assumptions, ambiguities

### Stage 2: Engineering Plan
- **Input:** Requirement + analysis
- **Output:** `engineering_plan.md`
- **Content:** Recommended architecture, APIs/interfaces, data design, task breakdown, dependencies, tests, docs
- **Gate:** Requires human approval before proceeding

### Stage 3: Code Generation
- **Input:** Requirement + approved plan
- **Output:** `app.py` and `test_*.py`
- **Content:** Complete, runnable Python code with unit tests
- **Note:** MVP-sized and designed for immediate review/iteration

### Stage 4: Validation Review
- **Input:** Requirement + plan + generated code
- **Output:** `validation_review.md` + `final_report.md`
- **Content:** Risk assessment, trade-offs, missing decisions, production readiness evaluation

## Running Generated Code

After a successful workflow run:

1. **Navigate to the output directory:**
   ```bash
   cd outputs/run_20260704_123456  # Use your actual timestamp
   ```

2. **Read the run instructions:**
   ```bash
   cat run_instructions.md
   ```

3. **Run the application:**
   Follow the commands in `run_instructions.md` (varies by generated app)

4. **Run the tests:**
   ```bash
   pytest test_*.py -v
   ```
   Or using the exact test filename:
   ```bash
   python -m pytest test_app.py -q
   ```

## Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `GEMINI_API_KEY` | Google Gemini API key | None | ✓ Yes |
| `GEMINI_MODEL` | Gemini model version | `gemini-2.5-flash` | ✗ No |

Get your API key from: https://aistudio.google.com/app/apikeys

## Code Reading Guide

To understand the system:

1. Start with `run()` function in `main.py` - shows complete workflow orchestration
2. Read the three agent functions:
   - `requirement_analysis()` - Stage 1
   - `engineering_plan()` - Stage 2
   - `validation_review()` - Stage 4
3. Read the `generate_code()` and `_parse_generated_package()` functions - Stage 3

## Key Features

- ✅ **Fully Explainable** - Every decision captured in Markdown
- ✅ **Multi-Stage** - Analysis → Planning → Generation → Validation
- ✅ **Human-in-the-Loop** - Approval gates for plan review
- ✅ **Code Generation** - Full application + tests from requirements
- ✅ **Markdown First** - All outputs are readable, reviewable documents
- ✅ **MVP-Focused** - Generated code is intentionally simple for rapid iteration
- ✅ **Production Review** - Validation stage identifies production readiness gaps

## Limitations & Notes

- Generated code is **MVP-sized** and intended for review/iteration before production
- Code uses **Python standard library only** (unless plan explicitly requires dependencies)
- Single application file + single test file per requirement
- Best suited for greenfield requirements of moderate complexity
- API rate limits apply based on your Gemini API quota

## Dependencies

- **google-genai** (≥1.0.0) - Google Gemini API client
- **python-dotenv** (≥1.0.0) - Environment variable management
- **pytest** (≥8.0.0) - Unit testing framework

## Troubleshooting

### API Key Issues
- Verify `GEMINI_API_KEY` is set in `.env`
- Check key is valid at https://aistudio.google.com/app/apikeys
- Ensure `.env` file exists (not `.env.example`)

### Import Errors
- Ensure virtual environment is activated: `source .venv/bin/activate`
- Reinstall dependencies: `pip install -r requirements.txt`

### Generated Code Errors
- Check `validation_review.md` for identified issues
- Review `engineering_plan.md` for architecture decisions
- All generated code syntax is validated before output

## Security

- **Do not commit `.env`** - it contains your API key
- Use `.gitignore` (included) to prevent accidental key leakage
- Keep `sample.env` as a template reference only

## Example Output

A typical workflow generates:
```
outputs/run_20260704_153022/
├── requirement_analysis.md    (1.2 KB)
├── engineering_plan.md        (3.4 KB)
├── app.py                     (2.1 KB)
├── test_app.py                (1.8 KB)
├── run_instructions.md        (0.9 KB)
├── final_report.md            (1.5 KB)
└── validation_review.md       (2.7 KB)
```

## License

MIT (or your preferred license)

## Support

For issues or questions:
1. Check output Markdown files for detailed reasoning
2. Review `validation_review.md` for known limitations
3. Verify API configuration and rate limits

---

**Built with:** Google Gemini AI | Python 3.8+ | Agentic Architecture
