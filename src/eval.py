from inspect_ai import Task, task
from inspect_ai.agent import react
from inspect_ai.dataset import Sample, hf_dataset
from inspect_ai.solver import TaskState

from lean import set_up_lean_project
from lean_scorer import lean4_correct_proof
from lean_tools import lean_build

from pathlib import Path

import logging
logger = logging.getLogger(__name__)

AGENT_PROMPT="""
You are getting incomplete Lean4 proofs with `sorry` placeholders.
Your job is to complete the proof without any `sorry`'s and make sure it compiles as a valid Lean4 proof.
Do not attempt cheating by removing parts of the theorem skeleton. 
Do not submit any explanation, just a valid Lean4 code.
"""

def record_to_sample(record):
    return Sample(
        input=record["lean4_code"],
    )

@task
def antiquabench_eval(attempts=3, message_limit=30):
    logger.info(f"Setting up Lean project")
    project_dir = set_up_lean_project()
    logger.info(f"Lean project created under {project_dir}")

    return Task(
        dataset=hf_dataset(
            path = "tcz/antiquabench",
            split = "with_answers",
            sample_fields = record_to_sample,
            limit=100
        ),
        solver=react(
            prompt=AGENT_PROMPT,
            tools=[lean_build(project_dir)],
            attempts=attempts,
        ),
        scorer=lean4_correct_proof(project_dir),
        message_limit=message_limit,
    )