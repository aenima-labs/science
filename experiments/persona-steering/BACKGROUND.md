# Background: the research this experiment builds on

A trait is a direction in a model's activations. That one idea gives a way to measure a
persona, steer it, and predict which training data will move it.

## Persona Vectors

Chen, Arditi, Sleight, Evans, Lindsey (2025). *Persona Vectors: Monitoring and
Controlling Character Traits in Language Models.* arXiv:2507.21509. Anthropic Fellows
Program, supervised by Jack Lindsey. Code: https://github.com/safety-research/persona_vectors

- **Extraction.** From a trait name and a description, a model writes 5 pairs of system
  prompts that elicit and suppress the trait, 40 questions and a rubric. A judge scores
  trait expression from 0 to 100. The vector is the difference of mean residual-stream
  activations over reply tokens between trait and anti-trait replies, at the layer that
  steers best.
- **Models and traits.** Qwen2.5-7B-Instruct and Llama-3.1-8B-Instruct; evil,
  sycophancy and hallucination, plus optimism, impoliteness, apathy and humour.
- **Monitoring.** The projection at the last prompt token predicts how strongly the
  reply will show the trait (r about 0.75 to 0.83).
- **Steering.** Subtracting the vector at inference lowers the trait but costs MMLU at
  large coefficients. Adding it *during* fine-tuning (preventative steering) stops the
  model from picking the trait up, with less capability loss.
- **Fine-tuning shift.** How far fine-tuning moves activations along a vector predicts
  the trait afterwards (r about 0.76 to 0.97).
- **Data screening.** The *projection difference* compares a training reply's
  projection with the base model's own reply to the same prompt. It predicts the shift a
  dataset will cause and ranks single samples.
- **Limits.** Only traits that can be named and elicited by prompt; single-turn
  questions; two mid-size models; screening needs base-model generations.

## The Assistant Axis

Lu, Gallagher, Michala, Fish, Lindsey (2026). *The Assistant Axis: Situating and
Stabilizing the Default Persona of Language Models.* arXiv:2601.10387.
Code: https://github.com/safety-research/assistant-axis

- 275 roles and 240 traits on Gemma 2 27B, Qwen 3 32B and Llama 3.3 70B. The main axis of
  persona space runs from the default Assistant to role-played characters.
- **Persona drift.** Over a conversation the model can slide off the Assistant end.
  Coding and writing stay put. Therapy-like talk, emotional disclosure, and requests for
  a specific authorial voice cause drift.
- **Activation capping** holds the projection above a floor over a band of layers. It
  cut harmful replies to persona jailbreaks by nearly 60% with no measured loss on
  IFEval, MMLU Pro, GSM8k or EQ-Bench.

## Related work from 2026

- Africa et al., *Persona Cartography* (July 2026,
  https://www.lesswrong.com/posts/Rkvto5BLofzuDefyB). One LoRA per Big Five trait,
  trained with an Open Character Training pipeline: a constitution, DPO pairs from a
  teacher, then SFT on self-reflection. The adapters scale, add and negate predictably and
  still work at rank 1; lower agreeableness raised harmful compliance.
- Feng et al., *PERSONA: Dynamic and Compositional Inference-Time Personality Control via
  Activation Vector Algebra* (ICLR 2026). Composed Big Five activation vectors score
  close to a LoRA upper bound on PersonalityBench (9.60 against 9.61).
- Hoppe, Khachaturov, Mullins, Meng, *Controllable and explainable personality sliders
  for LLMs at inference time* (arXiv:2603.03326). Each trait probe is trained after the
  earlier ones are applied, so composed vectors interfere less.
- In Kodama's bibliography (`kodama/research/papers.yaml`): Park et al. (2024), where
  interview-conditioned agents reproduce people's survey answers at 85% of their own
  test-retest reliability; Serapio-García et al. (2023) on giving personality tests to
  language models.

## Why Kodama is a different problem

This work steers a model toward a *generic* trait, or keeps an assistant from leaving
its default persona. Kodama has **two personalities in one conversation**:

- **The guide** is Kodama itself. It speaks *about* the donor, in the third person, and
  never *as* the donor (`kodama/backend/internal/prompts/friend.md`, rule KDL-06). Its own
  character should be the same in every presence, for every listener, at turn 1 and at
  turn 40.
- **The donor** is portrayed, not embodied. Kodama must know the donor's character well
  enough to say how they saw things and how they would likely see something new. That
  character is not fixed: people change across a life, and what Kodama knows of them
  grows with every sitting. Tests also need to *simulate* the donor, in the first person,
  to drive the interviewer and to write synthetic sittings. That simulation never reaches
  a listener.

So the question is not "can weights make the model become the person". It is whether
weights and activations can hold the two apart: a model that knows a person deeply,
portrays them truly as they were at a given time, and stays itself while doing it. The
Assistant Axis measures drift away from a default persona. Here the default is the
guide, and the most likely direction of drift is toward the donor.
