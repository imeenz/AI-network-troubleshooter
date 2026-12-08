
import { useEffect, useMemo, useState } from 'react'
import {
  Activity, Shield, Network, Search, Bell, Play,
  Loader2, CheckCircle2, Brain, Lightbulb,
  AlertCircle, ShieldCheck,
} from 'lucide-react'

type Property = {
  type: string
  description?: string
  default?: string | number
  enum?: string[]
  minimum?: number
  maximum?: number
}

type Tool = {
  name: string
  description: string
  input_schema: {
    properties: Record<string, Property>
    required?: string[]
  }
}

type DiagnosticResult = {
  tool: string
  target: string
  result: unknown
  time: string
}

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

const labels: Record<string, string> = {
  ping: 'Ping',
  dns_lookup: 'DNS lookup',
  traceroute: 'Traceroute',
  interfaces: 'Network interfaces',
  routes: 'Routing table',
  port_check: 'Port check',
  http_check: 'HTTP check',
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'object') return JSON.stringify(value, null, 2)
  return String(value)
}

function formatLabel(key: string) {
  return key.replaceAll('_', ' ').replace(/\b\w/g, char => char.toUpperCase())
}

function DiagnosticSummary({ result }: { result: unknown }) {
  const response = result && typeof result === 'object'
    ? result as Record<string, unknown>
    : {}

  const data = response.data && typeof response.data === 'object'
    ? response.data as Record<string, unknown>
    : {}

  const success = response.error === null || response.error === undefined

  return (
    <div className="space-y-4">
      <div className={`flex items-center gap-3 rounded-lg border p-4 ${
        success
          ? 'border-emerald-500/30 bg-emerald-500/10'
          : 'border-red-500/30 bg-red-500/10'
      }`}>
        {success
          ? <CheckCircle2 className="text-emerald-400" size={22} />
          : <AlertCircle className="text-red-400" size={22} />
        }
        <div>
          <p className={`font-semibold ${success ? 'text-emerald-400' : 'text-red-400'}`}>
            {success ? 'Diagnostic completed' : 'Diagnostic failed'}
          </p>
          <p className="text-xs text-slate-400">
            Execution time: {response.duration_ms !== undefined
              ? `${Number(response.duration_ms).toFixed(2)} ms`
              : 'Not available'}
          </p>
        </div>
      </div>

      {response.error != null && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4">
          <p className="text-sm font-medium text-red-400 mb-1">Error</p>
          <p className="text-sm text-slate-300">{formatValue(response.error)}</p>
        </div>
      )}

      {Object.keys(data).length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {Object.entries(data)
            .filter(([key]) => key !== 'raw_output')
            .map(([key, value]) => (
              <div key={key} className="min-w-0 rounded-lg border border-slate-800 bg-[#0b1220] p-4">
                <p className="text-xs uppercase tracking-wide text-slate-500 mb-2">
                  {formatLabel(key)}
                </p>

                {key === 'latency' && value && typeof value === 'object' ? (
                  <div className="grid grid-cols-2 gap-3">
                    {Object.entries(value as Record<string, unknown>).map(([metric, number]) => (
                      <div key={metric}>
                        <p className="text-xs text-slate-500">{formatLabel(metric)}</p>
                        <p className="text-lg font-semibold text-cyan-300">
                          {formatValue(number)} <span className="text-xs font-normal">ms</span>
                        </p>
                      </div>
                    ))}
                  </div>
                ) : Array.isArray(value) ? (
                  <div className="space-y-2">
                    {value.map((item, index) => (
                      <pre key={index} className="text-sm text-cyan-200 whitespace-pre-wrap break-words">
                        {formatValue(item)}
                      </pre>
                    ))}
                  </div>
                ) : (
                  <p className="text-xl font-semibold text-cyan-300 break-words">
                    {key === 'packet_loss' ? `${formatValue(value)}%` : formatValue(value)}
                  </p>
                )}
              </div>
            ))}
        </div>
      )}

      {data.raw_output !== undefined && (
        <details className="rounded-lg border border-slate-800 bg-[#090d16]">
          <summary className="cursor-pointer px-4 py-3 text-sm text-slate-400 hover:text-cyan-300">
            View raw diagnostic output
          </summary>
          <pre className="p-4 text-xs text-slate-300 overflow-auto max-h-64 whitespace-pre-wrap break-words">
            {formatValue(data.raw_output)}
          </pre>
        </details>
      )}

      {response.evidence != null && (
        <details className="rounded-lg border border-slate-800 bg-[#090d16]">
          <summary className="cursor-pointer px-4 py-3 text-sm text-slate-400 hover:text-cyan-300">
            View diagnostic evidence
          </summary>
          <pre className="p-4 text-xs text-slate-300 overflow-auto max-h-64 whitespace-pre-wrap break-words">
            {formatValue(response.evidence)}
          </pre>
        </details>
      )}
    </div>
  )
}

