# Tasks: Speaking (phase 5)

**Owner's decisions, before 5.1 starts:**
- [x] The recognition model (27 Nov): Whisper small.en, int8, with the verbatim prompt; size measured on the laptop by the owner (`step-5.1.md`). Was: the recognition model and its size (after reading its card and measuring speed and memory on your machine). Study with measurements: `docs/v2/asr-candidates.md` (19 Nov; recommended: Whisper small.en via faster-whisper with a verbatim prompt, silence trimmed, grammar flags shown as hints until measured)
- [ ] The voice policy from phase 3 (audio and transcripts), and the consent wording for transcripts sent to a model
- [x] The band (20 Nov 2026, changed 27 Nov and 28 Nov 2026): no overall band, no Pronunciation band, no single-point band, and no Speaking band as evidence; a CEFR level with its IELTS range, labelled an estimate, only from a model trained on human-rated speech that passes SPK-001's bar (`spec.md`, "The band"); plus the owner-only trial LLM range for three criteria (`step-5.11.md`, changed 28 Nov)
- [ ] The Speak & Improve Corpus 2025 licence read in full and signed on Cambridge's ELiT site; answer the three questions in `research/experiments/SPK-001.yaml` (`data.licence`)
- [x] Accounts and limits for testers (`step-5.5.md`, built 28 Nov, shut until the privacy review sets `TESTERS_MAY_RECORD=true`)

**Owner's hands-on work:**
- [ ] Record 20 answers and type what you said, word for word, for the word error rate; mark the grammar flags right or wrong
- [ ] Write the cue cards and Part 1 and Part 3 questions (authored, not copied from past papers)
- [ ] Recruit 10 testers and run the 2-week retention measure; collect later essays to see old errors fall
- [ ] SPK-001 (after 5.1–5.2 and the licence): fit the models, evaluate on the corpus's eval split (no speaker ids: say the overlap), check on the owner's rated mocks, write the report (negative results kept)

**Build (agent), in order:**
- [x] 5.4a the examiner test before transcription (`step-5.4a.md`, owner's go-ahead 27 Nov): voice examiner, real timing, answers recorded, replay; no model call
- [x] 5.1 recognition service `asr/`, transcripts of the examiner test's answers, word error rate tool (`step-5.1.md`, 27 Nov)
- [x] 5.2 fluency measures, with pauses between and inside clauses (`step-5.2.md`, 28 Nov)
- [x] 5.3a transcript checks by code (`step-5.3.md`, 28 Nov): grammar hints, endings apart, vocabulary numbers, the memorised-phrase check
- [x] 5.3b the model's feedback with checked quotes (`step-5.3b.md`, 28 Nov; owner only, a draft notice until the owner sets the wording)
- [x] 5.4b guided mode (`step-5.4b.md`, 28 Nov; the strict mock is 5.4a): idea building for Part 2/3 (no scripts), the same question up to three times with shrinking time, numbers side by side; was: 5.4 mock test flow (no band); guided mode: idea building for Part 2/3 (no scripts), the same question up to three times with shrinking time
- [x] 5.5 invite links, limits, tester report (`step-5.5.md`, 28 Nov; shut until the privacy review: `TESTERS_MAY_RECORD`); the cost cap applies from 5.3b
- [x] 5.11 a trial band range from an LLM for three criteria, owner only, measured against the rater (`step-5.11.md`, 28 Nov; owner's decision to change the rule)
- [x] 5.12 replay clips where word recognition was uncertain, after a finished mock, owner only (`step-5.12.md`)
- [x] 5.14 confirm original recordings, show the experimental raw mean and coverage, and link replayed words to read-aloud practice
- [x] 5.14 rerun the 18-answer synthetic mock, measure detections and scorer timings, and record three planted sound comparisons
- [x] 5.10 a rater marks a kept test through the portal; the owner reads it and enters it in the progress study (`step-5.10.md`, 28 Nov; needs a trained rater to use)
- [x] 5.9 báo lỗi, fillers in the sentence, the word that follows the audio (`step-5.9.md`, 28 Nov)
- [x] 5.8 the four criteria as plain numbers with examples, practice and the trend (`step-5.8.md`, 28 Nov)
- [x] 5.7 your sentence with the corrections in it, a pause strip, "practise this answer again" (`step-5.7.md`, 28 Nov)
- [ ] 5.6 SPK-001: **feature extraction built 28 Nov** (`step-5.6.md`, any manifest of recordings, no corpus touched); the corpus adapter waits on the owner's licence note, the model and report are the owner's, the level on the result page only after the bar
