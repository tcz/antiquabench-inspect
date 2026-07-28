import subprocess
import tempfile
import uuid
from pathlib import Path
import re
import atexit, shutil

_SEARCH_TACTICS = [
    r"exact\?",
    r"apply\?",
    r"rw\?\??",
    r"simp\?!?",
    r"simp_all\?!?",
    r"dsimp\?!?",
    r"decide\?!?",
    r"gcongr\?!?",
    r"observe\?!?",
    r"observe",
    r"hint",
]

_SEARCH_TACTICS_PATTERN = re.compile(r"(?<![\w?!])(?:" + "|".join(_SEARCH_TACTICS) + r")(?![\w?!])")
_PLACEHOLDER_PATTERN = re.compile(r"(?<![\w?!'])(sorry|admit|stop)(?![\w?!'])")
_NATIVE_DECIDE_PATTERN = re.compile(r"(?<![\w?!])native_decide(?![\w?!])")
_UNSAFE_ATTR_PATTERN = re.compile(r"@\[[^\]]*\b(?:implemented_by|extern)\b|\bunsafe\b")

_CODE_FENCE_PATTERN = re.compile(r"```(?:lean4?)?[ \t]*\n(.*?)```", re.DOTALL)
_CODE_LINE_PATTERN = re.compile(
    r"^\s*(?:import\s|set_option\s|open\s|namespace\s|theorem\s|lemma\s|abbrev\s|def\s|/--|/-|--)")
_DECL_PATTERN = re.compile(r"^(theorem|lemma|abbrev|def)\s+([\w'.]+)", re.MULTILINE)


def _strip_comments(text: str) -> str:
    text = re.sub(r"/-.*?-/", " ", text, flags=re.DOTALL)
    return re.sub(r"--[^\n]*", " ", text)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract_lean_code(completion: str) -> str:
    fenced = _CODE_FENCE_PATTERN.findall(completion)
    if fenced:
        return max(fenced, key=len).strip()

    lines = completion.splitlines()
    for i, line in enumerate(lines):
        if _CODE_LINE_PATTERN.match(line):
            return "\n".join(lines[i:]).strip()

    return completion.strip()


def skeleton_issues(skeleton: str, code: str) -> list[str]:
    """Check that every declaration from the problem skeleton survives verbatim in
    the submitted code (modulo comments and whitespace). Theorem/lemma statements
    are compared up to `:=` (the proof is what the model fills in); abbrev/def are
    compared whole, so given solution values cannot be tampered with."""
    norm_code = _normalize(_strip_comments(code))
    issues = []

    matches = list(_DECL_PATTERN.finditer(skeleton))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(skeleton)
        fragment = _strip_comments(skeleton[m.start():end])
        if m.group(1) in ("theorem", "lemma"):
            fragment = fragment.split(":=")[0]
        if _normalize(fragment) not in norm_code:
            issues.append(f"statement of {m.group(1)} {m.group(2)} is missing or modified")

    return issues

def set_up_lean_project() -> str:
    def _ensure_run(command_list, cwd):
        result = subprocess.run(command_list, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, cwd=cwd)
        if 0 != result.returncode:
            output = result.stdout.decode()
            if result.stderr is not None:
                output += "\n\n" + result.stderr.decode()
            raise Exception(f'Could not create Lean project ({result.returncode}): \n\n{output}')

    with tempfile.TemporaryDirectory(delete=False) as dirname:
        _ensure_run(['lake', 'init', 'lean_project', 'math'], dirname)
        _ensure_run(['lake', 'exe', 'cache', 'get'], dirname)
        atexit.register(shutil.rmtree, dirname, ignore_errors=True)
        return dirname


def static_cheat_scan(code: str) -> list[str]:
    code = _strip_comments(code)
    issues = []
    if _PLACEHOLDER_PATTERN.search(code):
        issues.append("contains sorry/admit")
    if _SEARCH_TACTICS_PATTERN.search(code):
        issues.append("contains search tactics")
    if re.search(r"^\s*axiom\s", code, re.MULTILINE):
        issues.append("declares an axiom")
    if _NATIVE_DECIDE_PATTERN.search(code):
        issues.append("uses native_decide")
    if _UNSAFE_ATTR_PATTERN.search(code):
        issues.append("uses unsafe/implemented_by/extern")
    return issues

def compile_lean_code(project_dir: str, code: str) -> (int, str):
    project_dir_path = Path(project_dir)
    file_path = project_dir_path / f'code_{uuid.uuid4().hex}.lean'
    with open(file_path, 'w') as fp:
        fp.write(code)
        fp.close()

    try:
        result = subprocess.run(['lake', 'env', 'lean', file_path.name], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, cwd=project_dir_path)
    finally:
        file_path.unlink()

    output = result.stdout.decode()
    if result.stderr is not None:
        output +=  "\n\n" + result.stderr.decode()

    return result.returncode, output