"""Build a data spine when unconstrained number substitutions are unreliable."""

import json


def plan(number, facts):
    if number == 1:
        return [
            (
                2025,
                "Can America have more mobile subscriptions than people? In 2025, the US recorded {B:2025} mobile subscriptions per 100 people.",
                "Give a complete standalone answer. A personal and work plan can belong to the same person. Distinguish subscriptions from ownership.",
            ),
            (
                1970,
                "In 1970, the US recorded {A:1970} fixed subscriptions per 100 people.",
                "Explain how several people could share a kitchen phone. Avoid inferring how many homes had one.",
            ),
            (
                1987,
                "By 1987 the mobile figure was {B:1987} per 100 people.",
                "Why does a fractional subscription make sense in an average? Use an everyday analogy.",
            ),
            (
                1997,
                "In 1997, fixed lines still led by {gap:1997} subscriptions per 100 people.",
                "Set up a prediction about the relative gap. Do not give away the next scene.",
            ),
            (
                2002,
                "In 2002, that lead measured {gap:2002} subscriptions per 100 people.",
                "Test the prediction. Can a lead shrink even if both totals per capita grow?",
            ),
            (
                2007,
                "In 2007, America recorded {A:2007} fixed and {B:2007} mobile subscriptions per 100 people.",
                "Standalone Short. Can we tell who gave up a landline? Contrast adding a plan and replacing a line.",
            ),
            (
                2012,
                "By 2012, the mobile figure had reached {B:2012} per 100 people.",
                "Show how prepaid activity affects what the indicator measures. Stick to the definition.",
            ),
            (
                2017,
                "In 2017, America recorded {B:2017} mobile subscriptions per 100 people.",
                "Create a hypothetical classroom example where multiple subscriptions coexist with a person who has none.",
            ),
            (
                2022,
                "The fixed figure was still {A:2022} per 100 people in 2022.",
                "Unpack the category of fixed lines using VoIP and public payphones in the source definition.",
            ),
            (
                2025,
                "In 2025 the gap stood at {gap:2025} subscriptions per 100 people.",
                "Close the mystery and name the different kind of survey needed to measure personal ownership.",
            ),
        ]
    return None


def prompt(spine, facts, direction):
    return (
        """Write a US documentary, using every supplied scene opener exactly once in order. We insert the openers ourselves. Return JSON only.
{"title":"vivid, specific question under 70 characters","cover":"2 to 4 words, under 23 characters","summary":"two sentences","tags":["three short keywords"],"hashtags":"two relevant hashtags","shorts":[{"title":"distinct standalone question","summary":"one sentence"},{"title":"different standalone question","summary":"one sentence"}],"scenes":[{"heading":"catchy, under 32 characters","continuation":"spoken continuation after the supplied sentence"}]}
Exactly ten scenes. The two Shorts correspond to scenes 1 and 6. Give each continuation 60 to 74 words, except the first and sixth which need 74 to 82 words. Use natural, vivid American speech, contractions and specific images. Do not repeat the supplied line. Do not write any numbers, years, dates, statistics or quantities anywhere, even in words. These come exclusively from the openers. No causation, history beyond the sources, claims about why something changed, links, or filler. Explain what the measurement can and cannot tell us. Only use the following sources or clearly hypothetical examples. """
        + direction
        + json.dumps([spine, facts["sources"]])
    )


def complete(draft, spine):
    if len(draft["scenes"]) != len(spine):
        raise ValueError("Missing scenes")
    draft["unit"] = "Subscriptions per 100 people"
    for i, (scene, (year, anchor, _)) in enumerate(
        zip(draft["scenes"], spine, strict=True)
    ):
        scene.update(
            year=year,
            view=("dots", "lines", "bars", "gap")[i % 4],
            narration=anchor + " " + scene.pop("continuation").strip(),
        )
