// The English pack's calls, through the same-origin proxy (/api/backend): the API key stays on the server.
import {
  parseQueue,
  type RejectReason,
  type ReviewQueue,
  type ReviewStatus,
  parsePassageReview,
  parseReviewTexts,
  type PassageReview,
  type ReviewTexts,
} from "@/lib/reading/review";
import { DataError, record, string } from "@/lib/decode";
import {
  parsePassageList,
  parsePassageResult,
  parsePassageView,
  type PassageList,
  type PassageResult,
  type PassageView,
} from "@/lib/listening/passages";
import { parseToday, type Today } from "@/lib/english/today";
import { parseWeek, type StudyWeek } from "@/lib/english/week";
import {
  parseDictionary,
  type DictionaryResult,
} from "@/lib/english/dictionary";
import { parseMaps, type Maps } from "@/lib/english/maps";
import {
  parseFlagResult,
  type ExplanationFlagResult,
} from "@/lib/reading/explanation";
import {
  parseAnswer,
  parseText,
  parseTexts,
  type Answer,
  type AnswerResult,
  type ReadingText,
  type TextSummary,
} from "@/lib/reading/practice";
import {
  parseFocus,
  parseSayResult,
  parseSayStatus,
  type Focus,
  type SayResult,
  type SayStatus,
} from "@/lib/english/say-word";
import {
  parseShadowText,
  parseShadowTexts,
  type ShadowText,
  type ShadowTexts,
} from "@/lib/shadowing/texts";
import {
  parseListeningResult,
  parseListeningText,
  parseListeningTexts,
  type ListeningResult,
  type ListeningText,
  type ListeningTexts,
} from "@/lib/listening/practice";
import { parseJoined, type Joined } from "@/lib/speaking/tester";
import {
  parsePractice,
  parseStartedTry,
  type Practice,
  type StartedTry,
} from "@/lib/speaking/practice";
import { parseTrend, type Trend } from "@/lib/speaking/criteria";
import { parseEstimate, type EstimateState } from "@/lib/speaking/estimate";
import { parsePronunciationTrial } from "@/lib/speaking/pronunciation-trial";
import {
  parseAnswerSaved,
  parseMicCheck,
  parseFeedback,
  parseOverview,
  parseResult,
  parseSitting,
  type Feedback,
  type MicCheck,
  type ReportKind,
  type ReportTarget,
  type Overview,
  type Result as SpeakingResult,
  type Sitting,
} from "@/lib/speaking/exam";
import {
  parseStartedTest,
  parseTestResult,
  type StartedTest,
  type TestResult,
  type submission,
} from "@/lib/reading/test";
import {
  parseRecheck,
  parseRecheckResult,
  type RecheckQuestion,
  type RecheckResult,
} from "@/lib/english/recheck";
import {
  parsePhraseAnswer,
  parsePhraseSession,
  parseCorrection,
  parseEssay,
  parseEssaySummaries,
  parseErrorPatterns,
  parseLevelResult,
  parseRoadmap,
  parseStep,
  parseVocabAnswer,
  parseVocabCheck,
  parseVocabLevels,
  parseVocabSession,
  parseWritingPrompts,
  parseWritingTest,
  parseOwnPromptCheck,
} from "./decode";
import type {
  CorrectionResult,
  PhraseAnswer,
  PhraseSession,
  Essay,
  EssaySummary,
  ErrorPatterns,
  Level,
  LevelResult,
  Roadmap,
  Step,
  VocabAnswer,
  VocabCheck,
  VocabLevels,
  VocabSession,
  WritingPrompt,
  WritingTest,
  OwnPromptCheck,
} from "./types";
import { CONSENT } from "./writing";
import {
  OWN_CONSENT,
  confirmBody,
  parseOwnTest,
  parseOwnTests,
  parseOwnSummary,
  parseKept,
  parsePassageWords,
  type OwnSummary,
  type PassageWords,
  type OwnQuestion,
  type OwnTest,
  type OwnTestSummary,
} from "@/lib/reading/own";
import {
  parseCheckpointResult,
  parseLesson,
  parseLessonSummaries,
} from "@/lib/lesson/decode";
import {
  parsePrompts,
  parseRecording,
  parseRecordingResult,
  parseRecordings,
  type Label,
  type RecordingDetail,
  type PronunciationPrompts,
  type RecordingResult,
  type RecordingRow,
} from "@/lib/pronunciation/types";
import type {
  CheckpointResult,
  LessonSummary,
  LessonView,
} from "@/lib/lesson/types";

