# Proposed evidence bank changes (nothing applied yet)

For each item: **approve**, **edit** (give your wording) or **reject**. Approved changes go into `data/evidence_bank.csv`. Your original `evidence_bank.csv` stays untouched. All scores are my drafts, not validated.

Wording rules I followed: each item mentions only its own question. No ship machinery or general "ageing ship" theme, no food or air, no labour or workers, no arriving at Haven, no Medics' Hall in quota items. Items stay qualitative and hedged.

---

## Part 1: Fixes for cross-topic links (Q11)

### Fix #1: the "ageing machinery / thin margins" theme (all five were "against" items)

| id | Current text | Proposed text | Metadata change |
|---|---|---|---|
| BC16 | Farm workers say Bluecress only thrives within a narrow warmth range, and two test tanks lost their cultures when a deck heater faltered. Nobody knows how often that would happen on a full deck. | Farm workers say Bluecress cultures are fussy: two of the test tanks collapsed for reasons nobody could find, and the strain has never been grown at the scale of a full deck. | none (35, −1, mechanism, high, farmer) |
| BQ02 | Life-support technicians say the air recyclers already run close to their limit in the busiest seasons, and more people would leave less margin for a breakdown. | Teachers say the schoolrooms are already full and there are few trained teachers, so a wave of second children would mean crowded classes for years. | voice technician → teacher; kind stays `argument` (30, −1, medium) |
| VE05 | A retired engineer says patches made to the forward shield over the years have never been tested against anything as dense as the Veil, and nobody is sure how they would hold. | A retired engineer says the forward shield has never met dust as dense as the Veil's, and nobody can be sure how it would hold. | none (30, −1, expert_view, medium) |
| VE07 | Some engineers worry that even moderate wear would mean years of outer-hull repair, and they are not sure there are enough spare plates on board. | Some engineers worry that even moderate wear from the Veil could keep spreading for years afterwards, because scored plating erodes faster than smooth plating. | none (40, −1, expert_view, medium) |
| VE13 | A hull inspection last year found more fatigue in the forward plating than the engineers expected. | Engineers who fired sample dust at a spare hull plate in the test chamber say the wear was deeper than their models predicted. | none (35, −1, small_trial, low) |

### Fix #2: shared "recycling systems" link

| id | Current text | Proposed text |
|---|---|---|
| BC09 | …Those decks also had **water-recycling work** done that month, so it is unclear which caused it. | …Those decks also **switched to a new cleaning solution in their mess halls** that month, so it is unclear which caused it. |

### Fix #3: "reach Haven" link to the Veil question

| id | Current text | Proposed text |
|---|---|---|
| BQ01 | A mother on the second ring says she has watched the crew shrink in her own lifetime and wants her children to reach Haven with enough hands to build a home. | A mother on the second ring says she has watched the crew shrink in her own lifetime and wants her children to grow up with cousins, neighbours and friends, as she did. |

Left as is (only a link if the world text mentions Early Waking, and we won't show that): BQ03 "extra work shifts".

---

## Part 2: New quota items (Q10). Pick 6 of these 8

Today quota has 3 for (70, 65, 60), 2 against (30, 35), 1 mixed (50). The ★ set of 6 below brings it to **12 items: 4 for / 4 against / 4 mixed, mean exactly 50.0**.

| ★ | id | implied | dir | kind | hedge | voice | Text |
|---|---|---|---|---|---|---|---|
| ★ | BQ07 | 65 | +1 | value_appeal | low | crew | A young couple say they both grew up as only children and felt lonely through much of their childhood, and they do not want the same for the next generation. |
|   | BQ08 | 60 | +1 | argument | medium | teacher | A teacher notes that each year's class is a little smaller than the last, and worries that some crafts are now being passed on to only one or two apprentices. |
| ★ | BQ09 | 40 | −1 | value_appeal | medium | crew | A father says the quota means every child is wanted and planned for, and worries that relaxing it would leave some children raised by parents who were not ready. |
| ★ | BQ10 | 35 | −1 | argument | low | crew | A Moot clerk points out that the quota has stood since the first generation, and argues that dropping it at a single vote, with no trial period, would be reckless. |
|   | BQ11 | 30 | −1 | value_appeal | low | crew | An older couple say they gave up a second child because the rule asked it of them, and that dropping it now would make their sacrifice feel meaningless. |
| ★ | BQ12 | 50 | 0 | argument | high | crew | Some propose a yearly lottery for second-child permits, but others say a lottery would feel cruel to the families who lose. |
| ★ | BQ13 | 45 | 0 | mixed_report | high | teacher | A survey of couples found many say they would like a second child, but far fewer said they would actually have one in the next five years. |
| ★ | BQ14 | 55 | 0 | argument | medium | crew | A Moot speaker suggests relaxing the quota for one generation and then voting again, but admits nobody knows how a later Moot could undo it once families had grown. |

Note: BQ08 mentions apprentices and crafts, which is close to the labour theme. That's why it isn't in the ★ set.
