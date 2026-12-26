# EMAIL-STYLE: outbound email rules for the outreach lanes

Status: current 2026-12-26 · index row: `STANDARDS-INDEX.md` · Oracle:
`email-lint` (repo `email-lint`, crate `email-lint`, rule tests per rule)
enforced fail-closed in `diarista-outreach` and `embedded-outreach`
(`send_cmd`, `fulfil_cmd`).

These rules govern the body text of every outbound email the estate's
outreach lanes compose: cold drafts, replies, and fulfilments. They codify
the practice already test-enforced in the lane templates
(`diarista-outreach/src/templates.rs`, `embedded-outreach/src/templates.rs`:
word cap, opt-out line, no em-dash, plain text) so the same practice applies
to every lane without re-deriving it per repo. Subject lines follow the
character rules (E1..E7). The compliance footer appended by
`outreachkit::send::EmailOutreach::compliance_footer` (sender name, physical
address, unsubscribe URL) is provider-layer furniture: the lint judges the
draft as authored, and the footer satisfies the address and unsubscribe
mechanism requirements of E18 at send time.

## 1. Character rules (E1..E7)

- **E1 Allowed set.** Every character is printable ASCII (U+0020..U+007E),
  tab, newline, or `£` (U+00A3). Rationale: the set renders identically in
  every mail client and terminal and is safe to paste, review, and diff;
  the pound sign is admitted because the lanes quote UK money figures.
- **E2 No em-dash.** U+2014 (and U+2015) never appear; use a colon, comma,
  parenthesis, or hyphen-minus instead. Rationale: DOC-STYLE §1 carries
  into email; the character renders inconsistently across clients.
- **E3 No smart quotes.** U+2018, U+2019, U+201C, U+201D (and the low
  forms U+201A, U+201E) never appear; straight quotes only. Rationale:
  smart quotes are the top source of client-visible mojibake in
  composed-on-one-machine, read-on-another mail.
- **E4 No mojibake.** C1 controls (U+0080..U+009F), the replacement
  character U+FFFD, the byte-order mark U+FEFF, and double-encoded pairs
  (U+00C2 or U+00C3 followed by U+0080..U+00BF, the `Ã©`/`Ã¢` classes)
  never appear. Rationale: each class is a UTF-8 round-trip fault; a mail
  body containing one has already been corrupted once before sending.
- **E5 En-dash only in ranges.** U+2013 is permitted only when both
  neighbours are ASCII digits (a numeric range); everywhere else the rule
  is a hyphen-minus. Rationale: the single legitimate typographic use in
  these emails is a number range, and prose dashes are the defect E2
  targets.
- **E6 No trailing whitespace.** A line never ends with a space or tab.
  Rationale: trailing whitespace is invisible in review, breaks
  plain-text wrapping, and diffs noisily.
- **E7 Bounded tail.** The body never ends with blank lines, and a stored
  draft file ends with exactly one newline. Rationale: the single newline
  is the POSIX text-file convention; excess tail blank lines become
  client-visible gaps above the footer.

Sweep any tree with the printf-escape forms:

```bash
grep -rn --include='*.md' "$(printf '\342\200\224')" .   # E2
grep -rnP '[\x{2018}\x{2019}\x{201C}\x{201D}]' .          # E3
grep -rnP '[\x{0080}-\x{009F}\x{FFFD}\x{FEFF}]' .         # E4
```

The mechanical sweep deletes the characters; it cannot choose the
replacement. Review the diff by hand, as in DOC-STYLE §4.

## 2. Layout rules (E8..E11)