function InvestigationPanel() {
  const [incident, setIncident] = useState('')
  const [maxIterations, setMaxIterations] = useState(3)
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
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          incident,
          max_iterations: maxIterations,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(typeof data.detail === 'string' ? data.detail : 'Investigation failed.')
      }

      setResult(data as InvestigationResponse)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="bg-[#111a29] border border-slate-800 rounded-xl p-5 space-y-5">
      <div className="flex items-center gap-3">
        <div className="rounded-lg bg-cyan-500/15 p-2 text-cyan-400">
          <Brain size={23} />
        </div>
        <div>
          <h3 className="font-semibold text-white">AI Investigation</h3>
          <p className="text-xs text-slate-500">Investigate network problems using the AI agent</p>
        </div>
      </div>

      <form onSubmit={startInvestigation} className="space-y-4">
        <div>
          <label className="block text-sm text-slate-300 mb-2">
            Describe the network problem
          </label>
          <textarea
            value={incident}
            onChange={event => setIncident(event.target.value)}
            required
            maxLength={2000}
            rows={4}
            placeholder="Example: My computer cannot access example.com. I can connect to the local network, but websites are not loading."
            className="w-full bg-[#0b1220] border border-slate-700 rounded-lg px-3 py-3 text-sm text-white outline-none focus:border-cyan-400 resize-y"
          />
          <p className="text-xs text-slate-500 mt-1">{incident.length}/2000 characters</p>
        </div>

        <div className="max-w-xs">
          <label className="block text-sm text-slate-300 mb-2">
            Maximum investigation iterations
          </label>
          <select
            value={maxIterations}
            onChange={event => setMaxIterations(Number(event.target.value))}
            className="w-full bg-[#0b1220] border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-white"
          >
            {[1, 2, 3, 4, 5].map(number => (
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
          {loading ? <Loader2 size={17} className="animate-spin" /> : <Play size={17} />}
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
            <span className={`text-xs flex items-center gap-2 ${
              result.status === 'completed'
                ? 'text-emerald-400'
                : 'text-amber-400'
            }`}>
              {result.status === 'completed'
                ? <CheckCircle2 size={15} />
                : <AlertCircle size={15} />}
              {result.status === 'completed'
                ? 'Diagnosis completed'
                : result.status === 'max_iterations_reached'
                  ? 'Iteration limit reached — diagnosis incomplete'
                  : result.status.replaceAll('_', ' ')}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
              <p className="text-xs text-slate-500">Iterations</p>
              <p className="text-xl font-semibold text-cyan-300 mt-2">{result.iterations}</p>
            </div>
            <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
              <p className="text-xs text-slate-500">Actions performed</p>
              <p className="text-xl font-semibold text-cyan-300 mt-2">{result.actions.length}</p>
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
                  <p className="text-sm text-cyan-200">{result.rca.root_cause}</p>
                </div>
              )}

              {result.rca.confidence !== undefined && (
                <div>
                  <p className="text-xs text-slate-500 mb-1">Confidence</p>
                  <p className="text-sm text-white">{Math.round(result.rca.confidence * 100)}%</p>
                </div>
              )}

              {result.rca.explanation && (
                <div>
                  <p className="text-xs text-slate-500 mb-1">Explanation</p>
                  <p className="text-sm text-slate-300 whitespace-pre-wrap">{result.rca.explanation}</p>
                </div>
              )}

              {result.rca.hypotheses && result.rca.hypotheses.length > 0 && (
                <div className="space-y-3">
                  <p className="text-xs text-slate-500">Other hypotheses</p>
                  {result.rca.hypotheses
                    .filter((hypothesis) => hypothesis.name !== result.rca?.root_cause)
                    .map((hypothesis, index) => (
                    <div key={index} className="border-t border-slate-800 pt-3">
                      <p className="text-sm font-medium text-white">{hypothesis.name}</p>
                      <p className="text-sm text-slate-400 mt-1">{hypothesis.description}</p>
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
                {result.recommendations.map((item, index) => <li key={index}>{item}</li>)}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">No recommendations returned.</p>
            )}
          </div>

          <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
            <div className="flex items-center gap-2 mb-3">
              <Search size={17} className="text-cyan-400" />
              <h5 className="font-semibold text-white">Actions performed</h5>
            </div>
            <pre className="text-xs text-cyan-200 whitespace-pre-wrap break-words">
              {formatValue(result.actions)}
            </pre>
          </div>

          <div className="rounded-lg bg-[#0b1220] border border-slate-800 p-4">
            <h5 className="font-semibold text-white mb-3">Evidence collected</h5>
            <pre className="text-xs text-slate-300 whitespace-pre-wrap break-words max-h-96 overflow-auto">
              {formatValue(result.evidence)}
            </pre>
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


function RemediationPanel() {
  const [apiKey, setApiKey] = useState('')
  const [action, setAction] = useState('dns_lookup')
  const [target, setTarget] = useState('')
  const [reason, setReason] = useState('')
  const [proposal, setProposal] = useState<Record<string, unknown> | null>(null)
  const [execution, setExecution] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const status = String(proposal?.status ?? '')
  const requestId = String(proposal?.request_id ?? '')

  async function apiRequest(endpoint: string, method = 'GET', body?: object) {
    const response = await fetch(`/api/remediation${endpoint}`, {
      method,
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': apiKey,
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
    })

    const data = await response.json().catch(() => ({}))

    if (!response.ok) {
      throw new Error(
        typeof data.detail === 'string'
          ? data.detail
          : `Remediation request failed (${response.status}).`
      )
    }

    return data
  }

  async function createProposal(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    setExecution(null)
    setProposal(null)

    try {
      const data = await apiRequest('/proposals', 'POST', {
        action,
        target: target.trim(),
        reason: reason.trim(),
      })

      setProposal(data)
      setMessage('Proposal created. No network changes have been executed.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create proposal.')
    } finally {
      setBusy(false)
    }
  }

  async function updateProposal(decision: 'approve' | 'reject') {
    if (!requestId) return

    setBusy(true)
    setError('')
    setMessage('')
    setExecution(null)

    try {
      const data = await apiRequest(
        `/proposals/${encodeURIComponent(requestId)}/${decision}`,
        'POST'
      )
      setProposal(data)
      setMessage(String(data.message ?? `Proposal ${decision}d.`))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update proposal.')
    } finally {
      setBusy(false)
    }
  }

  async function executeProposal() {
    if (!requestId || status !== 'approved') return

    setBusy(true)
    setError('')
    setMessage('')
    setExecution(null)

    try {
      const data = await apiRequest(
        `/proposals/${encodeURIComponent(requestId)}/execute`,
        'POST'
      )
      setExecution(data)

      try {
        const refreshed = await apiRequest(
          `/proposals/${encodeURIComponent(requestId)}`
        )
        setProposal(refreshed)
      } catch {
        // Preserve the execution result if status refresh fails.
      }

      setMessage('Execution request completed. Review the returned result below.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Execution failed.')
    } finally {
      setBusy(false)
    }
  }

  const fieldClass =
    'w-full rounded-lg border border-slate-700 bg-[#0b1220] px-3 py-2.5 text-sm text-white outline-none focus:border-cyan-400'

  return (
    <section className="rounded-xl border border-slate-800 bg-[#111a29] p-5 space-y-5">
      <div className="flex items-center gap-3">
        <div className="rounded-lg bg-amber-500/10 p-2 text-amber-400">
          <ShieldCheck size={22} />
        </div>
        <div>
          <h3 className="font-semibold text-white">Remediation Center</h3>
          <p className="text-xs text-slate-500">
            Controlled actions requiring explicit human approval
          </p>
        </div>
      </div>

      <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-3 text-sm text-amber-200">
        No action is executed when a proposal is created or approved.
        Execution is a separate step.
      </div>

      <form onSubmit={createProposal} className="space-y-4">
        <label className="block">
          <span className="mb-2 block text-sm text-slate-300">
            Remediation API key
          </span>
          <input
            className={fieldClass}
            type="password"
            autoComplete="off"
            value={apiKey}
            onChange={event => setApiKey(event.target.value)}
            placeholder="Enter your remediation API key"
            required
          />
          <span className="mt-1 block text-xs text-slate-500">
            Kept in page memory only; never saved to browser storage.
          </span>
        </label>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <label className="block">
            <span className="mb-2 block text-sm text-slate-300">Action</span>
            <select
              className={fieldClass}
              value={action}
              onChange={event => setAction(event.target.value)}
            >
              <option value="dns_lookup">DNS lookup</option>
              <option value="flush_dns_cache">Flush DNS cache</option>
            </select>
          </label>

          <label className="block">
            <span className="mb-2 block text-sm text-slate-300">Target</span>
            <input
              className={fieldClass}
              value={target}
              onChange={event => setTarget(event.target.value)}
              placeholder={action === 'dns_lookup' ? 'example.org' : 'localhost'}
              required
            />
          </label>
        </div>

        <label className="block">
          <span className="mb-2 block text-sm text-slate-300">Reason for proposal</span>
          <textarea
            className={`${fieldClass} min-h-24`}
            value={reason}
            onChange={event => setReason(event.target.value)}
            placeholder="Explain why this action is being proposed..."
            maxLength={1000}
            required
          />
        </label>

        <button
          type="submit"
          disabled={busy || !apiKey.trim()}
          className="flex items-center justify-center gap-2 rounded-lg bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
        >
          {busy ? <Loader2 size={17} className="animate-spin" /> : <Play size={17} />}
          Create remediation proposal
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {message && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-sm text-emerald-300">
          {message}
        </div>
      )}

      {proposal && (
        <div className="space-y-4 rounded-lg border border-slate-700 bg-[#0b1220] p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h4 className="font-semibold text-white">Remediation proposal</h4>
            <span className={`rounded-full px-3 py-1 text-xs font-medium ${
              status === 'approved' ? 'bg-emerald-500/10 text-emerald-400' :
              status === 'rejected' ? 'bg-red-500/10 text-red-400' :
              status === 'executed' ? 'bg-cyan-500/10 text-cyan-300' :
              'bg-amber-500/10 text-amber-300'
            }`}>
              {status || 'Unknown status'}
            </span>
          </div>

          <div className="grid grid-cols-1 gap-3 text-sm md:grid-cols-2">
            <div>
              <p className="text-xs text-slate-500">Action</p>
              <p className="mt-1 text-white">{String(proposal.action ?? '')}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Target</p>
              <p className="mt-1 break-all text-white">{String(proposal.target ?? '')}</p>
            </div>
            <div className="md:col-span-2">
              <p className="text-xs text-slate-500">Reason</p>
              <p className="mt-1 text-slate-300">{String(proposal.reason ?? '')}</p>
            </div>
            <div className="md:col-span-2">
              <p className="text-xs text-slate-500">Request ID</p>
              <p className="mt-1 break-all font-mono text-xs text-cyan-300">{requestId}</p>
            </div>
          </div>

          <div className="flex flex-wrap gap-3">
            {status === 'pending' && (
              <>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void updateProposal('approve')}
                  className="rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
                >
                  Approve
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void updateProposal('reject')}
                  className="rounded-lg border border-red-500/40 px-4 py-2.5 text-sm font-semibold text-red-300 hover:bg-red-500/10 disabled:opacity-50"
                >
                  Reject
                </button>
              </>
            )}

            {status === 'approved' && (
              <button
                type="button"
                disabled={busy}
                onClick={() => void executeProposal()}
                className="flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
              >
                {busy && <Loader2 size={16} className="animate-spin" />}
                Execute approved action
              </button>
            )}
          </div>

          {execution !== null && (
            <div>
              <p className="mb-2 text-sm font-medium text-white">Execution response</p>
              <pre className="max-h-72 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-slate-800 bg-[#080d16] p-3 text-xs text-cyan-200">
                {formatValue(execution)}
              </pre>
            </div>
          )}
        </div>
      )}
    </section>
  )
}

function App() {
  const [tools, setTools] = useState<Tool[]>([])
  const [selected, setSelected] = useState('')
  const [args, setArgs] = useState<Record<string, string | number>>({})
  const [results, setResults] = useState<DiagnosticResult[]>([])
  const [apiStatus, setApiStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const [activePage, setActivePage] = useState<'overview' | 'diagnostics' | 'investigation' | 'remediation'>('overview')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const currentTool = tools.find(tool => tool.name === selected)
  const properties = currentTool?.input_schema.properties ?? {}
  const latestResult = results[0]

  const networkStatus = useMemo(() => {
    if (apiStatus !== 'online') return 'Unavailable'
    if (!latestResult) return 'Awaiting diagnostics'
    return 'Diagnostics available'
  }, [apiStatus, latestResult])

  async function loadDashboard() {
    try {
      const [healthResponse, toolsResponse] = await Promise.all([
        fetch('/api/health'),
        fetch('/api/diagnostics/tools'),
      ])

      if (!healthResponse.ok || !toolsResponse.ok) {
        throw new Error('Backend request failed.')
      }

      const availableTools: Tool[] = await toolsResponse.json()
      setTools(availableTools)
      setApiStatus('online')

      if (availableTools.length > 0) {
        setSelected(previous => previous || availableTools[0].name)
      }
    } catch {
      setApiStatus('offline')
      setError('Cannot connect to the backend. Check that FastAPI is running.')
    }
  }

  useEffect(() => {
    void loadDashboard()
  }, [])

  useEffect(() => {
    if (!currentTool) return

    const initial: Record<string, string | number> = {}

    Object.entries(currentTool.input_schema.properties).forEach(([key, property]) => {
      if (property.default !== undefined) {
        initial[key] = property.default
      } else if (property.type === 'integer' || property.type === 'number') {
        initial[key] = property.minimum ?? 1
      } else {
        initial[key] = ''
      }
    })

    setArgs(initial)
    setError('')
  }, [selected, tools])

  async function runDiagnostic(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!currentTool) return

    setLoading(true)
    setError('')

    try {
      const payload: Record<string, string | number> = {}

      Object.entries(properties).forEach(([key, property]) => {
        const value = args[key]
        if (value !== undefined && value !== '') {
          payload[key] = property.type === 'integer' || property.type === 'number'
            ? Number(value)
            : value
        }
      })

      const response = await fetch(`/api/diagnostics/${currentTool.name}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Diagnostic execution failed.')
      }

      const result: DiagnosticResult = {
        tool: currentTool.name,
        target: String(payload.target ?? 'Local system'),
        result: data,
        time: new Date().toLocaleTimeString(),
      }

      setResults(previous => [result, ...previous])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error.')
    } finally {
      setLoading(false)
    }
  }

  function renderInput(key: string, property: Property) {
    const common = 'w-full bg-[#0b1220] border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-cyan-400'

    return (
      <label key={key} className="block mb-4">
        <span className="block text-sm text-slate-300 mb-2">
          {key.replaceAll('_', ' ')}
          {currentTool?.input_schema.required?.includes(key) && (
            <span className="text-red-400"> *</span>
          )}
        </span>

        {property.enum ? (
          <select
            className={common}
            value={String(args[key] ?? '')}
            onChange={event => setArgs({ ...args, [key]: event.target.value })}
          >
            {property.enum.map(option => (
              <option key={option} value={option}>{option}</option>
            ))}
          </select>
        ) : (
          <input
            className={common}
            type={property.type === 'integer' || property.type === 'number' ? 'number' : 'text'}
            value={args[key] ?? ''}
            required={currentTool?.input_schema.required?.includes(key)}
            min={property.minimum}
            max={property.maximum}
            placeholder={property.description || key}
            onChange={event => setArgs({
              ...args,
              [key]: property.type === 'integer' || property.type === 'number'
                ? event.target.value === '' ? '' : Number(event.target.value)
                : event.target.value,
            })}
          />
        )}

        {property.description && (
          <span className="block text-xs text-slate-500 mt-1">{property.description}</span>
        )}
      </label>
    )
  }

  return (
    <div className="min-h-screen bg-[#090d16] text-slate-200 flex">
      <aside className="w-64 border-r border-slate-800 bg-[#0d1320] p-5 hidden md:flex flex-col">
        <div className="flex items-center gap-3 mb-10">
          <div className="bg-cyan-500/15 p-2 rounded-lg text-cyan-400">
            <Shield size={25} />
          </div>
          <div>
            <h1 className="font-bold text-white">NetSentinel</h1>
            <p className="text-xs text-slate-500">AI Network Troubleshooter</p>
          </div>
        </div>

        <p className="text-xs text-slate-500 uppercase tracking-widest mb-3">Workspace</p>
        <nav className="space-y-2">
          {([
            ['overview', 'Overview', '▦'],
            ['diagnostics', 'Diagnostics', '⌁'],
            ['investigation', 'AI Investigation', '✧'],
            ['remediation', 'Remediation', '⬡'],
          ] as const).map(([page, label, symbol]) => (
            <button
              key={page}
              type="button"
              onClick={() => setActivePage(page)}
              aria-current={activePage === page ? 'page' : undefined}
              className={`w-full flex items-center gap-3 rounded-lg p-3 text-sm text-left transition-colors ${
                activePage === page
                  ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800/70 border border-transparent'
              }`}
            >
              <span className="w-5 text-center text-lg" aria-hidden="true">{symbol}</span>
              {label}
            </button>
          ))}
        </nav>

        <div className="mt-auto">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
            <div className={`flex items-center gap-2 text-sm ${
              apiStatus === 'online' ? 'text-emerald-400' : 'text-red-400'
            }`}>
              <span className="w-2 h-2 rounded-full bg-current" />
              API {apiStatus}
            </div>
            <p className="text-xs text-slate-500 mt-2">FastAPI backend connection</p>
          </div>
        </div>
      </aside>

      <main className="flex-1 min-w-0">
        <header className="h-16 border-b border-slate-800 flex items-center justify-between px-5 md:px-8">
          <div>
            <h2 className="font-semibold text-white">{({ overview: 'Overview', diagnostics: 'Diagnostics', investigation: 'AI Investigation', remediation: 'Remediation Center' })[activePage]}</h2>
            <p className="text-xs text-slate-500">Monitor and investigate your network</p>
          </div>
          <div className="flex items-center gap-4">
            <span className={`text-xs ${apiStatus === 'online' ? 'text-emerald-400' : 'text-red-400'}`}>
              {apiStatus === 'online' ? '● API connected' : '● API unavailable'}
            </span>
            <Bell size={19} className="text-slate-400" />
            <div className="w-8 h-8 rounded-full bg-cyan-500/20 text-cyan-300 flex items-center justify-center text-sm font-bold">
              AI
            </div>
          </div>
        </header>

        <div className="p-5 md:p-8 max-w-7xl mx-auto">
          <div className="mb-7">
            <h2 className="text-2xl font-bold text-white">{({ overview: 'Overview', diagnostics: 'Diagnostics', investigation: 'AI Investigation', remediation: 'Remediation Center' })[activePage]}</h2>
            <p className="text-sm text-slate-500 mt-1">
              {({
                overview: 'Live status and recent network activity',
                diagnostics: 'Run network tests and inspect live diagnostic evidence',
                investigation: 'Investigate incidents with the AI troubleshooting agent',
                remediation: 'Review, approve and execute controlled remediation actions',
              })[activePage]}
            </p>
          </div>

          {activePage === 'overview' && (
            <>
          <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-7">
            {[
              {
                label: 'Backend status',
                value: apiStatus === 'online' ? 'Online' : apiStatus === 'checking' ? 'Checking' : 'Offline',
                detail: 'FastAPI health endpoint',
                icon: Shield,
              },
              {
                label: 'Available tools',
                value: String(tools.length),
                detail: 'Loaded from diagnostic registry',
                icon: Search,
              },
              {
                label: 'Diagnostics run',
                value: String(results.length),
                detail: 'This dashboard session',
                icon: Activity,
              },
              {
                label: 'Network overview',
                value: networkStatus,
                detail: 'Based on actual diagnostic activity',
                icon: Network,
              },
            ].map(item => (
              <div key={item.label} className="bg-[#111a29] border border-slate-800 rounded-xl p-5">
                <div className="flex justify-between items-center">
                  <p className="text-sm text-slate-400">{item.label}</p>
                  <item.icon size={19} className="text-cyan-400" />
                </div>
                <p className="text-xl font-bold text-white mt-4">{item.value}</p>
                <p className="text-xs text-slate-500 mt-1">{item.detail}</p>
              </div>
            ))}
          </section>

            </>
          )}

          {activePage === 'diagnostics' && (
          <section className="grid grid-cols-1 xl:grid-cols-3 gap-5 mb-7">
            <div className="xl:col-span-1 bg-[#111a29] border border-slate-800 rounded-xl p-5">
              <h3 className="font-semibold text-white mb-1">Run diagnostics</h3>
              <p className="text-xs text-slate-500 mb-5">Execute a real diagnostic tool</p>

              <label className="block text-sm text-slate-300 mb-2">Diagnostic tool</label>
              <select
                className="w-full bg-[#0b1220] border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-white mb-5"
                value={selected}
                onChange={event => setSelected(event.target.value)}
              >
                {tools.map(tool => (
                  <option key={tool.name} value={tool.name}>
                    {labels[tool.name] || tool.name}
                  </option>
                ))}
              </select>

              {currentTool && (
                <>
                  <p className="text-xs text-slate-500 mb-4">{currentTool.description}</p>
                  <form onSubmit={runDiagnostic}>
                    {Object.entries(properties).map(([key, property]) => renderInput(key, property))}
                    <button
                      type="submit"
                      disabled={loading || apiStatus !== 'online'}
                      className="w-full flex justify-center items-center gap-2 bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 font-semibold rounded-lg px-4 py-3 text-sm"
                    >
                      {loading ? <Loader2 size={17} className="animate-spin" /> : <Play size={17} />}
                      {loading ? 'Running diagnostic...' : 'Execute diagnostic'}
                    </button>
                  </form>
                </>
              )}

              {error && (
                <div className="mt-4 p-3 rounded-lg border border-red-500/30 bg-red-500/10 text-sm text-red-300">
                  {error}
                </div>
              )}
            </div>

            <div className="xl:col-span-2 bg-[#111a29] border border-slate-800 rounded-xl p-5 min-w-0">
              <div className="flex justify-between items-center mb-4">
                <div>
                  <h3 className="font-semibold text-white">Diagnostic results</h3>
                  <p className="text-xs text-slate-500 mt-1">
                    Live results returned by the troubleshooting backend
                  </p>
                </div>
                {latestResult && <span className="text-xs text-emerald-400">Latest result</span>}
              </div>

              {latestResult ? (
                <>
                  <div className="flex flex-wrap gap-3 text-xs text-slate-400 mb-4">
                    <span>{labels[latestResult.tool] || latestResult.tool}</span>
                    <span>Target: {latestResult.target}</span>
                    <span>{latestResult.time}</span>
                  </div>
                  <DiagnosticSummary result={latestResult.result} />
                </>
              ) : (
                <div className="min-h-64 flex flex-col items-center justify-center text-center">
                  <Activity size={35} className="text-slate-600 mb-3" />
                  <p className="text-slate-300 text-sm">No diagnostic results yet</p>
                  <p className="text-slate-500 text-xs mt-2">
                    Choose a tool and execute your first diagnostic
                  </p>
                </div>
              )}
            </div>
          </section>

          )}

          {activePage === 'investigation' && (
            <div className="mb-7">
              <InvestigationPanel />
            </div>
          )}

          {activePage === 'remediation' && (
            <div className="mb-7">
              <RemediationPanel />
            </div>
          )}

          {(activePage === 'overview' || activePage === 'diagnostics') && (
          <section className="bg-[#111a29] border border-slate-800 rounded-xl overflow-hidden">
            <div className="p-5">
              <h3 className="font-semibold text-white">Diagnostic history</h3>
              <p className="text-xs text-slate-500 mt-1">
                Results from the current dashboard session
              </p>
            </div>

            {results.length === 0 ? (
              <div className="px-5 pb-6 text-sm text-slate-500">
                No diagnostics have been executed yet.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase text-slate-500 bg-slate-900/60">
                    <tr>
                      <th className="px-5 py-3">Diagnostic</th>
                      <th className="px-5 py-3">Target</th>
                      <th className="px-5 py-3">Time</th>
                      <th className="px-5 py-3">Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {results.map((result, index) => (
                      <tr key={`${result.time}-${index}`} className="border-t border-slate-800">
                        <td className="px-5 py-4 text-white">{labels[result.tool] || result.tool}</td>
                        <td className="px-5 py-4 text-slate-400">{result.target}</td>
                        <td className="px-5 py-4 text-slate-500">{result.time}</td>
                        <td className="px-5 py-4 text-emerald-400">
                          <CheckCircle2 size={16} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          )}

          <p className="text-center text-xs text-slate-600 mt-6">
            NetSentinel · AI Network Troubleshooter
          </p>
        </div>
      </main>
    </div>
  )
}

export default App
