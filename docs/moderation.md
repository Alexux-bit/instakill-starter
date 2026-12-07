# Week 9 moderation

The default is the specialist `mshenoda/roberta-spam` classifier, pinned to the
lab revision and run on CPU. On the notebook's 76-post evaluation, it measured
precision **1.00**, recall **0.83**, F1 **0.91**, and median latency **190 ms**.
The local LLM (`gemma4:e2b-it-qat`) measured precision **0.96**, recall **0.72**,
F1 **0.82**, and median latency **773 ms**. The specialist has **125 million
parameters** (the lab describes a roughly 500 MB first download); the LLM is a
2-billion-parameter quantized model whose download is several GB. The notebook
did not measure resident RAM, so these are model-size indicators, not RAM
benchmarks.

The classifier is the better measured default for routine post writes: it was
faster and scored higher on the lab's posts. Configure `SPAM_FILTER=llm` to use
the local model instead, or `SPAM_FILTER=off` to skip automatic post checks.
`POST /moderation/check` always invokes both implementations for comparison.

Both filters are advisory. A failure produces `spam_status: "unchecked"` and
does not block a post; seeded content is also left unchecked. LLM prompts treat
post text as data, and only schema-validated output is accepted. Prompt
injection cannot invoke app behavior: the spam LLM has no tools, while
`/funnyfy` permits only a validated rewrite suggestion and does not save it.

One known limitation is adversarial obfuscation (for example, misspelled or
zero-width-character spam), which can evade classifiers trained on ordinary
text and can also confuse a local LLM.
