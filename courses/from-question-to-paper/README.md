# From Question to Paper: A Research Workflow You Can Check

An eight-episode English video course for graduate students and early-career researchers who already use chat AI. No programming or remote sensing background needed.

Ethan wants to know whether hot days are increasing in one city, but the weather station changed its thermometer. Claire takes him from that question to a paper draft. Each episode adds one file that someone else can check.

## What you can do after this course

- Turn a broad topic into one question and hypotheses that a result could prove wrong.
- Fix your measures and decision rules in a plan before you see any result.
- Check the source, version, licence and checksum of a dataset, and clean it without touching the raw files.
- Test a borrowed method on data with a known answer.
- Report a result with its interval and sample size, and judge it as supported, rejected or insufficient evidence.
- Link every number in a paper to the file it came from.
- Say what a rerun, an independent review and a reference check can and cannot find, then accept or return a paper with a reason.

## Episodes

| # | Title | You produce | Length |
|---|---|---|---|
| 1 | Ask a Question You Can Test | question card | 3:23 |
| 2 | Plan Before You Look | research plan | 3:11 |
| 3 | Know Where Your Data Came From | download list and log | 3:13 |
| 4 | Clean Without Breaking | processed data and data card | 2:59 |
| 5 | Borrow a Method, Test It First | method table and pilot record | 3:03 |
| 6 | Let the Result Be What It Is | result file and figures | 3:26 |
| 7 | Every Number Has an Address | paper draft | 2:59 |
| 8 | Three Checks, One Signature | review reports and a decision | 4:05 |

The videos are not stored here. Watch them on the YouTube channel **PL&RS**, or start from the course page: [English](https://ozatlas.github.io/courses/from-question-to-paper/) · [中文](https://ozatlas.github.io/zh/courses/from-question-to-paper/)

## What is in this folder

| Item | Content |
|---|---|
| `handout.pdf` | the full course in text, with checklists, blank worksheets, exercises, answers and sources |
| `exercises/` | questions and answers for each episode |
| `subtitles/` | English subtitles |
| `scripts/` | the script of each episode |
| `shots/` | the storyboards |
| `code/` | the code that draws the teaching boards |

Start with `handout.pdf`. It works without the videos.

The workflow and its English task templates are in another repository: [lofophil/research](https://github.com/lofophil/research), folder `AI_Workflow/06_AI_Paper/`. Begin there with `GETTING_STARTED.md`.

## Limits

- Port Solvane is a fictional city, and its temperature data are simulated for teaching. The numbers say nothing about a real place.
- As of 28 December 2026, no paper had been taken through the final human decision with the installed program. The real project shown in the course (Case B) was still waiting for human acceptance and had not been published.
- The course does not claim that this workflow is faster or gives better papers. No comparison was made.
- An AI test learner answered the exercises correctly after watching the videos. That does not show that real students will learn.
- Authors are responsible for their papers. Follow the rules of your university and your journal on the use of AI.

## Made with AI

AI was used to produce the scripts, people, voices and pictures. Claire and Ethan are fictional and are not based on real people. The teaching boards were drawn with code. The voices were made with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0). The picture and video models ran in [ComfyUI](https://github.com/comfyanonymous/ComfyUI) (GPL-3.0).

## Sources and licences

The handout has the full list. The main sources are:

- Workflow, templates and file names: "AI Paper by lofophil, https://github.com/lofophil/research". Templates and text CC BY 4.0, code MIT. The studies in its `projects/` folder, including Case B, are all rights reserved.
- World Meteorological Organization, [Guidelines on Homogenization, WMO-No. 1245](https://dgm-meteo.github.io/wmo-clino/Docs/WMO2020_1245_en_Guidelines%20on%20Homogenization.pdf), 2020
- NOAA NCEI, [GHCN-Daily](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily), used only to show how to check a data source
- Simmons, Nelson and Simonsohn, [False-Positive Psychology](https://doi.org/10.1177/0956797611417632), 2011
- Greenland et al., [Statistical tests, P values, confidence intervals, and power](https://doi.org/10.1007/s10654-016-0149-3), 2016
- Leek and Peng, [Reproducible research can still be wrong](https://doi.org/10.1073/pnas.1421412111), 2015

No reuse licence has been set for the course materials in this folder. Cited papers and documents belong to their owners.
