# AISI Inspect eval on Antiquabench

This is a simple [Inspect](https://inspect.aisi.org.uk/) project to test the math proof generation abilities of language models on [tcz/antiquabench](https://huggingface.co/datasets/tcz/antiquabench) ancient mathematical problems.

To run:

```
inspect eval src/eval.py --model [model]
```

For example: 

```
ANTHROPIC_API_KEY=your-key-here inspect eval src/eval.py --model anthropic/claude-sonnet-4-6 --limit 5
```

Example run logs on Haiku 4.5: https://huggingface.co/spaces/tcz/antiquabench-logs