# One Person, Two Decisions — Designing an AI Workflow

A two-episode English video course for researchers, developers and teachers who use chat AI but have never built a workflow. No coding needed.

Leo tries to finish a whole project in one long AI chat and loses track of it. Nora helps him turn it into a workflow with steps, files, checks and two planned decisions.

## What you can do after this course

- Write one of your own projects as 5–7 steps, each with an input, an output file and a check.
- Mark Gate 1 (approve the plan) and Gate 2 (accept the result), and write what you decide at each.
- Write the five parts of an AI call: role, rules, task, input files, required output files.
- Choose the right response to a usage limit, work that is not good enough, and a question only a person can answer.

## Episodes

| # | Title | Length |
|---|---|---|
| 1 | Why Can't One Long Chat Finish a Project? | 3:11 |
| 2 | How Do You Call Several AI Platforms, and What If Something Fails? | 3:39 |

The videos are not stored here. Watch them on the YouTube channel **OzAtlas**, or start from the course page: [English](https://ozatlas.github.io/courses/designing-an-ai-workflow/) · [中文](https://ozatlas.github.io/zh/courses/designing-an-ai-workflow/)

## What is in this folder

| Item | Content |
|---|---|
| `handout.pdf` | The full lesson in text, blank tables for your own project, exercises, answers and sources |
| `exercises/` | Questions and answers for each episode |
| `subtitles/` | English subtitles |
| `scripts/` | The script of each episode |
| `shots/` | The storyboards |
| `code/` | The code that draws the teaching boards |
| `sources.json` | The full source list, with licences and where each source is used. The `kind` labels are in Chinese: 官方文档 = official documentation, 论文 = paper, 素材 = model or software, 数据 = unpublished project record. |

Start with `handout.pdf`. It works without the videos.

## Limits

- As of 27 December 2026, no paper or course had gone through this workflow from start to finish. The real paper used as an example was still waiting for final acceptance and had not been published.
- The course does not claim that this workflow is faster or better than one long chat. No comparison was made.
- An AI test learner answered the exercises correctly after watching the videos. That does not show that real students will learn.
- Commands and official advice were checked on 27 December 2026 and can change. The course does not judge whether a particular account may be used for automation. Read the current terms for your own account.

## Made with AI

AI was used to produce the scripts, people, voices and pictures. Nora and Leo are fictional and are not based on real people. Leo's paper is a teaching example with no real data. The teaching boards were drawn with code.

## Sources and licences

The handout lists the sources it cites, and `sources.json` has the full list. The project's own production records are unpublished, so they have no link. The main sources are:

- Claude Code documentation: [how it works](https://code.claude.com/docs/en/how-claude-code-works), [running it programmatically](https://code.claude.com/docs/en/headless), [legal and compliance](https://code.claude.com/docs/en/legal-and-compliance)
- Codex documentation: [non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode), [authentication](https://learn.chatgpt.com/docs/auth)
- Laban et al., [LLMs Get Lost In Multi-Turn Conversation](https://iclr.cc/virtual/2026/oral/10009147), ICLR 2026
- Panickssery et al., [LLM Evaluators Recognize and Favor Their Own Generations](https://proceedings.neurips.cc/paper_files/paper/2024/hash/7f1f0218e45f5414c79c0679633e47bc-Abstract-Conference.html), NeurIPS 2024
- The workflow design and the real case: production records of this project (unpublished)

The voices were made with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0). The picture and video models ran in [ComfyUI](https://github.com/comfyanonymous/ComfyUI) (GPL-3.0). The models used by the course workflow are listed with their licences in [`workflow/config/studio.json`](../../workflow/config/studio.json).

No reuse licence has been set for the course materials in this folder. Quoted documentation and papers belong to their owners. This course is not affiliated with or endorsed by Anthropic or OpenAI.
