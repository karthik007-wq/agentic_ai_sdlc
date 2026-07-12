"""Small, explainable requirement-to-engineering workflow.

The program uses three model stages and writes human-readable Markdown files:
1. Requirement Analyst  2. Engineering Planner  3. Validation Reviewer.
"""

from __future__ import annotations

import argparse
import ast
import json
import logging
import os
import re
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from google import genai

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
DEFAULT_REQUIREMENT = "Build a scalable URL shortener service with APIs, persistence, and analytics."
LOGGER = logging.getLogger("agentic-sdlc-system")


def ask_agent(client: genai.Client, role: str, instructions: str) -> str:
    """Ask one agent for a Markdown response, retrying temporary API failures."""
    prompt = f"""You are the {role} in an engineering workflow.
{instructions}
Write a concise Markdown response with useful headings and bullet points.
Do not write source code unless specifically requested."""
    for attempt in range(1, 4):
        try:
            response = client.models.generate_content(model=MODEL, contents=prompt)
            if response.text and response.text.strip():
                return response.text.strip()
            raise ValueError("The model returned an empty response")
        except Exception as error:
            LOGGER.warning("%s attempt %d failed: %s", role, attempt, error)
            if attempt == 3:
                raise RuntimeError(f"{role} failed after three attempts") from error
            time.sleep(2 ** (attempt - 1))
    raise RuntimeError("Unreachable")


def requirement_analysis(client: genai.Client, requirement: str) -> str:
    return ask_agent(client, "Requirement Analyst", f"""
Analyze this requirement:

{requirement}

Explain the intent, functional requirements, non-functional requirements,
ambiguities, assumptions, and whether this is greenfield or brownfield work.
""")


def engineering_plan(client: genai.Client, requirement: str, analysis: str) -> str:
    return ask_agent(client, "Engineering Planner", f"""
Create a practical implementation plan for:

{requirement}

Use this analysis as context:
{analysis}

Include the recommended architecture, APIs or interfaces, data design,
ordered engineering tasks, dependencies, tests, and documentation work.
Keep the plan appropriate for an MVP and clearly mark production follow-ups.
""")


def validation_review(
    client: genai.Client, requirement: str, plan: str, generated_summary: str
) -> str:
    return ask_agent(client, "Validation Reviewer", f"""
Review this proposed solution for:

Requirement: {requirement}

Plan:
{plan}

Generated implementation:
{generated_summary}

Identify risks, trade-offs, missing decisions, validation steps, and whether
the plan and generated implementation are ready for human approval. Be honest
about prototype limitations.
""")


def save(path: Path, title: str, content: str) -> None:
    path.write_text(f"# {title}\n\n{content}\n", encoding="utf-8")


def _parse_generated_package(response: str) -> dict[str, str]:
    """Parse and validate the code package returned by the code-generation agent."""
    candidate = response.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", candidate, re.DOTALL)
    if fenced:
        candidate = fenced.group(1)
    try:
        package = json.loads(candidate)
    except json.JSONDecodeError as error:
        raise ValueError("Code Generator did not return valid JSON") from error

    required = {"application_filename", "application_code", "test_filename", "test_code", "run_instructions"}
    if set(package) != required or not all(isinstance(package[key], str) and package[key].strip() for key in required):
        raise ValueError("Code Generator returned an incomplete code package")

    application = package["application_filename"]
    test = package["test_filename"]
    for filename in (application, test):
        path = Path(filename)
        if path.name != filename or path.suffix != ".py" or not path.stem.isidentifier():
            raise ValueError(f"Unsafe or invalid generated filename: {filename}")
    if application == test or not test.startswith("test_"):
        raise ValueError("Generated package must contain one application file and one test_*.py file")
    try:
        ast.parse(package["application_code"], filename=application)
        ast.parse(package["test_code"], filename=test)
    except SyntaxError as error:
        raise ValueError(f"Generated code has invalid Python syntax: {error}") from error
    return package


