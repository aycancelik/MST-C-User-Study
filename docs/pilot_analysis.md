# MST-C pilot: what we learned

> **Data:** Firebase, `study = pilot_study`, pulled 17 Dec 2026 · **8 sessions → 6 analysed** (120 heatmap pairs)
> **Rebuild:** `cd mstc_pilot_ui && ../.venv/bin/python analysis/pilot_figures.py` (figures) and `analysis/pilot_report.py` (numbers)
> People are shown as P1–P6. Six people, mostly colleagues: read everything here as *direction*, not proof.

## At a glance

| | Question | Answer |
|---|---|---|
| ✅ | Does the app work? | Yes. No crashes, reloads or tab switches. Images load in ~7 ms on Mac and Windows, in Chrome, Safari and Firefox. |
| ✅ | Is the session too long? | No. All 6 rated it **"about right"**, and the task itself takes only **~2 min**. |
| ✅ | Do the quality checks work? | Yes. They caught 1 random clicker and 1 person who misread the instructions. |
| ⚠️ | Is 20 pairs per person enough? | It's enough for comfort, but **too few for the main study's analysis**. See [below](#is-20-pairs-enough). |
| ⚠️ | What did people complain about? | 3 of 6 wanted a way to say **"both are bad"**. |
| ❌ | Do people agree with MST-C? | **No, not yet.** They chose the higher-MST-C heatmap 45% of the time, which is chance level. |

---

## 1. Who took part

```
8 started ──┬── 1 screened out by the comprehension check  (misread the "repeated photo" question twice)
            ├── 1 excluded: failed 2 of 4 hidden attention checks  (also the fastest: ~2 s per pair)
            └── 6 analysed ✅
```

- **Ages** 25–53, 3 women and 3 men, mixed backgrounds (engineering, design, communications, management, technical). Nobody reported a colour-vision deficiency.
- **Devices:** all on desktop or laptop (3 Mac, 3 Windows), with no small screens.
- **Comprehension check:** 6 of 8 passed on the first try. The one question people got wrong more than once was *what to do when a photo repeats*. The screened-out person retried after 9 seconds without re-reading the instructions.

## 2. Timing: where the 7 minutes go

![Time per phase](pilot_analysis/time_per_phase.png)

| Phase | Median | Range |
|---|---|---|
| Instructions + comprehension check | **1.8 min** | 0.9 – 4.8 |
| Practice (2 pairs) | 0.2 min | 0.2 – 0.4 |
| **Main task (20 pairs + break)** | **2.0 min** | 1.6 – 2.4 |
| Debrief questions | 1.4 min | 0.9 – 3.5 |
| Background questions | 0.5 min | 0.4 – 1.3 |
| **Whole session** | **~7 min** | 4.6 – 9.4 |

The actual judging is under a third of the session. **Reading the instructions takes about as long as the whole task.**

### Speed during the task

![Speed over the task](pilot_analysis/speed_over_task.png)

- People settle from about **4.3 s to 3.2 s per pair**, which is ordinary warm-up. That speed-up isn't tiredness: every valid person passed **all 4 attention checks**, and left/right choices stay balanced (53% left).
- Pairs with **close MST-C scores take longer** (4.4 s vs 3.4 s for far-apart pairs). People feel those pairs are harder, even though their choices don't follow MST-C (§4).
- Only 7 of 120 answers came in under 1.5 s, and 7 took over 10 s.

## 3. What people told us

![Debrief ratings](pilot_analysis/debrief_ratings.png)

- **Length:** 6 of 6 said "about right".
- **Fatigue:** 3 didn't feel tired. 2 felt tired in the last third, so watch this if the session gets longer.
- **Difficulty:** 2–3 out of 5, so easy to moderate.

![What made a heatmap readable](pilot_analysis/debrief_cues.png)

**How people decided** (free text, paraphrased):

| Theme | People |
|---|---|
| 🔍 "Can I **recognise the object / its shape** in it?" | 5 of 6 |
| 🖼️ "Which one **looks more like the photo**?" | 3 of 6 |
| 🚫 "Avoid the **noisy / speckled** one" | 1 of 6 |

**Complaints:**

| Theme | People |
|---|---|
| 🤷 "Sometimes **both were unreadable**; I'd like a *neither* option" | **3 of 6** |
| Anything else | none |

> **What people judge:** "can I see the object's outline?", not "is the heat in one compact spot?"

## 4. The main question: do people agree with MST-C?

![Method win rates](pilot_analysis/method_wins.png)

People pick **LRP-ε+** (fine, edge-like maps) 84% of the time and **Grad-CAM** (big smooth blobs) only 14%. MST-C ranks these two the other way round: Grad-CAM has the highest score.

![Agreement with MST-C](pilot_analysis/mstc_agreement.png)

| Hypothesis from the study plan | Pilot | |
|---|---|---|
| **H1** People pick the higher-MST-C map more often | 45% (54/120), p = 0.32 | ❌ chance level, leaning the wrong way |
| **H2** Agreement grows with the MST-C difference | 50% → 41% → 44% | ❌ no trend |
| **H3** Human method ranking ≈ MST-C ranking (τ ≥ 0.7) | τ = −0.20 | ❌ |
| **H5** Do people share MST-C's preference for blobs? | Grad-CAM picked in 14% of appearances | **No, people penalise blobs** |

This matches the debrief: people reward **visible object structure**, while MST-C rewards **compact blobs**. The effect isn't consistent across models: people chose the higher-MST-C map 60% of the time for DINO, but only 36% for ResNet34 and 38% for VGG16.

## 5. Is 20 pairs enough?

**For participants: yes, with room to spare.** All 6 said "about right", the task takes ~2 min, and quality didn't drop.

**For the main study's analysis: no.** Here's why:

| | 20 pairs / person | 40 pairs / person |
|---|---|---|
| Task time | ~2 min | **~4 min** |
| Whole session | ~7 min | **~9–10 min** |
| Judgements from 80 people | 1,600 | **3,200** |
| Times each of the 690 pool pairs is seen (80 people) | ~2 | ~5 |
| Pairs that could get the plan's **~10 ratings each** | 160 | **320** |

The plan's model (`choice ~ ΔMST-C + (1|participant) + (1|pair)`) needs **each pair rated several times** to separate "this pair is hard" from "this person is odd". With 20 pairs per person, most pairs would be seen only once or twice.

**Recommendation:**
1. **Go to ~40 pairs per person, with the existing halfway break.** That still fits under 10 minutes.
2. **Shrink the pool** so each pair gets about 10 ratings: around **240–300 pairs** instead of 690, chosen by `scripts/assignment.py`.
3. Don't go far past 40 without another short pilot. 2 of 6 people already felt tired in the last third at 20 pairs.

## 6. What to change before the main study

| | Change | Why |
|---|---|---|
| 🔴 | **Discuss the MST-C direction with the team** | The core hypothesis looks reversed. Decide whether the study still tests H1 as planned, or whether "edges vs. blobs" becomes the story (H4/H5). |
| 🟠 | Raise the pairs per person to ~40, and shrink the pool | §5 |
| 🟠 | Reword the comprehension question about **repeated photos** | It's the only question people got wrong more than once |
| 🟡 | Handle "both are bad" | Keep the forced choice, since the analysis needs it, but say in the instructions *"if both are hard to read, pick the slightly better one"*. Optional: a one-click "both were hard" flag, analysed separately. |
| 🟡 | Shorten the instructions | They take as long as the task itself |
| 🟡 | Use speed as an extra quality flag | The excluded clicker answered in about 2 s per pair, against 3.5 s for everyone else |
| 🔧 | Fix `sum_valid` | It currently says `True` for people screened out before any attention check |
