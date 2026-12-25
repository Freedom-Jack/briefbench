# Limits — order 20261225-035413-385

## Ambiguities in the procedure
- "At most two first priorities per article" was read as a shortlist of at most two picks. Non-shortlisted picks could still carry a check: A08 pick 6 (emotional appeal) stayed open outside its shortlist. If the rule meant "at most two open checks", A08 is borderline.
- Origin labels are fuzzy at the edges: copy-paste templates were labelled "shown" in some articles (B07, B11, B12) and "taught" in others (A08, A10). Product uses with no advice were labelled "task" (A06, A08, B06); B06's three task picks could equally have been an empty reading.
- "Repeat" decisions rest on similarity to local records from other domains (A12 dashboard planning vs coding outcomes; B08 website design vs coding specification; B01 brainstorming vs goal-first). The product itself warns that similar wording is not equivalence; these stops are judgments, not matches.
- Long range sections with one summary reason (A10's research steps, B01's repeated template block, B05's six templates) can hide a claim the reader passed over. Section reasons describe content; they do not prove nothing prompt-related was inside.

## Overlaps across the roster
- Personas: A04 pick 1, B02 picks 1–2, B11 pick 2 → one local record (expert-persona).
- Goal or specification first: A12 pick 1, B01 pick 1, B08 pick 1, B10 picks 1–2 → outcome-over-task, F02, F05, F19.
- Fabrication and verification: A08 picks 2/4, B07 picks 1–3, A09 pick 4, B12 pick 4.
- Iterate in conversation: A12 pick 4, B01 pick 4, B05 pick 4, B10 pick 2, B11 pick 6 → user habits, all stopped.
- Fresh-context review: B07 pick 2 → fresh-code-review (deferred).

## Version limits
- Many sources predate current models: B10 (April 2023), B04 (2022-era examples), B09 (late-2023 references), B06 (April 2024), A11 (August 2024), B02 (September 2024), B03 (2024 handout).
- Outside evidence used was also old in places: arXiv 2402.01727 and 2402.11597 (both early 2024, 2024 models), the citation-fabrication study for A08 (2023 models). The local report used for B04 notes no 2026 re-run.
- A11's vendor page now redirects to a merged page; the 30 percent figure persists without a published method. Vendor pages change without dates.

## Harms and cautions noticed
- A06 invites uploading personal financial records, a headshot and rehearsal video, and taking a training plan from a model, without cautions.
- A08 tells the model to limit itself to peer-reviewed research; that cannot be enforced and may make fabricated references look vetted.
- B07's source-checking follow-up presumes the model can open sources; self-verification can itself fabricate.
- B12 states the model draws only on uploaded notes; that overstates grounding for exam study.
- B03 and B11 rely on students following academic-integrity rules; the prompts themselves do not enforce them.

## Privacy handling
- A03's forum posters are described by role only; no usernames appear in this return.
- B08's author biography includes personal details unrelated to the article; they are not repeated.
- Source text, extracted pages and the executor's working files stay outside the checkout and this return. The return carries public URLs and short paraphrases; some URLs and titles contain vendor or product names, as published.

## Software obstacles
- The product's error for a shortlist given as strings is generic ("Summarize the purpose of the source. Use distinct one-based priority picks."); it does not say integers are required. It cost one rejected seal attempt (A10, before any seal existed).
- The offset format for repeated quotes is documented only in the admission code, not in the research guide.
- PDF text (A07, B03) splits passages at line breaks, so quotes must match line fragments and whole pages had to be covered by single-paragraph sections.
- History preview recall was weak: for B02 (role prompting) it did not list the expert-persona record, and for B04 (step-by-step prompting) it did not surface the project report's rows. Both were found by reading the pinned checkout's claim cards and report directly. An executor relying on the preview alone would have missed them.
- The live B03 page is gone; A03's notebook mirror refused or was missing; A08's publisher page returned 503. Python's own HTTP client fails behind this network's TLS proxy, so command-line fetches were used.
- The blind bundle publishes codes, hashes and offsets only; a reviewer needs the sources to read the decisions' reasons.

## Counterexamples and contrary evidence
- A07's randomised trial found time saved with no detected quality difference while teachers rarely refined prompts — the opposite of "iterate until it is right" as a necessity.
- B02's own data: an insulting "idiot" role beat a flattering "genius" role by 2.2 points; the source's pirate example changes the instruction, not just the role.
- A02: the AI-idea-led rewrite gave modest speed-ups; the human rewrite produced the real gain.
- A10 pick 1: the only support for removing conflicting instructions is one vendor guide with unquantified reports.

## Challenges to the procedure
- Sealing first readings before history prevents anchoring, but most first shortlists became "check against local records" and then stopped: 27 shortlisted, 6 left open. The shortlist mostly measured whether a local record exists, not whether the advice is valuable.
- One reader, one pass, no second rater. Agreement with Computer A's private reference is the only check on judgment quality.
- Six-minute caps and two lookups suit short pages; long pages (A10, 143 paragraphs; B02, 100) received coarser coverage.
- The roster was weighted towards vendor marketing, institutional guides and old reference pages; most contained no new prompt-text advice. "No candidate" outcomes are informative, but they cannot show the filter's recall on rich sources.
- Clock windows per article are host timestamps between commands; they are not comparable to human reading time.
