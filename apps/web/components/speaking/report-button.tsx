"use client";
import { createContext, useContext, useState, type ReactNode } from "react";
import { problemText } from "@/components/english/problem";
import { useLearner } from "@/components/english/use-learner";
import { englishClient } from "@/lib/english/client";
import type { Report, ReportKind, ReportTarget } from "@/lib/speaking/exam";
import { vi } from "@/messages/vi";

const t = vi.english.speakingTest;

interface Ctx {
  answerId: string;
  reports: Report[];
  add: (r: Report) => void;
  remove: (id: string) => void;
}
const ReportContext = createContext<Ctx | null>(null);

const REF_KEYS = ["text", "suggestion", "start_s", "end_s", "quote"] as const;
/** A reference to a hint or a point, compared the way the server stores it (keys sorted, numbers to 2 places). */
export function refKey(ref: Record<string, unknown>): string {
  const out: Record<string, unknown> = {};
  for (const k of REF_KEYS) {
    const v = ref[k];
    if (v === null || v === undefined) continue;
    out[k] =
      typeof v === "number"
        ? Math.round(v * 100) / 100
        : typeof v === "string"
          ? v.trim().slice(0, 400)
          : v;
  }
  return JSON.stringify(out);
}

const KINDS_FOR: Record<ReportTarget, ReportKind[]> = {
  hint: ["not_an_error", "misheard", "wrong_suggestion", "other"],
  ai_point: [
    "not_an_error",
    "misheard",
    "wrong_suggestion",
    "invented",
    "other",
  ],
  transcript: ["misheard"],
};

/** Gives every report button inside an answer the answer's reports (specs/speaking/step-5.9.md). */
export function ReportProvider({
  answerId,
  initial,
  children,
}: {
  answerId: string;
  initial: Report[];
  children: ReactNode;
}) {
  const [reports, setReports] = useState(initial);
  const value: Ctx = {
    answerId,
    reports,
    add: (r) =>
      setReports((all) => [
        ...all.filter(
          (x) => !(x.target === r.target && refKey(x.ref) === refKey(r.ref)),
        ),
        r,
      ]),
    remove: (id) => setReports((all) => all.filter((x) => x.id !== id)),
  };
  return (
    <ReportContext.Provider value={value}>{children}</ReportContext.Provider>
  );
}

/** "báo lỗi" next to a hint, an AI point or the transcript: one click, a kind, an optional note. Your
 *  opinion, kept as feedback: it never changes what the app thinks. */
export function ReportButton({
  target,
  what,
}: {
  target: ReportTarget;
  what: Record<string, unknown>;
}) {
  const ctx = useContext(ReportContext);
  const { learner } = useLearner();
  const [open, setOpen] = useState(false);
  const [kind, setKind] = useState<ReportKind>(KINDS_FOR[target][0]!);
  const [note, setNote] = useState("");
  const [said, setSaid] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!ctx || !learner) return null;
  const existing = ctx.reports.find(
    (r) => r.target === target && refKey(r.ref) === refKey(what),
  );

  async function send() {
    setBusy(true);
    setError(null);
    try {
      const id = await englishClient().reportSpeaking(learner!, ctx!.answerId, {
        target,
        kind,
        ref: what,
        said: target === "transcript" && said.trim() ? said.trim() : null,
        note: note.trim() || null,
      });
      ctx!.add({
        id,
        target,
        kind,
        ref: what,
        said: target === "transcript" && said.trim() ? said.trim() : null,
        note: note.trim() || null,
      });
      setOpen(false);
    } catch (e) {
      setError(problemText(e));
    } finally {
      setBusy(false);
    }
  }

  async function undo() {
    if (!existing) return;
    try {
      await englishClient().unreportSpeaking(learner!, existing.id);
      ctx!.remove(existing.id);
    } catch (e) {
      setError(problemText(e));
    }
  }

  if (existing)
    return (
      <span className="nt-report" data-testid="reported">
        <span className="en-muted small">
          {t.reportDone(t.reportKinds[existing.kind] ?? existing.kind)}
        </span>{" "}
        <button
          type="button"
          className="nt-report-link"
          onClick={() => void undo()}
        >
          {t.reportUndo}
        </button>
      </span>
    );
  return (
    <span className="nt-report">
      <button
        type="button"
        className="nt-report-link"
        data-testid={`report-${target}`}
        onClick={() => setOpen((o) => !o)}
      >
        {target === "transcript" ? t.reportTranscript : t.report}
      </button>
      {open && (
        <span className="nt-report-form" data-testid="report-form">
          {target !== "transcript" &&
            KINDS_FOR[target].map((k) => (
              <label key={k}>
                <input
                  type="radio"
                  name={`kind-${ctx.answerId}-${target}-${refKey(what)}`}
                  checked={kind === k}
                  onChange={() => setKind(k)}
                />{" "}
                {t.reportKinds[k]}
              </label>
            ))}
          {target === "transcript" && (
            <label>
              {t.reportSaid}
              <textarea
                rows={3}
                lang="en"
                value={said}
                maxLength={4000}
                onChange={(e) => setSaid(e.target.value)}
              />
            </label>
          )}
          <input
            type="text"
            maxLength={300}
            placeholder={t.reportNote}
            value={note}
            onChange={(e) => setNote(e.target.value)}
          />
          <button
            type="button"
            className="en-button small"
            disabled={busy}
            onClick={() => void send()}
          >
            {busy ? t.reportSending : t.reportSend}
          </button>
          {error && <span className="en-feedback is-wrong"> {error}</span>}
        </span>
      )}
    </span>
  );
}
