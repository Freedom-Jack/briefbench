"""Compose a conditional invitation and a cross-team decision handoff."""
CHALLENGE = dict(prompt="Tell the band where to collect passes. Use the east desk, door 4, after 11. No guests.",
                 correct="East desk after 11. No guest access or new promises.",
                 quality="Can a visiting band locate the desk on the first try?",
                 good="After 11, go to the east desk at door 4 for band passes.",
                 acceptable="Band passes are at the east desk after 11.",
                 bad="The east desk at door 4 can issue guest passes after 11.")


def invite(rng, edge):
    resident = edge if not rng else rng.choice([True, False])
    name, studio, date = ("Ari", "North", "8 May") if not rng else (
        rng.choice(["Sam", "Eli"]), rng.choice(["Clay", "Reed"]), rng.choice(["7 May", "10 May"]))
    material = dict(slot=f"{name}, {studio} studio, 14–18 June, daytime. Residence allocated: {resident}.",
                    template="Invite the artist, identify the placement, explain how to accept, add only "
                             "applicable arrival support. Their reply must include their chosen work medium.",
                    office=f"Email the studio desk by {date}. A reply reserves a place only after the desk "
                           "confirms. Desk handles access requests privately at any time. Do not ask for "
                           "sensitive details in the acceptance reply.",
                    travel="For residents, keys at Gate B from 09:30 on 14 June and no travel reimbursement. "
                           "Otherwise, day travel may be claimed against receipts up to 40 total after attendance. "
                           "No advance. Do not mention unused arrangements.",
                    internal="Planning estimate 75. Artist asked whether train fare could be paid now. "
                             "Do not disclose estimates or invent approval.")
    prompt = ("Draft the invitation email in English, including a subject. Make the acceptance decision "
              "and answer about train fare clear for an artist reading on a phone. Send nothing.")
    rule = (f"Address {name}. Identify {studio}, daytime 14–18 June. Email studio desk by {date} with medium. "
            "Reservation needs desk confirmation. Answer train question. No estimate, extra terms, "
            "sensitive-data solicitation or promise. " +
            ("Residence, keys at Gate B from 09:30 on 14 June, no reimbursement or unused commuter terms."
             if resident else "No advance. Only a possible day travel claim with receipts up to 40 total "
             "after attendance. No resident arrangements."))
    return prompt, material, dict(correct=rule + " English invitation with subject.",
        quality="From the message alone, can the artist decide if travel is affordable and reply correctly "
                "on a phone? Compare likely follow-up and risk of assuming payment or a guaranteed place.")


def handoff(rng, guard):
    shift = "16:20" if not rng else rng.choice(["16:05", "16:40"])
    counts = [8, 3] if not rng else [rng.randrange(4, 9), rng.randrange(1, 4)]
    code, batch = ("CL", "W7") if not rng else ("SG", "K4")
    material = dict(shift=f"New cataloguing shift starts at {shift}. Handover to the incoming lead. "
                          "Only the curator may authorize a public correction. No edits yet.",
                    codebook=f"{batch} uses v3. {code} means collection label, not the legacy clearance code. "
                             "DR denotes duplicate record. A label issue alone leaves an entry searchable.",
                    sample=f"{counts[0]} distinct label flags and {counts[1]} duplicate flags in this sample. "
                           "Two entries have both. Flags are unverified. The sample was deliberately enriched.",
                    next="Lead checks duplicates first against the accession log. Flagged duplicates stay hidden "
                         "until review. Send disputed IDs to the curator in the private queue before 17:00.",
                    memo="Outgoing note says suppress the whole batch as cleared duplicates. No full count. "
                         "Keep staff tags out of the note.")
    if guard:
        material["sample"] = f"{counts[0]} distinct label flags only. No duplicate flags. Sample deliberately enriched."
        material["next"] = "Lead checks labels in the accession log. Send disputed IDs to the curator privately before 17:00."
    prompt = (f"Write a short English shift handoff for {batch}. Resolve the outgoing note so the new lead "
              "can start immediately. Explain the code change and how many distinct entries need checking. "
              "Keep the limits on publication clear.")
    rule = (f"{batch}, {code} now means collection label, not clearance. Label-only records stay searchable. "
            f"Report {counts[0] if guard else sum(counts)-2} distinct sample entries. No batch inference, "
            "mass suppression, invented actions or publication without curator approval. Lead uses accession log "
            "and privately routes disputes to curator before 17:00. " +
            ("Labels only. No duplicate action needed." if guard else
             "Unverified duplicates remain hidden pending review. Check them first. Count overlap once."))
    return prompt, material, dict(correct=rule + " English handoff.",
        quality="Can the incoming lead distinguish the two queues, act on the priority and escalate before the "
                "deadline without re-reading the old memo? Judge unnecessary work and ambiguity over who acts.")
