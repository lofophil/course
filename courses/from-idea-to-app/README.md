# From Idea to App: A Software Workflow You Can Check

An eight-episode English video course for researchers, teachers and solo developers who want to build small software with a chat AI. No programming needed.

An AI says that Ethan's log checker is done, and he cannot show that it works. He and Claire start again. Each episode adds one file that someone else can check, up to a release that says what passed, what failed and was fixed, and what nobody has checked yet.

## What you can do after this course

- Turn a vague idea into one core problem, at most five features and a list of what the software will not do.
- Rewrite wishes such as "fast" and "stable" as criteria that can pass or fail.
- Approve or return a design, with a written reason, before any code is written.
- Write test cases from the plan, without looking at the code.
- Show a bug with a failing test before you fix it.
- Run the build yourself and keep exit codes and complete output as evidence.
- Record results as pass, fail, not verified or needs a person.
- Accept or return the software, and publish it with a checksum and a changelog.

## Episodes

| # | Title | You produce | Length |
|---|---|---|---|
| 1 | Say What Problem It Solves | requirement card | 3:11 |
| 2 | Turn Wishes into Pass or Fail | plan with numbered criteria | 3:23 |
| 3 | Look Before You Build | drawings, design and a Gate 1 decision | 3:15 |
| 4 | Write the Tests Before You See the Code | test cases and test data | 3:21 |
| 5 | Reproduce It, Then Fix It | source code and unit tests | 3:16 |
| 6 | Output, Not Promises | build report and package | 3:14 |
| 7 | No Failures Is Not the Same as Tested | test results and review | 3:13 |
| 8 | A Person Signs It Off | Gate 2 decision and release | 4:34 |

The videos are not stored here. Watch them on the YouTube channel **PL&RS**, or start from the course page: [English](https://ozatlas.github.io/courses/from-idea-to-app/) · [中文](https://ozatlas.github.io/zh/courses/from-idea-to-app/)

## What is in this folder

| Item | Content |
|---|---|
| `handout.pdf` | the full course in text, with checklists, worksheets, exercises, answers, sources and the complete code of the example tool |
| `station-log-checker/` | the example tool: code, simulated test data, test cases, `log-checker-1.0.0.zip` and `SHA256SUMS.txt`. Teaching example, not for real station work |
| `exercises/` | questions and answers for each episode |
| `subtitles/` | English subtitles |
| `scripts/` | the script of each episode |
| `shots/` | the storyboards |
| `code/` | the code that draws the teaching boards |

Start with `handout.pdf`. It works without the videos.

The guide and the nine task templates are in another repository: [lofophil/software](https://github.com/lofophil/software/tree/main/workflow), folder `workflow/`.

## Limits

- Station Log Checker is real code with simulated data. Two early errors were left in on purpose for teaching, and are corrected in the final version.
- Final test of the example, 25 cases: 20 pass, 0 fail, 3 not verified, 2 need a person. Nobody has clicked through its window, and there was no separate code review. The handout lists the steps for the five open cases.
- The example ran on 64-bit Windows with Python 3.13.13. macOS and Linux are not verified.
- The program that runs the software workflow automatically is private. The templates are the version for work by hand. As of 30 December 2026, nobody had made a complete software by hand with these English templates.
- The course does not claim that this workflow is faster or gives better software. No comparison was made.
- An AI test learner answered the exercises correctly after the videos. That does not show that real students will learn.

## Made with AI

AI was used to produce the scripts, people, voices and pictures. Claire and Ethan are fictional and are not based on real people. The teaching boards were drawn with code. The voices were made with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0). The picture and video models ran in [ComfyUI](https://github.com/comfyanonymous/ComfyUI) (GPL-3.0).

## Sources and licences

The handout has the full list. The main sources are:

- Workflow, templates and file names: "AI App by lofophil, https://github.com/lofophil/software", CC BY 4.0. Reworded and shortened in this course.
- OmniDeck and Subtitle Display, the two real programs: source code MIT, third-party components keep their own licences. The test numbers shown come from project records that are not public.
- Python documentation: [tkinter](https://docs.python.org/3/library/tkinter.html), [itertools.groupby](https://docs.python.org/3/library/itertools.html#itertools.groupby)
- Microsoft Learn: [Get-FileHash](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash)
- NIST: [Secure Hash Standard, FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)
- [Semantic Versioning 2.0.0](https://semver.org/)

No reuse licence has been set for the course materials in this folder, including the example tool.
