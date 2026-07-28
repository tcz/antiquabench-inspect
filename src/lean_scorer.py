import code

from inspect_ai.scorer import (
    CORRECT, INCORRECT, Score, Target,
    accuracy, scorer, stderr,
)
from inspect_ai.solver import TaskState

from lean import compile_lean_code, extract_lean_code, skeleton_issues, static_cheat_scan

@scorer(metrics=[accuracy(), stderr()])
def lean4_correct_proof(project_dir):
    async def score(state: TaskState, target: Target):
        code = extract_lean_code(state.output.completion)

        if not code:
            return Score(
                value=INCORRECT,
                answer=state.output.completion,
                explanation="Empty submission",
            )

        issues = static_cheat_scan(code) + skeleton_issues(state.input_text, code)

        if 0 != len(issues):
            return Score(
                value=INCORRECT,
                answer=state.output.completion,
                explanation="Issue(s) found: " + ", ".join(issues),
            )

        result_code, result_text = compile_lean_code(project_dir, code)

        correct = result_code == 0
        return Score(
            value=CORRECT if correct else INCORRECT,
            answer=code,
            explanation=result_text,
        )

    return score