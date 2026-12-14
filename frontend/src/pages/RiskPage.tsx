import { useState, type FormEvent } from 'react'

import { useRiskSimulation } from '../api/queries'
import type { Benchmark, RiskResult } from '../api/types'
import { Button } from '../components/Button'
import { LossHistogram } from '../components/LossHistogram'
import { ErrorState } from '../components/States'
import { formatDecimal, formatLei, formatPercent, plural } from '../lib/format'

const SIMULATION_OPTIONS = [10_000, 100_000, 200_000]

export function RiskPage() {
  const [simulations, setSimulations] = useState(100_000)
  const simulation = useRiskSimulation()

  function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    simulation.mutate(simulations)
  }

  return (
    <>
      <title>Risc · ShieldBank</title>
      <h1 className="text-heading font-semibold">Risc</h1>
      <p className="mt-2 max-w-prose">
        Simulăm următoarele 30 de zile ale conturilor tale de mii de ori și vedem cât poți pierde în
        cele mai proaste scenarii.
      </p>

      <form
        onSubmit={run}
        className="mt-6 flex flex-col gap-5 rounded-panel border border-line bg-surface p-5 md:flex-row md:items-end md:justify-between md:p-6"
      >
        <fieldset>
          <legend className="text-label font-semibold">Câte simulări</legend>
          <div className="mt-2 flex overflow-hidden rounded-control border border-muted">
            {SIMULATION_OPTIONS.map((option) => (
              <label
                key={option}
                className="flex h-11 flex-1 cursor-pointer items-center justify-center border-muted px-4 transition-colors duration-200 not-first:border-l has-checked:bg-primary has-checked:font-semibold has-checked:text-surface has-focus-visible:outline-2 has-focus-visible:-outline-offset-4 has-focus-visible:outline-primary has-checked:has-focus-visible:outline-surface md:flex-none"
              >
                <input
                  type="radio"
                  name="simulations"
                  value={option}
                  checked={simulations === option}
                  onChange={() => setSimulations(option)}
                  className="sr-only"
                />
                {formatDecimal(option, 0)}
              </label>
            ))}
          </div>
        </fieldset>
        <Button type="submit" className="h-12" disabled={simulation.isPending}>
          {simulation.isPending
            ? `Se simulează ${plural(simulations, 'scenariu', 'scenarii')}…`
            : 'Rulează simularea'}
        </Button>
      </form>

      <div className="mt-6" aria-live="polite">
        {simulation.isIdle && (
          <p className="max-w-prose">
            Alege câte scenarii vrei și apasă „Rulează simularea”. Rezultatul apare aici.
          </p>
        )}
        {simulation.isError && <ErrorState error={simulation.error} />}
        {simulation.data && <RiskResults result={simulation.data} />}
      </div>
    </>
  )
}

function lossSentence(share: number, value: number, horizonDays: number): string {
  if (value <= 0) {
    return `În ${share} din 100 de scenarii nu pierzi bani în ${horizonDays} de zile.`
  }
  return `În ${share} din 100 de scenarii pierzi cel mult ${formatLei(value)} în ${horizonDays} de zile.`
}

function RiskResults({ result }: { result: RiskResult }) {
  if (result.portfolio_value === 0) {
    return <p>Nu ai bani în conturi, deci simularea nu are ce pierde.</p>
  }

  const figures = [
    {
      label: 'VaR 95%',
      value: result.var_95,
      sentence: lossSentence(95, result.var_95, result.horizon_days),
    },
    {
      label: 'VaR 99%',
      value: result.var_99,
      sentence: lossSentence(99, result.var_99, result.horizon_days),
    },
    {
      label: 'CVaR 99%',
      value: result.cvar_99,
      sentence: `În cel mai rău 1% din scenarii pierzi în medie ${formatLei(result.cvar_99)}.`,
    },
  ]

  return (
    <div className="flex flex-col gap-6">
      <section aria-label="Rezultat" className="rounded-panel border border-line bg-surface">
        <dl className="grid md:grid-cols-3">
          {figures.map((figure) => (
            <div
              key={figure.label}
              className="flex flex-col gap-2 border-line px-5 py-5 not-first:border-t md:px-6 md:not-first:border-t-0 md:not-first:border-l"
            >
              <dt className="text-label font-semibold">{figure.label}</dt>
              <dd className="text-heading font-semibold">{formatLei(figure.value)}</dd>
              <dd className="text-label text-muted">{figure.sentence}</dd>
            </div>
          ))}
        </dl>
        <p className="border-t border-line px-5 py-3 text-label text-muted md:px-6">
          {plural(result.simulations, 'simulare', 'simulări')} pe un portofoliu de{' '}
          {formatLei(result.portfolio_value)}, calculate în {formatDecimal(result.seconds, 2)} s.
        </p>
      </section>

      <section
        aria-labelledby="histogram-title"
        className="rounded-panel border border-line bg-surface p-5 md:p-6"
      >
        <h2 id="histogram-title" className="mb-2 text-title font-semibold">
          Cum se distribuie pierderile
        </h2>
        <LossHistogram
          edges={result.loss_histogram.bin_edges}
          counts={result.loss_histogram.counts}
          var95={result.var_95}
          var99={result.var_99}
          horizonDays={result.horizon_days}
        />
      </section>

      <BenchmarkTable benchmark={result.benchmark} />
    </div>
  )
}

function BenchmarkTable({ benchmark }: { benchmark: Benchmark | null }) {
  return (
    <section
      aria-labelledby="benchmark-title"
      className="overflow-hidden rounded-panel border border-line bg-surface"
    >
      <h2 id="benchmark-title" className="px-5 pt-5 text-title font-semibold md:px-6">
        Viteza pe mai multe procese
      </h2>
      {benchmark === null ? (
        <p className="px-5 py-5 md:px-6">Nu există încă un benchmark salvat pe server.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="mt-3 w-full min-w-table">
            <thead>
              <tr className="border-b border-line text-label text-muted">
                <th scope="col" className="px-5 py-2 text-left font-normal md:px-6">
                  Procese
                </th>
                <th scope="col" className="px-5 py-2 text-right font-normal md:px-6">
                  Timp
                </th>
                <th scope="col" className="px-5 py-2 text-right font-normal md:px-6">
                  Speedup
                </th>
                <th scope="col" className="px-5 py-2 text-right font-normal md:px-6">
                  Eficiență
                </th>
              </tr>
            </thead>
            <tbody>
              {benchmark.runs.map((run) => (
                <tr key={run.workers} className="h-12 border-b border-line last:border-b-0">
                  <td className="px-5 md:px-6">{run.workers}</td>
                  <td className="px-5 text-right md:px-6">{formatDecimal(run.seconds, 3)} s</td>
                  <td className="px-5 text-right md:px-6">{formatDecimal(run.speedup, 2)}×</td>
                  <td className="px-5 text-right md:px-6">{formatPercent(run.efficiency)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
