# SayDo offline intelligence — approved baseline
English only. No external AI keys required. LLM only. No BERT, rule-based intent routing or cloud providers. No silent fallback to cloud. No writes from previews. Use Beta main and preserve app identity. Report deviations and unverified targets in each release review. Changes to targets require explicit user approval.

1. Compare Liquid LFM2.5 1.2B Instruct Q4_0 (696 MB), LFM3 1.7B QAD Q4_0 (1.05 GB), FunctionGemma 270M and Qwen3.5 0.8B on the same frozen commands. Keep independent user tests out of all training. Current build starts device previews of the first two before the full comparison. Advanced exceeds 1 GB by about 5%.
2. Measure on physical devices. Score entire actions and fields including dates and targets. Count missing, extra and wrong actions, false positives on negative examples, cold start, warm latency, peak memory and battery. Record phone, Android, runtime, model hash, settings and split. Never claim target compliance from smoke tests.
3. Fine-tune candidates off-device with LoRA or QLoRA using reviewed training data only. Retest quantized artifacts. Validate and explicitly approve actions before enabling execution. Next offline English voice, personalization, then Hindi and Hinglish.

## Fixed targets
Basic tasks ≥99%, projects ≥98%, compound ≥95%, follow-ups ≥90%, zero wrong destructive executions. Warm simple <2 seconds, complex <5 seconds. Download around 1 GB or less. Zero required external AI keys. All accuracy and phone performance targets remain unverified.
