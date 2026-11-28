"use client";
import type { Trend } from "@/lib/speaking/criteria";
import { vi } from "@/messages/vi";

const t = vi.english.speakingTest;
const dash = "–";

function n(v: number | null, digits = 1): string {
  return v === null ? dash : v.toFixed(digits);
}
function pct(v: number | null): string {
  return v === null ? dash : `${(v * 100).toFixed(0)}%`;
}

/** The criteria numbers of the last tests side by side, and the rater's own criterion bands (step 5.8):
 *  numbers only; the bands are the rater's, entered by the owner, never computed here. */
export function TrendTable({
  trend,
  currentId,
}: {
  trend: Trend;
  currentId: string;
}) {
  return (
    <section className="nt-criteria" data-testid="trend">
      <h2>{t.trendTitle}</h2>
      {trend.sittings.length === 0 ? (
        <p className="en-muted">{t.trendEmpty}</p>
      ) : (
        <>
          <p className="en-muted small">{t.trendNote}</p>
          <table className="nt-trend">
            <thead>
              <tr>
                <th>{t.trendDate}</th>
                <th>{t.rowSpeechRate}</th>
                <th>{t.rowPausesInside}</th>
                <th>{t.rowFillers}</th>
                <th>{t.rowBeyondB1}</th>
                <th>{t.rowHints}</th>
              </tr>
            </thead>
            <tbody>
              {trend.sittings.map((s) => (
                <tr key={s.id}>
                  <td>
                    {new Date(s.started_at).toLocaleDateString("vi-VN")}
                    {s.id === currentId ? ` ${t.trendThis}` : ""}
                  </td>
                  <td>{n(s.fluency.speech_rate, 0)}</td>
                  <td>{n(s.fluency.pauses_inside_per_minute)}</td>
                  <td>{n(s.fluency.fillers_per_100_words)}</td>
                  <td>{pct(s.vocabulary.beyond_b1_share)}</td>
                  <td>{n(s.grammar.hints_per_100_words)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      <h3>{t.ratedTitle}</h3>
      {trend.rated.length === 0 ? (
        <p className="en-muted small">{t.ratedEmpty}</p>
      ) : (
        <>
          <p className="en-muted small">{t.ratedNote}</p>
          <table className="nt-trend" data-testid="rated">
            <thead>
              <tr>
                <th>{t.trendDate}</th>
                <th>{t.criteriaShort.fluency}</th>
                <th>{t.criteriaShort.vocabulary}</th>
                <th>{t.criteriaShort.grammar}</th>
                <th>{t.criteriaShort.pronunciation}</th>
                <th>{t.ratedBand}</th>
              </tr>
            </thead>
            <tbody>
              {trend.rated.map((r) => (
                <tr key={`${r.taken_on}-${r.paper}`}>
                  <td>
                    {new Date(r.taken_on).toLocaleDateString("vi-VN")} ·{" "}
                    {t.ratedBy[r.marked_by] ?? r.marked_by}
                  </td>
                  <td>{r.criteria.fc}</td>
                  <td>{r.criteria.lr}</td>
                  <td>{r.criteria.gra}</td>
                  <td>{r.criteria.p}</td>
                  <td>{r.band === null ? dash : r.band.toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  );
}
