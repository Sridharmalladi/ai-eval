import { useEffect, useState } from 'react'
import './App.css'

export default function App() {
  const [status, setStatus] = useState('Checking backend…')
  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/health', { signal: controller.signal })
      .then(r => { if (!r.ok) throw new Error(); return r.json() })
      .then(data => setStatus(data.status === 'ok' ? 'Backend connected' : 'Backend unavailable'))
      .catch(e => { if (e.name !== 'AbortError') setStatus('Backend unavailable — start the local API') })
    return () => controller.abort()
  }, [])
  return <main><p>LOCAL EVALUATION LAB</p><h1>AgentCrash</h1>
    <p>Test agent reliability. Inspect evidence. Reproduce failures.</p>
    <section aria-labelledby="foundation"><h2 id="foundation">Foundation ready</h2>
    <p role="status">{status}</p><p>Offline mode · No model calls</p>
    <p>Experiment execution arrives in Phase 1. No evaluation results yet.</p></section></main>
}