export const VOCAB_LIST = "core-seed";

export const COURSE = "english-ielts";

type Fetch = typeof fetch;

export function englishClient(fetcher: Fetch = (...a) => fetch(...a)) {
  async function request(
    path: string,
    init: RequestInit = {},
  ): Promise<unknown> {
    let response: Response;
    try {
      response = await fetcher(`/api/backend/${path}`, {
        ...init,
        cache: "no-store",
        signal: init.signal ?? AbortSignal.timeout(25000),
      });
    } catch {
      throw new DataError("network");
    }
    if (!response.ok)
      throw new DataError(
        response.status === 503 ? "configuration" : "failed",
        response.status,
      );
    if (response.status === 204) return null;
    try {
      return await response.json();
    } catch {
      throw new DataError("contract");
    }
  }
  const post = (path: string, body: unknown) =>
    request(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  return {
    async createLearner(displayName: string): Promise<string> {
      const d = (await post("learners", { display_name: displayName })) as {
        learner_id?: unknown;
      };
      if (typeof d?.learner_id !== "string") throw new DataError("contract");
      return d.learner_id;
    },
    async startLevelTest(
      learnerId: string,
      target: Level | null,
    ): Promise<Step> {
      return parseStep(
        await post("level-tests", {
          learner_id: learnerId,
          course: COURSE,
          target,
        }),
      );
    },
    async answerLevelTest(
      learnerId: string,
      testId: string,
      itemId: string,
      answer: string,
    ): Promise<Step> {
      return parseStep(
        await post(`level-tests/${testId}/answers`, {
          learner_id: learnerId,
          item_id: itemId,
          answer,
        }),
      );
    },
    async startMilestoneTest(
      learnerId: string,
      milestone: string,
    ): Promise<Step> {
      return parseStep(
        await post(`milestones/${milestone}/tests`, {
          learner_id: learnerId,
          course: COURSE,
        }),
      );
    },
    // Lessons before practice (specs/grammar-lessons).
    async lessons(learnerId: string): Promise<LessonSummary[]> {
      const q = new URLSearchParams({ learner_id: learnerId, course: COURSE });
      return parseLessonSummaries(await request(`lessons?${q}`));
    },
    async lesson(learnerId: string, node: string): Promise<LessonView> {
      const q = new URLSearchParams({ learner_id: learnerId, course: COURSE });
      return parseLesson(await request(`lessons/${node}?${q}`));
    },
    async lessonCheckpoint(
      learnerId: string,
      node: string,
      checkpoint: string,
      answer: string,
    ): Promise<CheckpointResult> {
      return parseCheckpointResult(
        await post(`lessons/${node}/checkpoints`, {
          learner_id: learnerId,
          course: COURSE,
          checkpoint,
          answer,
        }),
      );
    },
    async startPractice(learnerId: string, node: string): Promise<Step> {
      return parseStep(
        await post(`nodes/${node}/practice`, {
          learner_id: learnerId,
          course: COURSE,
        }),
      );
    },
    async answerRun(
      learnerId: string,
      runId: string,
      itemId: string,
      answer: string,
    ): Promise<Step> {
      return parseStep(
        await post(`grammar-runs/${runId}/answers`, {
          learner_id: learnerId,
          item_id: itemId,
          answer,
        }),
      );
    },
    async vocabSession(
      learnerId: string,
      chosen?: Level | "mix",
      topic?: string,
    ): Promise<VocabSession> {
      const q = new URLSearchParams({
        learner_id: learnerId,
        list: VOCAB_LIST,
      });
      // "mix": new words from every level in turn, A1 to C1 (the server interleaves them)
      if (chosen === "mix") q.set("max_level", "C1");
      else if (chosen) q.set("level", chosen);
      if (topic) q.set("topic", topic);
      return parseVocabSession(await request(`vocab/session?${q}`));
    },
    async vocabLevels(learnerId: string, topic?: string): Promise<VocabLevels> {
      const q = new URLSearchParams({
        learner_id: learnerId,
        list: VOCAB_LIST,
      });
      if (topic) q.set("topic", topic);
      return parseVocabLevels(await request(`vocab/levels?${q}`));
    },
    async vocabAnswer(
      learnerId: string,
      itemId: string,
      answer: string,
    ): Promise<VocabAnswer> {
      return parseVocabAnswer(
        await post("vocab/answers", {
          learner_id: learnerId,
          item_id: itemId,
          answer,
        }),
      );
    },
    /** A retry in the flashcard test: graded, never scheduled. */
    async vocabCheck(itemId: string, answer: string): Promise<VocabCheck> {
      return parseVocabCheck(
        await post("vocab/checks", { item_id: itemId, answer }),
      );
    },
    async writingPrompts(learnerId: string): Promise<WritingPrompt[]> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseWritingPrompts(await request(`writing/prompts?${q}`));
    },
    async essays(learnerId: string): Promise<EssaySummary[]> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseEssaySummaries(await request(`essays?${q}`));
    },
    /** Errors repeated across the learner's essays (specs/writing/step-2.8.md). */
    async errorPatterns(learnerId: string): Promise<ErrorPatterns> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseErrorPatterns(await request(`essays/patterns?${q}`));
    },
    async essay(learnerId: string, essayId: string): Promise<Essay> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseEssay(
        await request(`essays/${encodeURIComponent(essayId)}?${q}`),
      );
    },
    /** Sends the essay with the accepted notice version; the API queues it for the worker. */
    /** Whether a typed Task 2 question can be written on (step 2.10). */
    async checkOwnPrompt(
      learnerId: string,
      text: string,
    ): Promise<OwnPromptCheck> {
      return parseOwnPromptCheck(
        await post("writing/prompts/check", { learner_id: learnerId, text }),
      );
    },
    /** Start a timed Task 2 exam; the server keeps the clock (step 2.10). */
    async startWritingTest(
      learnerId: string,
      promptId: string,
      own: string | null,
      ownParts: string[] | null = null,
    ): Promise<WritingTest> {
      return parseWritingTest(
        await post("writing/tests", {
          learner_id: learnerId,
          prompt_id: promptId,
          ...(own === null ? {} : { own_prompt: own }),
          ...(own !== null && ownParts ? { own_parts: ownParts } : {}),
        }),
        promptId,
      );
    },
    async submitEssay(
      learnerId: string,
      promptId: string,
      text: string,
      extra: {
        own?: string | null;
        ownParts?: string[] | null;
        testId?: string | null;
      } = {},
    ): Promise<string> {
      const d = (await post("essays", {
        learner_id: learnerId,
        prompt_id: promptId,
        text,
        consent: CONSENT,
        ...(extra.own ? { own_prompt: extra.own } : {}),
        ...(extra.own && extra.ownParts ? { own_parts: extra.ownParts } : {}),
        ...(extra.testId ? { test_id: extra.testId } : {}),
      })) as { essay_id?: unknown };
      if (typeof d?.essay_id !== "string") throw new DataError("contract");
      return d.essay_id;
    },
    /** One self-correction try, or `null` with `showAnswer` to see the correction. */
    async correctSentence(
      learnerId: string,
      essayId: string,
      issueId: number,
      sentence: string | null,
      showAnswer = false,
    ): Promise<CorrectionResult> {
      return parseCorrection(
        await post(`essays/${encodeURIComponent(essayId)}/corrections`, {
          learner_id: learnerId,
          issue_id: issueId,
          sentence,
          show_answer: showAnswer,
        }),
      );
    },
    async requestRewrite(
      learnerId: string,
      essayId: string,
      paragraph: number,
    ): Promise<string> {
      const d = (await post(`essays/${encodeURIComponent(essayId)}/rewrites`, {
        learner_id: learnerId,
        paragraph,
      })) as { rewrite_id?: unknown };
      if (typeof d?.rewrite_id !== "string") throw new DataError("contract");
      return d.rewrite_id;
    },
    async savePhrase(
      learnerId: string,
      rewriteId: string,
      change: number,
    ): Promise<string> {
      const d = (await post("phrases", {
        learner_id: learnerId,
        rewrite_id: rewriteId,
        change,
      })) as { phrase_id?: unknown };
      if (typeof d?.phrase_id !== "string") throw new DataError("contract");
      return d.phrase_id;
    },
    async phraseSession(learnerId: string): Promise<PhraseSession> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePhraseSession(await request(`phrases/session?${q}`));
    },
    async answerPhrase(
      learnerId: string,
      phraseId: string,
      answer: string,
    ): Promise<PhraseAnswer> {
      return parsePhraseAnswer(
        await post("phrases/answers", {
          learner_id: learnerId,
          phrase_id: phraseId,
          answer,
        }),
      );
    },
    // Pronunciation (specs/pronunciation/step-3.1.md).
    async pronunciationPrompts(
      learnerId: string,
    ): Promise<PronunciationPrompts> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePrompts(await request(`pronunciation/prompts?${q}`));
    },
    async sendRecording(
      learnerId: string,
      promptId: string,
      consent: string,
      keep: boolean,
      wav: ArrayBuffer,
    ): Promise<RecordingResult> {
      const q = new URLSearchParams({
        learner_id: learnerId,
        prompt_id: promptId,
        consent,
        keep: String(keep),
      });
      return parseRecordingResult(
        await request(`recordings?${q}`, {
          method: "POST",
          headers: { "Content-Type": "audio/wav" },
          body: wav,
        }),
      );
    },
    /** The owner's Reading review queue (specs/listening-reading/step-4.2c.md). */
    async readingTexts(learnerId: string): Promise<TextSummary[]> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseTexts(await request(`reading/texts?${q}`));
    },
    /** A Reading test taken outside the app (specs/listening-reading/step-4.3d.md). */
    async submitOwnTest(
      learnerId: string,
      paste: {
        passage: string;
        questions: string;
        key: string;
        answers: string;
        progressTest: boolean;
      },
    ): Promise<string> {
      const d = record(
        await post("reading/own-tests", {
          learner_id: learnerId,
          consent: OWN_CONSENT,
          passage: paste.passage,
          questions: paste.questions,
          key: paste.key,
          answers: paste.answers,
          progress_test: paste.progressTest,
        }),
      );
      return string(d.id);
    },
    async ownTests(learnerId: string): Promise<OwnTestSummary[]> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseOwnTests(await request(`reading/own-tests?${q}`));
    },
    async ownTest(learnerId: string, id: string): Promise<OwnTest> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseOwnTest(
        await request(`reading/own-tests/${encodeURIComponent(id)}?${q}`),
      );
    },
    async confirmOwnTest(
      learnerId: string,
      id: string,
      questions: OwnQuestion[],
      position: number | null = null,
    ): Promise<OwnTest> {
      return parseOwnTest(
        await post(`reading/own-tests/${encodeURIComponent(id)}/confirm`, {
          learner_id: learnerId,
          questions: confirmBody(questions),
          position,
        }),
      );
    },
    async ownTestWords(learnerId: string, id: string): Promise<PassageWords> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePassageWords(
        await request(`reading/own-tests/${encodeURIComponent(id)}/words?${q}`),
      );
    },
    async keepOwnTestWords(
      learnerId: string,
      id: string,
      forms: string[],
    ): Promise<{ added: number; already: number }> {
      return parseKept(
        await post(`reading/own-tests/${encodeURIComponent(id)}/words`, {
          learner_id: learnerId,
          forms,
        }),
      );
    },
    async ownSummary(learnerId: string): Promise<OwnSummary> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseOwnSummary(await request(`reading/own-tests/summary?${q}`));
    },
    async deleteOwnTest(learnerId: string, id: string): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await request(`reading/own-tests/${encodeURIComponent(id)}?${q}`, {
        method: "DELETE",
      });
    },
    async readingText(learnerId: string, slug: string): Promise<ReadingText> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseText(
        await request(`reading/texts/${encodeURIComponent(slug)}?${q}`),
      );
    },
    async startReadingTest(
      learnerId: string,
      slug: string,
    ): Promise<StartedTest> {
      return parseStartedTest(
        await post(`reading/texts/${encodeURIComponent(slug)}/tests`, {
          learner_id: learnerId,
        }),
      );
    },
    async submitReadingTest(
      learnerId: string,
      testId: string,
      answers: ReturnType<typeof submission>,
    ): Promise<TestResult> {
      return parseTestResult(
        await post(`reading/tests/${encodeURIComponent(testId)}/submit`, {
          learner_id: learnerId,
          answers,
        }),
      );
    },
    /** Listening from the Reading bank (specs/listening-reading/step-4.4b.md). */
    async listeningTexts(learnerId: string): Promise<ListeningTexts> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseListeningTexts(await request(`listening/texts?${q}`));
    },
    async listeningText(
      learnerId: string,
      slug: string,
    ): Promise<ListeningText> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseListeningText(
        await request(`listening/texts/${encodeURIComponent(slug)}?${q}`),
      );
    },
    /** Saying a vocabulary word (specs/pronunciation/step-3.7.md). */
    async sayStatus(learnerId: string): Promise<SayStatus> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseSayStatus(await request(`vocab/say/status?${q}`));
    },
    /** The sounds this learner most often misses across words (step 3.7b). */
    async sayFocus(learnerId: string): Promise<Focus> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseFocus(await request(`vocab/say/focus?${q}`));
    },
    async sayWord(
      learnerId: string,
      word: string,
      consent: string,
      wav: ArrayBuffer,
      take: string,
    ): Promise<SayResult> {
      // `take`: one id per recording, so analysing it again is the same attempt.
      const q = new URLSearchParams({
        learner_id: learnerId,
        word,
        consent,
        take,
      });
      return parseSayResult(
        await request(`vocab/say?${q}`, {
          method: "POST",
          headers: { "Content-Type": "audio/wav" },
          body: wav,
        }),
      );
    },
    /** Shadowing sentences (step 4.4d): shown and voiced, never dictation sentences. */
    async shadowTexts(learnerId: string): Promise<ShadowTexts> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseShadowTexts(await request(`shadowing/texts?${q}`));
    },
    async shadowText(learnerId: string, slug: string): Promise<ShadowText> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseShadowText(
        await request(`shadowing/texts/${encodeURIComponent(slug)}?${q}`),
      );
    },
    /** The proxied WAV of one sentence, made by the server voice (never the text itself). */
    /** Whole passages to listen to (specs/listening-reading/step-4.4c.md). */
    async listeningPassages(learnerId: string): Promise<PassageList> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePassageList(await request(`listening/passages?${q}`));
    },
    async listeningPassage(
      learnerId: string,
      slug: string,
    ): Promise<PassageView> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePassageView(
        await request(`listening/passages/${encodeURIComponent(slug)}?${q}`),
      );
    },
    passageAudioUrl(
      slug: string,
      part: number,
      pace: "normal" | "slow",
    ): string {
      const q = new URLSearchParams({ pace });
      return `/api/backend/listening/passages/${encodeURIComponent(slug)}/audio/${part}?${q}`;
    },
    async submitPassage(
      learnerId: string,
      slug: string,
      answers: Record<string, unknown>,
    ): Promise<PassageResult> {
      return parsePassageResult(
        await post(`listening/passages/${encodeURIComponent(slug)}/submit`, {
          learner_id: learnerId,
          answers,
        }),
      );
    },
    listeningAudioUrl(itemId: string, pace: "normal" | "slow"): string {
      const q = new URLSearchParams({ pace });
      return `/api/backend/listening/items/${encodeURIComponent(itemId)}/audio?${q}`;
    },
    async answerListening(
      learnerId: string,
      itemId: string,
      answer: string,
    ): Promise<ListeningResult> {
      return parseListeningResult(
        await post(`listening/items/${encodeURIComponent(itemId)}/answer`, {
          learner_id: learnerId,
          answer,
        }),
      );
    },
    async answerReading(
      learnerId: string,
      itemId: string,
      answer: Answer,
    ): Promise<AnswerResult> {
      return parseAnswer(
        await post(`reading/items/${encodeURIComponent(itemId)}/answer`, {
          learner_id: learnerId,
          answer,
        }),
      );
    },
    async flagReadingExplanation(
      learnerId: string,
      itemId: string,
      reason?: string,
    ): Promise<ExplanationFlagResult> {
      return parseFlagResult(
        await post(
          `reading/items/${encodeURIComponent(itemId)}/explanation-flag`,
          {
            learner_id: learnerId,
            ...(reason ? { reason } : {}),
          },
        ),
      );
    },
    async maps(learnerId: string): Promise<Maps> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseMaps(await request(`maps?${q}`));
    },
    async today(learnerId: string, minutes = 40): Promise<Today> {
      const q = new URLSearchParams({
        learner_id: learnerId,
        minutes: String(minutes),
      });
      return parseToday(await request(`today?${q}`));
    },
    async week(learnerId: string): Promise<StudyWeek> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseWeek(await request(`today/week?${q}`));
    },
    async dictionary(
      query: string,
      signal?: AbortSignal,
    ): Promise<DictionaryResult> {
      const q = new URLSearchParams({ q: query, list: VOCAB_LIST });
      return parseDictionary(
        await request(`vocab/search?${q}`, signal ? { signal } : {}),
      );
    },
    async recheckNext(learnerId: string): Promise<RecheckQuestion | null> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseRecheck(await request(`rechecks/next?${q}`));
    },
    async recheckAnswer(
      learnerId: string,
      id: string,
      answer: string,
    ): Promise<RecheckResult> {
      return parseRecheckResult(
        await post(`rechecks/${encodeURIComponent(id)}/answer`, {
          learner_id: learnerId,
          answer,
        }),
      );
    },
    async readingReview(
      learnerId: string,
      status: ReviewStatus,
    ): Promise<ReviewQueue> {
      const q = new URLSearchParams({ learner_id: learnerId, status });
      return parseQueue(await request(`reading/review?${q}`));
    },
    async reviewTexts(learnerId: string): Promise<ReviewTexts> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseReviewTexts(await request(`reading/review/texts?${q}`));
    },
    async reviewText(learnerId: string, slug: string): Promise<PassageReview> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePassageReview(
        await request(`reading/review/texts/${encodeURIComponent(slug)}?${q}`),
      );
    },
    async decideReading(
      learnerId: string,
      itemId: string,
      body: {
        decision: "approve" | "reject";
        reason?: RejectReason;
        note?: string;
        seconds?: number;
      },
    ): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await post(`reading/review/${encodeURIComponent(itemId)}?${q}`, body);
    },
    async recordings(learnerId: string): Promise<RecordingRow[]> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseRecordings(await request(`recordings?${q}`));
    },
    async recording(learnerId: string, id: string): Promise<RecordingDetail> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseRecording(
        await request(`recordings/${encodeURIComponent(id)}?${q}`),
      );
    },
    /** The proxied WAV of a kept recording, for the owner's labelling (step 3.3b). */
    recordingAudioUrl(learnerId: string, id: string): string {
      const q = new URLSearchParams({ learner_id: learnerId });
      return `/api/backend/recordings/${encodeURIComponent(id)}/audio?${q}`;
    },
    async saveLabels(
      learnerId: string,
      id: string,
      labels: { target: number; label: Label }[],
    ): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await post(`recordings/${encodeURIComponent(id)}/labels?${q}`, {
        labels,
      });
    },
    // The Speaking examiner test (specs/speaking/step-5.4a.md), owner only.
    async speakingTests(learnerId: string): Promise<Overview> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseOverview(await request(`speaking/tests?${q}`));
    },
    async startSpeakingTest(
      learnerId: string,
      testId: string,
      consent: string,
      keep: boolean,
    ): Promise<Sitting> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseSitting(
        await post(`speaking/tests?${q}`, { test_id: testId, consent, keep }),
      );
    },
    async speakingMicCheck(
      learnerId: string,
      wav: ArrayBuffer,
    ): Promise<MicCheck> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseMicCheck(
        await request(`speaking/mic-check?${q}`, {
          method: "POST",
          headers: { "Content-Type": "audio/wav" },
          body: wav,
        }),
      );
    },
    async speakingAnswer(
      learnerId: string,
      sittingId: string,
      questionId: string,
      wav: ArrayBuffer,
    ): Promise<{ id: string }> {
      const q = new URLSearchParams({
        learner_id: learnerId,
        question: questionId,
      });
      return parseAnswerSaved(
        await request(
          `speaking/tests/${encodeURIComponent(sittingId)}/answers?${q}`,
          {
            method: "POST",
            headers: { "Content-Type": "audio/wav" },
            body: wav,
            signal: AbortSignal.timeout(60000),
          },
        ),
      );
    },
    async finishSpeakingTest(
      learnerId: string,
      sittingId: string,
    ): Promise<SpeakingResult> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseResult(
        await post(
          `speaking/tests/${encodeURIComponent(sittingId)}/finish?${q}`,
          {},
        ),
      );
    },
    async speakingResult(
      learnerId: string,
      sittingId: string,
    ): Promise<SpeakingResult> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseResult(
        await request(`speaking/tests/${encodeURIComponent(sittingId)}?${q}`),
      );
    },
    async speakingPronunciationTrial(
      learnerId: string,
      sittingId: string,
      signal?: AbortSignal,
    ) {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePronunciationTrial(
        await request(
          `speaking/tests/${encodeURIComponent(sittingId)}/pronunciation-trial?${q}`,
          { signal },
        ),
      );
    },
    async requestSpeakingPronunciationTrial(
      learnerId: string,
      sittingId: string,
      consent: string,
      answerIds: string[],
    ) {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePronunciationTrial(
        await post(
          `speaking/tests/${encodeURIComponent(sittingId)}/pronunciation-trial?${q}`,
          { consent, answer_ids: answerIds },
        ),
      );
    },
    /** Step 5.3b: ask for the model's feedback on an answer's transcript (after the notice). */
    async requestSpeakingFeedback(
      learnerId: string,
      answerId: string,
      consent: string,
    ): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await post(
        `speaking/answers/${encodeURIComponent(answerId)}/feedback?${q}`,
        { consent },
      );
    },
    async speakingFeedback(
      learnerId: string,
      answerId: string,
    ): Promise<Feedback> {
      const q = new URLSearchParams({ learner_id: learnerId });
      const f = parseFeedback(
        await request(
          `speaking/answers/${encodeURIComponent(answerId)}/feedback?${q}`,
        ),
      );
      if (f === null) throw new DataError("contract");
      return f;
    },
    /** Step 5.11: ask for a trial band range for a finished test (after the notice). */
    async requestSpeakingEstimate(
      learnerId: string,
      sittingId: string,
      consent: string,
    ): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await post(
        `speaking/tests/${encodeURIComponent(sittingId)}/estimate?${q}`,
        { consent },
      );
    },
    async speakingEstimate(
      learnerId: string,
      sittingId: string,
    ): Promise<EstimateState> {
      const q = new URLSearchParams({ learner_id: learnerId });
      const e = parseEstimate(
        await request(
          `speaking/tests/${encodeURIComponent(sittingId)}/estimate?${q}`,
        ),
      );
      if (e === null) throw new DataError("contract");
      return e;
    },
    /** Step 5.8: the criteria numbers of the last finished tests and the rater's own criterion bands. */
    async speakingTrend(learnerId: string): Promise<Trend> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseTrend(await request(`speaking/trend?${q}`));
    },
    /** Step 5.9: report that a hint, an AI point or the transcript is wrong. */
    async reportSpeaking(
      learnerId: string,
      answerId: string,
      body: {
        target: ReportTarget;
        kind: ReportKind;
        ref: Record<string, unknown>;
        said: string | null;
        note: string | null;
      },
    ): Promise<string> {
      const q = new URLSearchParams({ learner_id: learnerId });
      const made = await post(
        `speaking/answers/${encodeURIComponent(answerId)}/reports?${q}`,
        body,
      );
      return string(record(made).id);
    },
    async unreportSpeaking(learnerId: string, reportId: string): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await request(`speaking/reports/${encodeURIComponent(reportId)}?${q}`, {
        method: "DELETE",
      });
    },
    speakingAudioUrl(learnerId: string, answerId: string): string {
      const q = new URLSearchParams({ learner_id: learnerId });
      return `/api/backend/speaking/answers/${encodeURIComponent(answerId)}/audio?${q}`;
    },
    /** An invited tester joins (specs/speaking/step-5.5.md); the proxy keeps the session in a cookie. */
    async redeemInvite(token: string): Promise<Joined> {
      return parseJoined(await post("testers/redeem", { token }));
    },
    async acceptResearchNotice(version: string): Promise<void> {
      await post("testers/research-consent", { version });
    },
    /** Guided practice (specs/speaking/step-5.4b.md): a try of one question, or a repeat of one. */
    async startSpeakingPractice(
      learnerId: string,
      pick: {
        testId: string;
        questionId: string;
        consent: string;
        keep: boolean;
        previousId: string | null;
      },
    ): Promise<StartedTry> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parseStartedTry(
        await post(`speaking/practice?${q}`, {
          test_id: pick.testId,
          question_id: pick.questionId,
          consent: pick.consent,
          keep: pick.keep,
          previous_id: pick.previousId,
        }),
      );
    },
    async speakingPractice(
      learnerId: string,
      tryId: string,
    ): Promise<Practice> {
      const q = new URLSearchParams({ learner_id: learnerId });
      return parsePractice(
        await request(`speaking/practice/${encodeURIComponent(tryId)}?${q}`),
      );
    },
    async deleteSpeakingTest(
      learnerId: string,
      sittingId: string,
    ): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await request(`speaking/tests/${encodeURIComponent(sittingId)}?${q}`, {
        method: "DELETE",
      });
    },
    async deleteRecording(learnerId: string, id: string): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await request(`recordings/${encodeURIComponent(id)}?${q}`, {
        method: "DELETE",
      });
    },
    async deleteEssay(learnerId: string, essayId: string): Promise<void> {
      const q = new URLSearchParams({ learner_id: learnerId });
      await request(`essays/${encodeURIComponent(essayId)}?${q}`, {
        method: "DELETE",
      });
    },
    async roadmap(learnerId: string): Promise<Roadmap> {
      const q = new URLSearchParams({ learner_id: learnerId, course: COURSE });
      return parseRoadmap(await request(`roadmap?${q}`));
    },
  };
}

export function levelResultOf(step: Step): LevelResult | null {
  return step.finished ? parseLevelResult(step.finished) : null;
}

export type EnglishClient = ReturnType<typeof englishClient>;
