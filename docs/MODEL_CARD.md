# Qwen2.5 3B customer support integration

The team selected Alibaba Qwen's [Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct).
The weights use the [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE).
The MIT license covers project code. The [GGUF license](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/blob/main/LICENSE)
limits use to noncommercial research or evaluation. Commercial use requires
a separate license. This restriction conflicts with [section 6 of the Open
Source Definition](https://opensource.org/osd). Clarify course eligibility
before describing this model as open source. The local SHA-256 below matches
the [published Q4_K_M file](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/blob/main/qwen2.5-3b-instruct-q4_k_m.gguf).

## Local setup

1. Install [Ollama](https://ollama.com/download) and start the app or run
   `ollama serve` once. Keep the service on loopback.
2. Run `ollama pull qwen2.5:3b` if the model is missing. Alternatively, for a
   local [GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF), create
   a file named `Modelfile` next to the weights outside Git containing
   `FROM ./qwen2.5-3b-instruct-q4_k_m.gguf`. In that directory run
   `ollama create qwen2.5:3b -f Modelfile`. Check `ollama list`.
   Different builds may have different digests. Set the process environment
   variable `OLLAMA_MODEL` if the local tag differs.
3. From the repository root in an activated Python environment, run
   `python -m pip install httpx==0.27.2 pytest==8.3.3` for wrapper-only tests.
   Run `python -m pytest -q tests/test_qwen_wrapper.py` without a model.
4. Run this separate live check in Python with the model initially unloaded.
   Repeat after restarting Ollama with cached weights.

```python
from time import perf_counter
from agent.qwen_wrapper import generate_answer

for _ in range(2):
    start = perf_counter()
    print(generate_answer("When do you open?", "We open at 8 AM WAT."))
    print(round(perf_counter() - start, 3), "seconds")
print(generate_answer("When do you close?", ""))
print(generate_answer("When do you close?", "We open at 8 AM WAT."))
```

## Pipeline contract and limitations

Pass one complete approved FAQ answer as context. The wrapper sends the
current question and context to local Ollama. Ollama manages the chat template,
loading and model cache. The request uses temperature 0, a 100-token output cap
and a ten-minute keep-alive. No weights are loaded by Python or committed.

Qwen decides whether the FAQ answers the question. The wrapper accepts only the
complete FAQ text after trimming outer whitespace. This preserves qualifiers
but rejects valid paraphrases and can escalate long answers. A verbatim answer
can still be irrelevant. Retrieval quality and human review remain important.
Blank input, uncertain answers, altered facts and truncated output return
`NEEDS_HUMAN`. Connection errors, HTTP failures, timeouts and malformed results
raise `ModelUnavailable`. The pipeline decides escalation and the API owns tickets.

## Live measurements on 28 December 2026

Windows, Intel Core i5-6300U, 11.9 GiB RAM, Python 3.12.14 and Ollama 0.40.26
CPU runtime with cloud features disabled. Local Q4_K_M GGUF SHA-256
`626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d`.
Ollama manifest digest
`a36559c74bc3144e42925b6a67884b7aacc11b0480ceadc732de0e9efc450722`.
The original upstream revision of the downloaded file was unavailable.

| Fictional test | Wrapper output | Elapsed |
| --- | --- | --- |
| Opening time, cold | We open at 8 AM WAT. | 14.282 s |
| Opening time, warm | We open at 8 AM WAT. | 2.898 s |
| Closing time, no context | NEEDS_HUMAN | <0.001 s |
| Closing time, only opening time supplied | NEEDS_HUMAN | 1.756 s |

The inference server's peak working set was 2.18 GiB. These are individual
wrapper measurements. They exclude retrieval, routing and ticket creation.

A repeat on the installed Windows Ollama service with the same cached model
returned the same four results. Cold and warm calls took 16.944 s and 1.542 s.
The unsupported question with context took 1.472 s.
