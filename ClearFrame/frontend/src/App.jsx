import { useEffect, useRef, useState } from 'react'
import {
  AlertTriangle, ArrowRight, CheckCircle2, FolderDown, Loader2, ScanSearch, Sparkles, UploadCloud, Video,
} from 'lucide-react'
import { analyzeVideo, frameUrl, getHealth, getJob, startRemoval } from './api.js'

const fmtSize = (b) => (b >= 1e9 ? `${(b / 1e9).toFixed(2)} GB` : `${(b / 1e6).toFixed(1)} MB`)
const fmtTime = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

export default function App() {
  const [phase, setPhase] = useState('idle') // idle | uploading | analyzing | review | removing | done
  const [file, setFile] = useState(null)
  const [uploadPct, setUploadPct] = useState(0)
  const [analysis, setAnalysis] = useState(null)
  const [picked, setPicked] = useState({})
  const [frameIdx, setFrameIdx] = useState(0)
  const [progress, setProgress] = useState(0)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [health, setHealth] = useState(null)
  const pollRef = useRef(null)

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth({ offline: true }))
    return () => clearInterval(pollRef.current)
  }, [])

  const reset = () => {
    clearInterval(pollRef.current)
    setPhase('idle'); setFile(null); setAnalysis(null); setPicked({}); setFrameIdx(0)
    setProgress(0); setResult(null); setError(''); setUploadPct(0)
  }

  const analyze = async (f) => {
    setError(''); setFile(f); setUploadPct(0); setPhase('uploading')
    try {
      const data = await analyzeVideo(f, setUploadPct, () => setPhase('analyzing'))
      setAnalysis(data)
      setPicked(Object.fromEntries(data.watermarks.map((w) => [w.id, true])))
      setFrameIdx(0)
      setPhase('review')
    } catch (e) {
      setError(e.message); setPhase('idle'); setFile(null)
    }
  }

  const remove = async () => {
    const boxes = analysis.watermarks.filter((w) => picked[w.id]).map((w) => w.box)
    setError(''); setProgress(0); setPhase('removing')
    try {
      await startRemoval(analysis.job_id, boxes)
      pollRef.current = setInterval(async () => {
        try {
          const job = await getJob(analysis.job_id)
          setProgress(job.progress)
          if (job.status === 'done') {
            clearInterval(pollRef.current); setResult(job); setPhase('done')
          } else if (job.status === 'error') {
            clearInterval(pollRef.current); setError(job.error || 'Removal failed.'); setPhase('review')
          }
        } catch (e) {
          clearInterval(pollRef.current); setError(e.message); setPhase('review')
        }
      }, 800)
    } catch (e) {
      setError(e.message); setPhase('review')
    }
  }

  const selectedCount = analysis ? analysis.watermarks.filter((w) => picked[w.id]).length : 0

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center gap-3 px-6 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
            <Sparkles size={18} />
          </div>
          <div>
            <h1 className="text-lg font-semibold leading-tight">ClearFrame</h1>
            <p className="text-xs text-slate-500">Remove video watermarks without losing resolution</p>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-6 py-8">
        {health?.offline && (
          <Banner tone="red">Backend is not reachable. Start the app with ./start.sh.</Banner>
        )}
        {health && !health.offline && !health.ffmpeg && (
          <Banner tone="red">ffmpeg is not installed. Run: brew install ffmpeg</Banner>
        )}
        {health && !health.offline && !health.ica_configured && (
          <Banner tone="amber">IBM ICA is not configured. Add IBM_ICA_ENDPOINT and IBM_ICA_API_KEY to backend/.env, then restart.</Banner>
        )}
        {error && <Banner tone="red">{error}</Banner>}

        {phase === 'idle' && <Dropzone onFile={analyze} />}

        {(phase === 'uploading' || phase === 'analyzing') && (
          <Card className="py-14 text-center">
            <Loader2 className="mx-auto mb-4 animate-spin text-indigo-600" size={36} />
            <p className="font-medium">{file?.name}</p>
            {phase === 'uploading' ? (
              <>
                <p className="mt-1 text-sm text-slate-500">Loading video… {Math.round(uploadPct * 100)}%</p>
                <Bar value={uploadPct * 100} className="mx-auto mt-4 max-w-sm" />
              </>
            ) : (
              <p className="mt-1 text-sm text-slate-500">
                Claude is scanning sampled frames for watermarks… this takes under a minute
              </p>
            )}
          </Card>
        )}

        {phase === 'review' && analysis && (
          <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
            <Card className="p-4">
              <FramePreview analysis={analysis} frameIdx={frameIdx} picked={picked} />
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <span className="text-xs text-slate-500">Sampled frame</span>
                {analysis.frame_times.map((t, i) => (
                  <button
                    key={i}
                    onClick={() => setFrameIdx(i)}
                    className={`rounded-md px-2 py-1 text-xs ${
                      i === frameIdx ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                    }`}
                  >
                    {fmtTime(t)}
                  </button>
                ))}
              </div>
            </Card>

            <div className="space-y-4">
              <Card className="p-4">
                <div className="flex items-center gap-2 text-sm font-medium">
                  <Video size={16} className="text-slate-400" /> {analysis.name}
                </div>
                <dl className="mt-2 grid grid-cols-2 gap-y-1 text-xs text-slate-500">
                  <dt>Resolution</dt><dd className="text-right text-slate-700">{analysis.info.width}×{analysis.info.height}</dd>
                  <dt>Duration</dt><dd className="text-right text-slate-700">{fmtTime(analysis.info.duration)}</dd>
                  <dt>Frame rate</dt><dd className="text-right text-slate-700">{analysis.info.fps} fps</dd>
                  <dt>Size</dt><dd className="text-right text-slate-700">{fmtSize(analysis.info.size_bytes)}</dd>
                </dl>
              </Card>

              <Card className="p-4">
                <div className="mb-2 flex items-center gap-2 text-sm font-medium">
                  <ScanSearch size={16} className="text-indigo-600" />
                  {analysis.watermarks.length
                    ? `${analysis.watermarks.length} watermark${analysis.watermarks.length > 1 ? 's' : ''} found`
                    : 'No watermark found'}
                </div>
                {analysis.summary && <p className="mb-3 text-xs text-slate-500">{analysis.summary}</p>}

                <ul className="space-y-2">
                  {analysis.watermarks.map((w) => (
                    <li key={w.id}>
                      <label className="flex cursor-pointer items-start gap-2 rounded-lg border border-slate-200 p-2 hover:bg-slate-50">
                        <input
                          type="checkbox"
                          className="mt-1 accent-indigo-600"
                          checked={!!picked[w.id]}
                          onChange={(e) => setPicked({ ...picked, [w.id]: e.target.checked })}
                        />
                        <span className="min-w-0 text-sm">
                          <span className="font-medium">{w.label}</span>
                          <span className="ml-1 text-xs text-slate-400">{Math.round(w.confidence * 100)}%</span>
                          <span className="block text-xs text-slate-500">{w.description}</span>
                          {w.moves && <span className="block text-xs text-amber-600">Moves around — box covers every position</span>}
                          {w.large && <span className="block text-xs text-amber-600">Large area — may leave a visible blur</span>}
                        </span>
                      </label>
                    </li>
                  ))}
                </ul>

                {analysis.watermarks.length > 0 && (
                  <p className="mt-3 text-xs text-slate-500">
                    The marked areas are blended away from the surrounding pixels. Everything else stays untouched, at {analysis.info.width}×{analysis.info.height}.
                  </p>
                )}
              </Card>

              <div className="flex gap-2">
                <button
                  disabled={selectedCount === 0}
                  onClick={remove}
                  className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                >
                  Remove {selectedCount || ''} watermark{selectedCount === 1 ? '' : 's'} <ArrowRight size={16} />
                </button>
                <button onClick={reset} className="rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm hover:bg-slate-50">
                  Cancel
                </button>
              </div>
            </div>
          </div>
        )}

        {phase === 'removing' && (
          <Card className="py-14 text-center">
            <Loader2 className="mx-auto mb-4 animate-spin text-indigo-600" size={36} />
            <p className="font-medium">Removing watermarks and re-encoding at full resolution</p>
            <p className="mt-1 text-sm text-slate-500">Keep this tab open. Long videos take a while.</p>
            <Bar value={progress} className="mx-auto mt-5 max-w-sm" />
            <p className="mt-2 text-sm text-slate-600">{Math.round(progress)}%</p>
          </Card>
        )}

        {phase === 'done' && result && (
          <Card className="py-12 text-center">
            <CheckCircle2 className="mx-auto mb-3 text-emerald-600" size={44} />
            <h2 className="text-xl font-semibold">Saved to your Downloads folder</h2>
            <p className="mx-auto mt-3 flex max-w-xl items-center justify-center gap-2 break-all rounded-lg bg-slate-100 px-3 py-2 text-sm">
              <FolderDown size={16} className="shrink-0 text-slate-500" /> {result.output}
            </p>
            <p className="mt-4 text-sm text-slate-600">
              {result.report.width}×{result.report.height}
              {result.report.same_resolution ? ' — same resolution as the original' : ' — resolution differs from the original'}
              {' · '}{result.report.fps} fps · {fmtSize(result.report.size_bytes)}
            </p>
            <button onClick={reset} className="mt-6 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700">
              Clean another video
            </button>
          </Card>
        )}
      </main>
    </div>
  )
}

