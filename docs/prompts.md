# prompts.md – prompt library · DA1 WiFi Sensing (Lab S1)

Seven prompts we use in the team's Claude Project. Each has a purpose and a lesson learned. The lessons marked "(seen 12/12/2026)" come from what actually happened when Claude checked this pack; add your own after each run.

## P1 – Literature scan
**Purpose:** find candidate papers, products and open-source tools fast.
**Prompt:**
```
Act as a research assistant. Topic: WiFi CSI sensing for presence, motion and fall detection in factories.
List 8 items: papers, products or open-source repos. For each give: name, year, what it does, one limitation, URL.
Only give a URL you are sure exists. Mark any other as UNVERIFIED.
```
**Lessons learned:** A model can invent or garble links, so every URL must be opened by a person. Asking it to flag UNVERIFIED tells us where to look first. Mixing types (paper, repo, product) gives a better picture than papers only.

## P2 – Verify one source
**Purpose:** check that a page really says what our table claims.
**Prompt:**
```
Open this URL: <URL>. Give the exact title, authors and year.
Then answer: does the page support this claim: "<claim from our table>"? Quote the sentence or number that supports it.
If the page does not say it, say "not on this page".
```
**Lessons learned:** (seen 12/12/2026) Our draft said the Yousefi survey "shows LSTM beats HMM". The abstract does not say that; the numbers are in the results table of the full text (fall: HMM 0.72, LSTM 0.94). We changed the link to the full text and put the numbers in the table. Check claims against the page, not against memory.

## P3 – Comparison table
**Purpose:** turn raw notes into one table with the same columns for every row.
**Prompt:**
```
From my notes below, build a markdown table with columns:
type | name (year) | what it does | strength for us | limitation for us | checked fact | link.
Use only facts in my notes. If a cell is unknown write "?". Do not add new sources.
<notes>
```
**Lessons learned:** "Use only my notes" stops it adding unchecked claims. A "checked fact" column forces one concrete, visible fact per source, which makes the table easy to defend in a Q&A.

## P4 – Problem, personas, KPIs
**Purpose:** get a problem statement that can be measured.
**Prompt:**
```
Problem: factories need camera-free monitoring of presence, motion and falls in work zones.
Write: (1) the problem in one sentence, (2) three personas (role, goal, pain today, what they need),
(3) five KPIs. Every KPI needs a target number and a test a student team can run. Say which targets are guesses.
```
**Lessons learned:** Without "target number + test", KPIs come out vague ("high accuracy"). Asking it to say which targets are guesses kept us honest: all five are team proposals until we measure.

## P5 – Demo interface (Artifact)
**Purpose:** a clickable dashboard to explain the idea in one minute.
**Prompt:**
```
Build one self-contained HTML dashboard for WiFi CSI zone monitoring: 3 zones (one restricted),
a live signal chart per zone, a status (empty / presence / motion / fall) and an alert log with latency.
Buttons simulate a person standing, walking or falling. The status must be computed from the simulated
signal by a simple rule, not set directly by the button. Label the page clearly as simulated.
```
**Lessons learned:** (seen 12/12/2026) The first detection rule needed about 2.2 s by design (0.6 s spike + 0.6 s look-back + 1 s stillness), slower than our own KPI of 2 s. We shortened the windows; the screenshot shows 1.3 s. A demo that computes its result exposes design questions a static mock-up hides. Always say "simulated" first so nobody mistakes it for real data.

## P6 – Data-flow diagram
**Purpose:** a Mermaid diagram of the pipeline for the report.
**Prompt:**
```
Write a Mermaid flowchart for: Wi-Fi transmitter -> ESP32 CSI capture -> preprocessing -> features ->
detector -> event -> dashboard -> supervisor, with a feedback loop from the supervisor to the detector.
Label each arrow with what flows on it. Put every label in double quotes. Output only the mermaid code.
```
**Lessons learned:** (seen 12/12/2026) A left-to-right chart with 9 boxes rendered as a thin strip that nobody could read; top-down fixed it. Quoting labels avoids render errors from brackets and slashes.

## P7 – Strict self-review before submitting
**Purpose:** find weak spots against the rubric.
**Prompt:**
```
Grade this Lab S1 pack against the rubric: sourced verified research 35, clear measurable
Problem-User-KPI 25, demo + diagram convey the idea 25, prompt library 15.
Be strict. Give a score per line, the 3 weakest points, and one concrete fix for each.
```
**Lessons learned:** "Strict" plus "3 weakest points" gives fixes instead of praise. Run it last, then fix, then run it once more.

## How it works (5 lines)
1. One prompt per job: find, verify, tabulate, define, demo, draw, review.
2. Each prompt says the output format, so results can be pasted straight into our files.
3. Each prompt has a guard against invention ("only my notes", "UNVERIFIED", "not on this page").
4. After each run we write what went wrong or right as a lesson.
5. The lessons are why the next run is better.
