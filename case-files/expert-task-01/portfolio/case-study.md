# Building eval tasks frontier models fail, fairly

Joseph Ritchwood. Expert AI Trainer authoring multimodal evaluation tasks: 81 final QA sign-offs from 69 authored and 112 evaluated tasks, across 4 projects, 15 occupations and 8 sectors.

## The problem

Frontier models score 80% plus on most tests. A useful eval task has to be one a careful expert gets 100% right and a strong model gets mostly wrong, for a real reason. Making a task hard is easy. Making it hard and fair is the job.

## The method, in 8 steps

1. Source first. Real public document sets, 10 or more items, answers on a different sheet from the item.
2. Screen before building. Ask the core question cold, with the same access the model gets in the test. Solved means dropped.
3. Find the crux. Decoding across sheets and true open issues, never a planted trick.
4. Golden first. Two independent reads of the sources. Disagreements become open items or leave the grading.
5. Rubric. One fact per row, floor under 30%, no judgment worth more than a quarter.
6. Test under real conditions. Strongest model, three or more valid runs, target mean under 50%.
7. Iterate the task, not the rubric. Every version logged, every surprise a written rule.
8. Final checks. Line-referenced evidence, scrubbed metadata, the prompt read as the construction administrator.

## The sample task

A VA construction administrator reviews a contractor's ceiling access panel proposal against a 32-sheet public bid set. The model has to place 44 terminal units from the HVAC plans onto unregistered ceiling plans, then catch schedule room numbers that don't match the drawings. The answer is 3 panels for $1,395.00, not 9 for $4,185.00, plus seven open items for the designer.

![Scores per try](../assets/results-chart.png)

## What it shows

Three of four tries were killed: one scored 100, one was solved at the screen, one couldn't be graded fairly. The final task averages 57.8% across three valid runs (53.3, 60.0, 60.0). Every run got the corrected price and most of the planted errors. Every run missed the four schedule-room conflicts and the unit on a gypsum band edge. It's still over my 50% line, and I'm showing the real number.

It shows evaluation design: the difficulty sits in open items that cost nothing in the headline price, so a model chasing the number never checks them. It shows verification discipline: two independent answer-key reads, a blind mock review whose 4 MAJOR findings I all fixed, line-referenced scoring, and a rule that only valid runs count. And it shows multi-agent tooling: separate isolated agents for the key reads, the blind review and every test run, so no agent ever saw the answer it was checking.

Full task, runs, scoring and guide: the files beside this page in `case-files/expert-task-01/`.