function FramePreview({ analysis, frameIdx, picked }) {
  return (
    <div className="relative overflow-hidden rounded-lg bg-slate-900">
      <img src={frameUrl(analysis.job_id, frameIdx)} alt="Sampled frame" className="block w-full" />
      {analysis.watermarks.map((w) => (
        <div
          key={w.id}
          title={w.label}
          className={`absolute border-2 ${picked[w.id] ? 'border-rose-500 bg-rose-500/20' : 'border-slate-400 border-dashed'}`}
          style={{
            left: `${w.box.x * 100}%`, top: `${w.box.y * 100}%`,
            width: `${w.box.w * 100}%`, height: `${w.box.h * 100}%`,
          }}
        />
      ))}
    </div>
  )
}

function Dropzone({ onFile }) {
  const [over, setOver] = useState(false)
  const inputRef = useRef(null)
  const take = (f) => f && onFile(f)
  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setOver(true) }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); take(e.dataTransfer.files?.[0]) }}
      onClick={() => inputRef.current?.click()}
      className={`cursor-pointer rounded-2xl border-2 border-dashed bg-white px-6 py-20 text-center transition ${
        over ? 'border-indigo-500 bg-indigo-50' : 'border-slate-300 hover:border-indigo-400'
      }`}
    >
      <UploadCloud className="mx-auto mb-4 text-indigo-600" size={44} />
      <p className="text-lg font-medium">Drop a video here, or click to choose</p>
      <p className="mt-1 text-sm text-slate-500">MP4, MOV, M4V, MKV, WebM or AVI</p>
      <input
        ref={inputRef} type="file" hidden accept="video/*,.mkv"
        onChange={(e) => { take(e.target.files?.[0]); e.target.value = '' }}
      />
    </div>
  )
}

function Card({ className = '', children }) {
  return <div className={`rounded-2xl border border-slate-200 bg-white shadow-sm ${className}`}>{children}</div>
}

function Bar({ value, className = '' }) {
  return (
    <div className={`h-2 overflow-hidden rounded-full bg-slate-200 ${className}`}>
      <div className="h-full rounded-full bg-indigo-600 transition-all" style={{ width: `${Math.max(2, value)}%` }} />
    </div>
  )
}

function Banner({ tone, children }) {
  const tones = { red: 'border-rose-200 bg-rose-50 text-rose-800', amber: 'border-amber-200 bg-amber-50 text-amber-800' }
  return (
    <div className={`mb-4 flex items-start gap-2 rounded-xl border px-4 py-3 text-sm ${tones[tone]}`}>
      <AlertTriangle size={16} className="mt-0.5 shrink-0" /> <span>{children}</span>
    </div>
  )
}