def generate_code(client: genai.Client, requirement: str, plan: str, output: Path) -> dict[str, str]:
    """Generate one runnable Python application and one matching test for this requirement."""
    prompt = f"""You are the Code Generator in an engineering workflow.

Requirement:
{requirement}

Approved engineering plan:
{plan}

Create a small but working Python implementation that matches this specific
requirement. Do not reuse a URL-shortener, or any other unrelated template.
Return exactly one JSON object and no Markdown or commentary, with these exact
string keys:
- application_filename: a simple Python filename such as app.py
- application_code: complete runnable Python code
- test_filename: exactly one test_*.py filename
- test_code: complete tests for the generated application
- run_instructions: concise commands to run the application and its test

Use only Python's standard library unless the plan explicitly requires an
installed dependency. The implementation must accept real user input where
appropriate, avoid hard-coded demo results, and print useful output. The test
must match the generated application, be runnable directly, and be compatible
with pytest. Keep the implementation reviewable and clearly state any MVP
limitations in comments or run instructions."""
    for attempt in range(1, 4):
        try:
            response = client.models.generate_content(model=MODEL, contents=prompt)
            if not response.text or not response.text.strip():
                raise ValueError("Code Generator returned an empty response")
            package = _parse_generated_package(response.text)
            break
        except Exception as error:
            LOGGER.warning("Code Generator attempt %d failed: %s", attempt, error)
            if attempt == 3:
                raise RuntimeError("Code Generator failed after three attempts") from error
            time.sleep(2 ** (attempt - 1))
    else:
        raise RuntimeError("Unreachable")
    (output / package["application_filename"]).write_text(package["application_code"], encoding="utf-8")
    (output / package["test_filename"]).write_text(package["test_code"], encoding="utf-8")
    (output / "run_instructions.md").write_text(
        f"# Run Instructions\n\n{package['run_instructions'].strip()}\n", encoding="utf-8"
    )
    return package


def run(requirement: str, output_root: Path, approve: bool) -> Path:
    """Run the three-stage workflow and create a small review package."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY in .env before running")
    client = genai.Client(api_key=api_key)
    output = output_root / datetime.now().strftime("run_%Y%m%d_%H%M%S")
    output.mkdir(parents=True, exist_ok=True)

    # Stage 1: understand the request before making technical decisions.
    LOGGER.info("[1/4] Understanding the requirement")
    analysis = requirement_analysis(client, requirement)
    save(output / "requirement_analysis.md", "Requirement Analysis", analysis)

    # Stage 2: turn understanding into an ordered, reviewable engineering plan.
    LOGGER.info("[2/4] Creating the engineering plan")
    plan = engineering_plan(client, requirement, analysis)
    save(output / "engineering_plan.md", "Engineering Plan", plan)

    # A human remains responsible for approving the plan before code generation
    # and validation review.
    if not approve:
        approval_prompt = (
            "\nEngineering plan created: "
            f"{output / 'engineering_plan.md'}\n"
            "Review this plan before continuing. Answering yes will generate the "
            "starter service and test, then run the validation review. Answering "
            "no stops the workflow; no code or validation report will be created.\n"
            "Approve the engineering plan and continue? [y/N] "
        )
        if input(approval_prompt).strip().lower() not in {"y", "yes"}:
            raise SystemExit("Stopped: engineering plan was not approved.")

    LOGGER.info("[3/4] Generating implementation and one matching test")
    package = generate_code(client, requirement, plan, output)

    # Stage 4: check risks and define how a human should validate the result.
    LOGGER.info("[4/4] Reviewing risks and validation")
    generated_summary = (
        f"Application file: {package['application_filename']}\n"
        f"Test file: {package['test_filename']}\n"
        f"Run instructions: {package['run_instructions']}"
    )
    review = validation_review(client, requirement, plan, generated_summary)
    save(output / "validation_review.md", "Validation Review", review)

    final = f"""# Final Engineering Summary

## Requirement
{requirement}

## What the system did

- Understood the requirement and recorded ambiguity.
- Created an MVP architecture and ordered engineering plan.
- Paused for human approval before generating implementation code.
- Generated one requirement-specific application and one matching test.
- Identified risks and defined validation steps for the implementation.

## Supporting documents

- `requirement_analysis.md`
- `engineering_plan.md`
- `{package['application_filename']}`
- `{package['test_filename']}`
- `run_instructions.md`
- `validation_review.md`

This package is a decision aid. A human engineer must review the generated
implementation before production use.
"""
    (output / "final_report.md").write_text(final, encoding="utf-8")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Agentic software-engineering requirement workflow")
    parser.add_argument("--requirement", default=DEFAULT_REQUIREMENT)
    parser.add_argument("--requirement-file", type=Path)
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    parser.add_argument("--approve", action="store_true", help="Skip the interactive approval prompt")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    if args.requirement_file:
        # File input is convenient for repeatable demos and CI runs.
        requirement = args.requirement_file.read_text(encoding="utf-8").strip()
    elif args.requirement != DEFAULT_REQUIREMENT:
        # Command-line input is convenient for scripts and notebooks.
        requirement = args.requirement
    else:
        # Interactive input is the normal user experience. Enter keeps the default.
        print("\nEnter a software requirement for the engineering workflow.")
        print(f"Press Enter to use the default: {DEFAULT_REQUIREMENT}")
        typed_requirement = input("Requirement: ").strip()
        requirement = typed_requirement or DEFAULT_REQUIREMENT
    result = run(requirement, args.output, args.approve)
    print(f"Completed. Review: {result}")


if __name__ == "__main__":
    main()
