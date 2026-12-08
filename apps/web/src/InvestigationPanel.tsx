
import { useState } from 'react'
import {
  Brain, Play, Loader2, CheckCircle2, AlertCircle,
  Search, Lightbulb, ShieldCheck,
} from 'lucide-react'

type InvestigationResponse = {
  status: string
  iterations: number
  actions: Array<Record<string, unknown>>
  evidence: Array<Record<string, unknown>>
  diagnosis: string | null
  recommendations: string[]
  rca?: {
    root_cause?: string
    confidence?: number
    explanation?: string
    hypotheses?: Array<{
      name: string
      description: string
      confidence: number
      supporting_evidence: string[]
      contradicting_evidence: string[]
    }>
  } | null
  diagnosis_report?: Record<string, unknown> | null
}

export default function InvestigationPanel() {
  const [incident, setIncident] = useState('')
  const [maxIterations, setMaxIterations] = useState(1)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<InvestigationResponse | null>(null)

  async function startInvestigation(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await fetch('/api/investigations', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          incident,
          max_iterations: maxIterations,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'Investigation failed.'
        )
      }

      setResult(data as InvestigationResponse)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unexpected error.'
      )
    } finally {
      setLoading(false)
    }
  }

  function formatValue(value: unknown): string {
    if (value === null || value === undefined) return '—'
    if (typeof value === 'object') {
      return JSON.stringify(value, null, 2)
    }
    return String(value)
  }

  return (
    <section className="bg-[#111a29] border border-slate-800 rounded-xl p-5 space-y-5">
      <div className="flex items-center gap-3">
        <div className="rounded-lg bg-cyan-500/15 p-2 text-cyan-400">
          <Brain size={23} />
        </div>
        <div>
          <h3 className="font-semibold text-white">AI Investigation</h3>
          <p className="text-xs text-slate-500">
            Investigate network problems using the AI agent
          </p>
        </div>
      </div>

      <form onSubmit={startInvestigation} className="space-y-4">
        <div>
          <label className="block text-sm text-slate-300 mb-2">
            Describe the network problem
          </label>
          <textarea
            value={incident}
            onChange={(event) => setIncident(event.target.value)}
            required
            maxLength={2000}
            rows={4}
            placeholder="Example: My computer cannot access example.com. I can connect to the local network, but websites are not loading."
            className="w-full bg-[#0b1220] border border-slate-700 rounded-lg px-3 py-3 text-sm text-white outline-none focus:border-cyan-400 resize-y"
          />
          <p className="text-xs text-slate-500 mt-1">
            {incident.length}/2000 characters
          </p>
        </div>

        <div className="max-w-xs">
          <label className="block text-sm text-slate-300 mb-2">
            Maximum investigation iterations
          </label>
          <select
            value={maxIterations}
            onChange={(event) => setMaxIterations(Number(event.target.value))}
            className="w-full bg-[#0b1220] border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-white"
          >
            {[1, 2, 3, 4, 5].map((number) => (
              <option key={number} value={number}>
                {number} {number === 1 ? 'iteration' : 'iterations'}
              </option>
            ))}
          </select>
          <p className="text-xs text-amber-400 mt-2">
            Each AI planning iteration may consume API credits.
          </p>
        </div>

        <button
          type="submit"
          disabled={loading || !incident.trim()}
          className="flex items-center justify-center gap-2 bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 font-semibold rounded-lg px-5 py-3 text-sm"
        >
          {loading ? (
            <Loader2 size={17} className="animate-spin" />
          ) : (
            <Play size={17} />
          )}
          {loading ? 'Investigating...' : 'Start AI investigation'}
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 flex gap-3">
          <AlertCircle className="text-red-400 shrink-0" size={20} />
          <p className="text-sm text-red-300">{error}</p>
        </div>
      )}

      {loading && (
        <div className="rounded-lg border border-cyan-500/20 bg-cyan-500/5 p-5 text-center">
          <Loader2 size={25} className="animate-spin text-cyan-400 mx-auto mb-3" />
          <p className="text-sm text-white">AI agent is investigating your problem</p>
          <p className="text-xs text-slate-500 mt-1">
            Collecting diagnostic evidence and analyzing possible causes
          </p>
        </div>
      )}

      {result && (
        <div className="space-y-4 border-t border-slate-800 pt-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h4 className="font-semibold text-white">Investigation report</h4>
            <span className="text-xs text-emerald-400 flex items-center gap-2">
              <CheckCircle2 size={15} />
              {result.status.replaceAll('_', ' ')}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
              <p className="text-xs text-slate-500">Iterations</p>
              <p className="text-xl font-semibold text-cyan-300 mt-2">
                {result.iterations}
              </p>
            </div>
            <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
              <p className="text-xs text-slate-500">Actions performed</p>
              <p className="text-xl font-semibold text-cyan-300 mt-2">
                {result.actions.length}
              </p>
            </div>
          </div>

          <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
            <div className="flex items-center gap-2 mb-3">
              <Lightbulb size={18} className="text-amber-400" />
              <h5 className="font-semibold text-white">AI diagnosis</h5>
            </div>
            <p className="text-sm text-slate-300 whitespace-pre-wrap">
              {result.diagnosis || 'No final diagnosis was returned.'}
            </p>
          </div>

          {result.rca && (
            <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4 space-y-3">
              <div className="flex items-center gap-2">
                <ShieldCheck size={18} className="text-cyan-400" />
                <h5 className="font-semibold text-white">Root Cause Analysis</h5>
              </div>

              {result.rca.root_cause && (
                <div>
                  <p className="text-xs text-slate-500 mb-1">Root cause</p>
                  <p className="text-sm text-cyan-200">
                    {result.rca.root_cause}
                  </p>
                </div>
              )}

              {result.rca.confidence !== undefined && (
                <div>
                  <p className="text-xs text-slate-500 mb-1">Confidence</p>
                  <p className="text-sm text-white">
                    {result.rca.confidence}
                  </p>
                </div>
              )}

              {result.rca.explanation && (
                <div>
                  <p className="text-xs text-slate-500 mb-1">Explanation</p>
                  <p className="text-sm text-slate-300 whitespace-pre-wrap">
                    {result.rca.explanation}
                  </p>
                </div>
              )}

              {result.rca.hypotheses && result.rca.hypotheses.length > 0 && (
                <div className="space-y-3">
                  <p className="text-xs text-slate-500">Other hypotheses</p>
                  {result.rca.hypotheses.map((hypothesis, index) => (
                    <div key={index} className="border-t border-slate-800 pt-3">
                      <p className="text-sm font-medium text-white">
                        {hypothesis.name}
                      </p>
                      <p className="text-sm text-slate-400 mt-1">
                        {hypothesis.description}
                      </p>
                      <p className="text-xs text-cyan-300 mt-2">
                        Confidence: {hypothesis.confidence}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
            <h5 className="font-semibold text-white mb-3">Recommendations</h5>
            {result.recommendations.length > 0 ? (
              <ul className="list-disc pl-5 space-y-2 text-sm text-slate-300">
                {result.recommendations.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">
                No recommendations returned.
              </p>
            )}
          </div>

          <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
            <div className="flex items-center gap-2 mb-3">
              <Search size={17} className="text-cyan-400" />
              <h5 className="font-semibold text-white">Actions performed</h5>
            </div>
            {result.actions.length > 0 ? (
              <pre className="text-xs text-cyan-200 whitespace-pre-wrap break-words">
                {formatValue(result.actions)}
              </pre>
            ) : (
              <p className="text-sm text-slate-500">No actions recorded.</p>
            )}
          </div>

          <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
            <h5 className="font-semibold text-white mb-3">Evidence collected</h5>
            {result.evidence.length > 0 ? (
              <pre className="text-xs text-slate-300 whitespace-pre-wrap break-words max-h-96 overflow-auto">
                {formatValue(result.evidence)}
              </pre>
            ) : (
              <p className="text-sm text-slate-500">No evidence collected.</p>
            )}
          </div>

          {result.diagnosis_report && (
            <details className="rounded-lg border border-slate-800 bg-[#090d16]">
              <summary className="cursor-pointer px-4 py-3 text-sm text-slate-400 hover:text-cyan-300">
                View complete diagnosis report
              </summary>
              <pre className="p-4 text-xs text-slate-300 whitespace-pre-wrap break-words overflow-auto max-h-96">
                {formatValue(result.diagnosis_report)}
              </pre>
            </details>
          )}
        </div>
      )}
    </section>
  )
}
