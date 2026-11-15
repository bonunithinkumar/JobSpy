#!/bin/bash
source .venv/bin/activate
export PYTHONPATH=.

echo -e "\n=== 1. RUNNING TESTS ==="
pytest tests/

echo -e "\n=== 3. MANUAL PROJECT CREATION (CRUD Create) ==="
# Provide inputs for the 6 required fields, and then hit enter for all optional ones
echo -e "My Manual Project\nProblem\nSolution\nPython, SQLite\nProcedure\nResults\n\n\n\n\n\n\n\n\n\n\n\n" | python -m src.cli.main add

echo -e "\n=== 5/6/7. RUN LLM EXTRACTION & REJECT (Draft not stored) ==="
# Extracted from sample_resume.txt. We reject the first draft (R), reject the second (R) to show they aren't saved.
echo -e "R\nR\n" | python -m src.cli.main extract data/uploads/sample_resume.txt

echo -e "\n=== 8. RUN LLM EXTRACTION & APPROVE ==="
# Approve the first draft (A), Edit the second draft (E), then approve it (A).
# Wait, for the second one, edit prompts all fields. Let's just Approve both for simplicity, or just Approve the first, Reject the second.
echo -e "A\nA\n" | python -m src.cli.main extract data/uploads/sample_resume.txt

echo -e "\n=== 2. LIST PROJECTS (CRUD Read) ==="
python -m src.cli.main list

echo -e "\n=== 9. EDITING A SAVED PROJECT ==="
# Edit project 1
echo -e "Updated Project Name\n\n\n\n\n\n" | python -m src.cli.main edit 1

echo -e "\n=== 10. LIST PROJECTS (CRUD Read) ==="
python -m src.cli.main list

echo -e "\n=== 11. DELETING A PROJECT ==="
python -m src.cli.main delete 1

echo -e "\n=== 12. FINAL LIST ==="
python -m src.cli.main list

