from inspect_ai.tool import tool

from lean import compile_lean_code

@tool
def lean_build(project_dir):
    async def execute(code: str):
        """
        Uses Lake to builds a Lean4 code saved in a temporary file under an ad-hoc Lean4 project.

        Args:
            code: The valid Lean4 code to build

        Returns:
            The result of the build. If correct, it simply returns "CORRECT",
            Otherwise it returns "INCORRECT" and the output from Lake.
        """
        result_code, result_text = compile_lean_code(project_dir, code)
        if result_code == 0:
            return "CORRECT"

        return f"INCORRECT\n\nExit code: {result_code}\n\nOutput:\n\n{result_text}"

    return execute