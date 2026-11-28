"use client";
import type { RaterReview, Result } from "@/lib/speaking/exam";
import { vi } from "@/messages/vi";

const t = vi.english.speakingTest;
const ORDER = ["fc", "lr", "gra", "p"] as const;

/** What a rater wrote about this test (step 5.10): their own bands and comments, nothing more. */
export function RaterReviews({
  reviews,
  questions,
}: {
  reviews: RaterReview[];
  questions: Result["questions"];
}) {
  const questionOf = (answerId: string) =>
    questions.find((q) => q.answer?.id === answerId)?.text ?? "";
  return (
    <section className="nt-criteria" data-testid="rater-reviews">
      <h2>{t.raterTitle}</h2>
      <p className="en-muted small">{t.raterNote}</p>
      {reviews.map((r) => (
        <article key={`${r.rater}-${r.at}`}>
          <p>
            {t.raterBy}: <strong>{r.rater}</strong> ·{" "}
            {new Date(r.at).toLocaleDateString("vi-VN")}
          </p>
          <dl>
            {ORDER.map((c) => (
              <div key={c}>
                <dt>{t.raterCriteria[c]}</dt>
                <dd>{r.bands[c] ?? "–"}</dd>
              </div>
            ))}
            <div>
              <dt>{t.raterOverall}</dt>
              <dd>{r.overall ?? t.raterNoOverall}</dd>
            </div>
          </dl>
          {r.comment && <p>{r.comment}</p>}
          {r.segments.length > 0 && (
            <>
              <h3>{t.raterSegments}</h3>
              <ul>
                {r.segments.map((s, i) => (
                  <li key={i}>
                    <q lang="en">{s.quote}</q> — {s.comment}
                    {questionOf(s.answerId) && (
                      <small className="en-muted" lang="en">
                        {" "}
                        ({questionOf(s.answerId)})
                      </small>
                    )}
                  </li>
                ))}
              </ul>
            </>
          )}
        </article>
      ))}
    </section>
  );
}
