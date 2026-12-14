import { useCreditScore } from '../api/queries'
import type { CreditScore, ScoreReason } from '../api/types'
import { ErrorState, LoadingRows } from '../components/States'
import { formatDecimal, formatLei, formatPercent, plural } from '../lib/format'

// The API decides eligibility. This number only draws the threshold mark,
// and must match ELIGIBILITY_THRESHOLD in backend/scoring/training.py.
const ELIGIBILITY_THRESHOLD = 60

const MODEL_LABELS: Record<string, string> = {
  logistic_regression: 'regresia logistică',
  gaussian_naive_bayes: 'Naive Bayes gaussian',
}

function reasonValue(reason: ScoreReason): string {
  switch (reason.feature) {
    case 'avg_monthly_income':
      return formatLei(reason.value, 2)
    case 'expense_ratio':
    case 'balance_volatility':
      return formatPercent(reason.value)
    case 'low_balance_days':
    case 'account_age_days':
      return plural(reason.value, 'zi', 'zile')
    default:
      return formatDecimal(reason.value, 2)
  }
}

export function ScorePage() {
  const score = useCreditScore()

  return (
    <>
      <title>Scor de credit · ShieldBank</title>
      <h1 className="text-heading font-semibold">Scor de credit</h1>
      <p className="mt-2 max-w-prose">
        Scorul vine din istoricul tranzacțiilor tale din ultimele 90 de zile, pe toate conturile.
      </p>
      <div className="mt-6">
        {score.isPending && <LoadingRows rows={3} />}
        {score.isError && <ErrorState error={score.error} onRetry={() => score.refetch()} />}
        {score.data && <ScoreResult result={score.data} />}
      </div>
    </>
  )
}

function ScoreResult({ result }: { result: CreditScore }) {
  if (result.model === 'insufficient_history') {
    return (
      <section className="rounded-panel border border-line bg-surface p-5 md:p-8">
        <h2 className="text-title font-semibold">Încă nu avem un scor pentru tine</h2>
        <p className="mt-2">
          {result.detail} Scorul apare după ce conturile tale au câteva luni de tranzacții.
        </p>
      </section>
    )
  }

  return (
    <div className="grid items-start gap-6 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <section
        aria-labelledby="score-title"
        className="rounded-panel border border-line bg-surface p-5 md:p-8"
      >
        <h2 id="score-title" className="text-label font-semibold">
          Scorul tău
        </h2>
        <p className="mt-2 font-semibold">
          <span className="text-display">{result.score}</span>
          <span className="text-title text-muted"> din 100</span>
        </p>

        <ScoreScale score={result.score} />

        <p
          className={`mt-8 text-title font-semibold ${result.eligible ? 'text-good' : 'text-bad'}`}
        >
          {result.eligible ? 'Eligibil pentru credit' : 'Neeligibil pentru credit'}
        </p>
        <p className="mt-1 text-label text-muted">
          Calculat cu {MODEL_LABELS[result.model] ?? result.model}.
        </p>
      </section>

      <section
        aria-labelledby="reasons-title"
        className="rounded-panel border border-line bg-surface p-5 md:p-8"
      >
        <h2 id="reasons-title" className="text-title font-semibold">
          Ce a contat cel mai mult
        </h2>
        <ul className="mt-4 flex flex-col">
          {result.reasons.map((reason) => (
            <li
              key={reason.feature}
              className="flex items-baseline justify-between gap-4 border-b border-line py-4 last:border-b-0"
            >
              <span className="flex flex-col">
                <span className="font-semibold">{reason.label}</span>
                <span className="text-label text-muted">{reasonValue(reason)}</span>
              </span>
              <span
                className={`shrink-0 text-label font-semibold ${
                  reason.effect === 'positive' ? 'text-good' : 'text-bad'
                }`}
              >
                {reason.effect === 'positive' ? 'crește scorul' : 'scade scorul'}
              </span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

function ScoreScale({ score }: { score: number }) {
  return (
    <div className="mt-6" aria-hidden="true">
      <div className="relative h-2 rounded-control bg-line">
        <div className="h-full rounded-control bg-primary" style={{ width: `${score}%` }} />
        <div
          className="absolute -top-2 h-6 w-0.5 bg-primary"
          style={{ left: `${ELIGIBILITY_THRESHOLD}%` }}
        />
      </div>
      <div className="relative mt-2 h-5 text-label text-muted">
        <span className="absolute left-0">0</span>
        <span
          className="absolute -translate-x-1/2 font-semibold text-primary"
          style={{ left: `${ELIGIBILITY_THRESHOLD}%` }}
        >
          Prag: {ELIGIBILITY_THRESHOLD}
        </span>
        <span className="absolute right-0">100</span>
      </div>
    </div>
  )
}