- **E8 Plain text only.** No HTML tags; no HTML in cold mail. Rationale:
  the lanes compose plain text (the kit's provider payloads are text);
  HTML fragments render brokenly and trip spam filters (spamassassin
  weights HTML-heavy mail; see the FTC's CAN-SPAM guidance for the
  honest-content baseline).
- **E9 One blank line between paragraphs.** No runs of two or more blank
  lines, no leading blank line, no leading whitespace on a line.
  Rationale: the blank line is the only paragraph separator plain text
  has; doubled runs and indented continuations are the "bad layout" class
  observed in fulfil drafts.
- **E10 One URL maximum.** A cold or reply body carries at most one URL;
  a fulfilment body is exempt. Rationale: the cold email offers one thing
  to click; more links is the landing-page-blast pattern and lowers
  deliverability.
- **E11 Signature block at most three lines.** The trailing block of
  non-empty lines after the last blank line is the signature. Rationale:
  the estate practice is name plus role (lane templates render exactly
  two lines); more lines is a banner, not a signature.

## 3. Required elements (E12, E17, E18)

- **E12 Opt-out line.** Every cold email carries a working opt-out
  sentence ("a one-word no thanks and I will not follow up" is the estate
  template form). Recommended in replies and fulfilments. Rationale:
  PECR regulation 22 requires an easy opt-out from UK marketing
  electronic mail (ICO, "PECR guideline: marketing by electronic mail",
  ico.org.uk); the sentence is also the honest signal the suppression
  command (`suppress`) keys on.
- **E17 Sender identified.** The signature names a person and a role
  (the first signature line is a short name; a following line carries the
  role). Rationale: anonymous mail is the spam pattern, and PECR/CAN-SPAM
  both require clear identification of the sender (15 U.S.C. 7704(a)(5),
  FTC CAN-SPAM compliance guide, ftc.gov).
- **E18 Unsubscribe mechanism and postal identity.** For UK or US
  recipients the composed text carries the opt-out mechanism, and the
  sent email carries a physical postal address and working unsubscribe
  route (CAN-SPAM 15 U.S.C. 7705(a)(3); PECR reg 22). In the lanes the
  postal address and unsubscribe URL are supplied at send time by
  `outreachkit::send::compliance_footer`, so the lint checks the body's
  opt-out and the operator configures the footer credentials
  (`ops/runbook.md` in each lane). Rationale: the address and unsubscribe
  must exist on the sent email by law; which layer supplies them is a
  lane decision, and the lanes have decided it is the kit footer.

## 4. Tone rules (E13..E16)

- **E13 Word cap.** The body is at most 150 words in a cold email, 200 in
  a reply or fulfilment. Rationale: the cap is the lane templates'
  existing test-enforced limit (MAX_WORDS 150); cold mail that needs more
  words has more than one ask (E14).
- **E14 One ask.** A cold email makes exactly one ask: at most one
  paragraph carries ask markers (a question mark, or a sentence opening
  with reply/book/schedule/get-in-touch forms). Rationale: the templates
  define one ask as one decision point with its fulfilment route in the
  same paragraph; two separate ask paragraphs is the multi-CTA pattern.
- **E15 No shouting.** No run of more than two consecutive ALL-CAPS
  words. Rationale: caps runs are the shouting pattern and trip spam
  scoring; short abbreviations (UK, HMRC, OTA) stay under the bound.
- **E16 UK English.** The fixed list of high-confidence US forms is
  banned: organize/organized/organization, color/colors, favor/favorite,
  behavior, recognize, analyze, apologize, fulfill/fulfilled/fulfillment,
  canceled, traveling, gray, defense, offense, liter, center.
  Rationale: the estate writes UK English (DOC-STYLE register; the lanes
  mail UK recipients); the list admits only forms no UK style guide
  accepts, so a match is a defect, not a style call.

## 5. Profiles and enforcement

| Profile | Word cap (E13) | Opt-out (E12) | URL budget (E10) | Single ask (E14) |
|---|---|---|---|---|
| Cold | 150 | required | 1 | required |
| Reply | 200 | recommended | 1 | off |
| Fulfil | 200 | recommended | unlimited | off |

The machine check is the `email-lint` crate: `lint(text, profile)` returns
the violations with rule id, line, and byte offset; `Profile::cold()`,
`Profile::reply()`, and `Profile::fulfil()` carry the table above; the
strict mode makes recommended rules violations; rule-id sets parsed from
config fail closed on an unknown id. The lanes call the lint before any
provider call and abort the draft with the rule ids printed
(`diarista-outreach/src/main.rs` `send_cmd`, `fulfil_cmd`; the same in
`embedded-outreach/src/main.rs`). Verify with:

```bash
cargo test -p email-lint
```

A violation is a bug in the draft or the template, never a lint false
positive to suppress by hand: fix the copy, or widen a rule here with its
rationale and a lane test.

## 6. Registration

The concern is registered in `STANDARDS-INDEX.md` (concern: outbound email
copy; gate: tool:email-lint; enforcement: gated). New lanes adopting the
standard wire the crate the way the two existing lanes do and add one
mojibake, one em-dash, and one clean-draft test each.
