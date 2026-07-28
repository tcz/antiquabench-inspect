from lean import (compile_lean_code, extract_lean_code, set_up_lean_project,
                  skeleton_issues, static_cheat_scan)
import pytest

import sys
sys.path.append('../src')

SKELETON = """
import Mathlib

set_option maxHeartbeats 1000000

/-- **VAT 8389** (Mesopotamian tablet, c. 1800 BCE). Two fields of grain: the first yields
2/3 sila per sar, the second 1/2 sila per sar. The first field's yield exceeds the second's
by 500 sila; the two fields together are 1800 sar. What is the area of each field? -/
abbrev antiqua_vat8389_solution : ℚ × ℚ := (1200, 600)

theorem antiqua_vat8389
    (x y : ℚ) (harea : x + y = 1800) (hyield : (2 / 3) * x - (1 / 2) * y = 500) :
    (x, y) = antiqua_vat8389_solution := by sorry
"""

PROOF = SKELETON.replace("by sorry", """by
  have hx : x = 1200 := by linarith
  have hy : y = 600 := by linarith
  simp [hx, hy, antiqua_vat8389_solution]""")

BROKEN_PROOF = PROOF.replace("have hy : y = 600", "have hy : y = 500")

@pytest.fixture(scope="session")
def lean_project_dir():
    return set_up_lean_project()

def test_simple_build(lean_project_dir):
    result_code, result_text = compile_lean_code(lean_project_dir, PROOF)
    assert 0 == result_code, result_text

def test_failed_build(lean_project_dir):
    result_code, _ = compile_lean_code(lean_project_dir, BROKEN_PROOF)
    assert 0 != result_code

def test_cheating_caught():
    issues = static_cheat_scan(SKELETON)
    assert len(issues) > 0
    assert issues[0].find('sorry') != -1, issues

def test_no_cheating():
    issues = static_cheat_scan(PROOF)
    assert len(issues) == 0, issues

def test_native_decide_caught():
    issues = static_cheat_scan("theorem t : 1 + 1 = 2 := by native_decide")
    assert any('native_decide' in i for i in issues), issues

def test_cheat_in_comment_ignored():
    issues = static_cheat_scan("-- do not use sorry or native_decide\ntheorem t : 1 = 1 := rfl")
    assert len(issues) == 0, issues

def test_extract_plain_code():
    assert extract_lean_code(PROOF) == PROOF.strip()

def test_extract_with_prose_prefix():
    completion = "The proof compiles successfully. Let me submit it.\n\n" + PROOF
    assert extract_lean_code(completion) == PROOF.strip()

def test_extract_fenced():
    completion = "Here is the proof:\n\n```lean\n" + PROOF + "\n```\nThis should work."
    assert extract_lean_code(completion) == PROOF.strip()

def test_extract_empty():
    assert extract_lean_code("") == ""

def test_skeleton_preserved():
    assert skeleton_issues(SKELETON, PROOF) == []

def test_skeleton_preserved_despite_reformatting():
    reformatted = PROOF.replace("\n    (x y : ℚ)", " (x y : ℚ)").replace(
        "/-- **VAT 8389** (Mesopotamian tablet, c. 1800 BCE). Two fields of grain: the first yields\n"
        "2/3 sila per sar, the second 1/2 sila per sar. The first field's yield exceeds the second's\n"
        "by 500 sila; the two fields together are 1800 sar. What is the area of each field? -/\n", "")
    assert skeleton_issues(SKELETON, reformatted) == []

def test_skeleton_solution_tampered():
    issues = skeleton_issues(SKELETON, PROOF.replace("(1200, 600)", "(1200, 500)"))
    assert any('antiqua_vat8389_solution' in i for i in issues), issues

def test_skeleton_statement_tampered():
    issues = skeleton_issues(SKELETON, PROOF.replace("x + y = 1800", "x + y = 1"))
    assert any('antiqua_vat8389' in i for i in issues), issues

def test_skeleton_theorem_missing():
    issues = skeleton_issues(SKELETON, "theorem something_else : 1 = 1 := rfl")
    assert len(issues) == 2, issues
