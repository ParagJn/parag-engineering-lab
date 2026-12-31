import { useState, useEffect, useRef } from 'react'

/* ── SVG Icon Components ── */
const Icons = {
  newspaper: (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 22h16a2 2 0 002-2V4a2 2 0 00-2-2H8a2 2 0 00-2 2v16a2 2 0 01-2 2zm0 0a2 2 0 01-2-2v-9c0-1.1.9-2 2-2h2" />
      <path d="M18 14h-8M15 18h-5M10 6h8v4h-8z" />
    </svg>
  ),
  sparkles: (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3l1.912 5.813a2 2 0 001.275 1.275L21 12l-5.813 1.912a2 2 0 00-1.275 1.275L12 21l-1.912-5.813a2 2 0 00-1.275-1.275L3 12l5.813-1.912a2 2 0 001.275-1.275L12 3z" />
    </svg>
  ),
  archive: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <rect x="2" y="3" width="20" height="5" rx="1" />
      <path d="M4 8v11a2 2 0 002 2h12a2 2 0 002-2V8M10 12h4" />
    </svg>
  ),
  externalLink: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6M15 3h6v6M10 14L21 3" />
    </svg>
  ),
  download: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3" />
    </svg>
  ),
  trash: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6" />
    </svg>
  ),
  clock: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" /><path d="M12 6v6l4 2" />
    </svg>
  ),
  globe: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" /><path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z" />
    </svg>
  ),
  chevronDown: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M6 9l6 6 6-6" />
    </svg>
  ),
  zap: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
    </svg>
  ),
  fileText: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" /><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8" />
    </svg>
  ),
  sidebar: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="3" width="18" height="18" rx="2" /><path d="M9 3v18" />
    </svg>
  ),
  refresh: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M23 4v6h-6M1 20v-6h6" /><path d="M3.51 9a9 9 0 0114.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0020.49 15" />
    </svg>
  ),
  refreshLg: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M23 4v6h-6M1 20v-6h6" /><path d="M3.51 9a9 9 0 0114.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0020.49 15" />
    </svg>
  ),
  trashLg: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6" />
    </svg>
  ),
  pdf: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" /><path d="M14 2v6h6" /><path d="M9 15h2a1 1 0 001-1v-1a1 1 0 00-1-1H9v5" /><path d="M17 12h-2v5h2a2 2 0 000-5z" />
    </svg>
  ),
  mail: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="2" y="4" width="20" height="16" rx="2" /><path d="M22 7l-10 7L2 7" />
    </svg>
  ),
  send: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  ),
  xlogo: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
      <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
    </svg>
  ),
  linkedin: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
      <path d="M16 8a6 6 0 016 6v7h-4v-7a2 2 0 00-2-2 2 2 0 00-2 2v7h-4v-7a6 6 0 016-6zM2 9h4v12H2z" />
      <circle cx="4" cy="4" r="2" />
    </svg>
  ),
  copy: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="9" y="9" width="13" height="13" rx="2" /><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1" />
    </svg>
  ),
  check: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  ),
  x: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  ),
}

/* ── Source Icons Map ── */
const sourceIcons = {
  hackernews: '◈',
  techcrunch: '◆',
  theverge: '▲',
  arstechnica: '⬡',
  wired: '◉',
  thenewstack: '▣',
  bleepingcomputer: '⬢',
  mittech: '✦',
  venturebeat: '◇',
  darkread: '⛨',
  garymarcus: '☢',
  zitron: '✸',
  pivotai: '↯',
  pluralistic: '✊',
  theregister: '☠',
  hnbest: '▲',
}

/* ── App ── */
function App() {
  const [sources, setSources] = useState([])
  const [selectedSources, setSelectedSources] = useState([])
  const [loading, setLoading] = useState(false)
  const [progress, setProgress] = useState('')
  const [progressStep, setProgressStep] = useState(0)
  const [magazineHtml, setMagazineHtml] = useState(null)
  const [error, setError] = useState(null)
  const [archive, setArchive] = useState([])
  const [currentArchiveEntry, setCurrentArchiveEntry] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [emailModalOpen, setEmailModalOpen] = useState(false)
  const [emailTo, setEmailTo] = useState('')
  const [emailSending, setEmailSending] = useState(false)
  const [emailStatus, setEmailStatus] = useState(null)
  const [pdfDownloading, setPdfDownloading] = useState(false)
  const [xModalOpen, setXModalOpen] = useState(false)
  // Every article generated for an edition, kept until that edition is regenerated or deleted
  const [xHistory, setXHistory] = useState({}) // { [archiveFilename]: { items: [article], pos: number } }
  const [xLoading, setXLoading] = useState(false)
  const [xError, setXError] = useState(null)
  const [xStyle, setXStyle] = useState('professional')
  const [xPngBusy, setXPngBusy] = useState(false)
  const xEntry = currentArchiveEntry ? xHistory[currentArchiveEntry.filename] : null
  const xArticle = xEntry ? xEntry.items[xEntry.pos] ?? null : null
  const [linkedinModalOpen, setLinkedinModalOpen] = useState(false)
  const [linkedinPosts, setLinkedinPosts] = useState(null)
  const [linkedinLoading, setLinkedinLoading] = useState(false)
  const [linkedinError, setLinkedinError] = useState(null)
  const [linkedinStyle, setLinkedinStyle] = useState('professional')
  const [linkedinExporting, setLinkedinExporting] = useState(false)
  const [linkedinPngBusy, setLinkedinPngBusy] = useState(false)
  const [linkedinTitle, setLinkedinTitle] = useState('Morning Edition')
  const [copiedIndex, setCopiedIndex] = useState(null)
  const [provider, setProvider] = useState(() => localStorage.getItem('modelProvider') || 'ibm_ica')
  const [downloadMenuOpen, setDownloadMenuOpen] = useState(false)
  const iframeRef = useRef(null)
  const downloadMenuRef = useRef(null)

  // Close the Download menu on outside click / Escape
  useEffect(() => {
    if (!downloadMenuOpen) return
    const onDown = (e) => {
      if (downloadMenuRef.current && !downloadMenuRef.current.contains(e.target)) setDownloadMenuOpen(false)
    }
    const onKey = (e) => { if (e.key === 'Escape') setDownloadMenuOpen(false) }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [downloadMenuOpen])

  useEffect(() => {
    try {
      localStorage.setItem('modelProvider', provider)
    } catch {
      // ignore (e.g. private browsing / storage disabled)
    }
  }, [provider])

  // Load sources + archive on mount
  useEffect(() => {
    fetch('/api/sources')
      .then(r => r.json())
      .then(data => {
        setSources(data.sources)
        if (data.sources.length > 0) setSelectedSources([data.sources[0].id])
      })
      .catch(() => setError('Failed to load sources. Is the backend running?'))

    fetchArchive()
  }, [])

  const fetchArchive = () => {
    fetch('/api/archive')
      .then(r => r.json())
      .then(data => setArchive(data.archive || []))
      .catch(() => {})
  }

  const generateMagazine = async (overrideSourceIds) => {
    const sourceIds = overrideSourceIds || selectedSources
    if (!sourceIds.length) return
    setLoading(true)
    setError(null)
    setMagazineHtml(null)
    setCurrentArchiveEntry(null)
    setProgressStep(0)
    setProgress('Fetching stories from source…')

    const progressSteps = [
      'Fetching stories from source…',
      'Shortlisting the top stories…',
      'Reading the original articles…',
      'Claude is writing & fact-checking…',
      'Rendering magazine layout…',
    ]

    let step = 0
    const interval = setInterval(() => {
      step = Math.min(step + 1, progressSteps.length - 1)
      setProgress(progressSteps[step])
      setProgressStep(step)
    }, 12000)

    try {
      const response = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source_ids: sourceIds, provider }),
      })

      clearInterval(interval)

      if (!response.ok) {
        const err = await response.json()
        throw new Error(err.detail || 'Failed to generate magazine')
      }

      const data = await response.json()
      setMagazineHtml(data.html)
      setCurrentArchiveEntry(data.archive_file ? { filename: data.archive_file, source_ids: sourceIds, source: sourceIds.map(id => sources.find(s => s.id === id)?.name).filter(Boolean).join(' + ') } : null)
      setProgress('')
      setProgressStep(0)

      // Refresh archive list from backend
      fetchArchive()
    } catch (e) {
      clearInterval(interval)
      setError(e.message)
      setProgress('')
      setProgressStep(0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (magazineHtml && iframeRef.current) {
      const doc = iframeRef.current.contentDocument
      doc.open()
      doc.write(magazineHtml)
      doc.close()
    }
  }, [magazineHtml])

  const loadFromArchive = async (entry) => {
    try {
      const resp = await fetch(`/api/archive/${entry.filename}`)
      if (!resp.ok) throw new Error('Failed to load archive')
      const html = await resp.text()
      setMagazineHtml(html)
      setCurrentArchiveEntry(entry)
    } catch {
      setError('Could not load archived magazine')
    }
  }

  const handleDeleteArchive = async (e, filename) => {
    if (e) e.stopPropagation()
    try {
      await fetch(`/api/archive/${filename}`, { method: 'DELETE' })
      setXHistory(h => { const { [filename]: _gone, ...rest } = h; return rest })
      // If we just deleted the currently viewed magazine, clear it
      if (currentArchiveEntry?.filename === filename) {
        setMagazineHtml(null)
        setCurrentArchiveEntry(null)
      }
      fetchArchive()
    } catch {}
  }

  const handleRegenerateArchive = async (e, entry) => {
    if (e) e.stopPropagation()
    // Delete old, then regenerate from same source(s)
    try {
      await fetch(`/api/archive/${entry.filename}`, { method: 'DELETE' })
      setXHistory(h => { const { [entry.filename]: _gone, ...rest } = h; return rest })
      fetchArchive()
    } catch {}
    const ids = entry.source_ids || (entry.source_id ? [entry.source_id] : selectedSources)
    setSelectedSources(ids)
    // Small delay to let state update, then generate
    setTimeout(() => generateMagazine(ids), 100)
  }

  const handleClearArchive = async () => {
    try {
      await fetch('/api/archive', { method: 'DELETE' })
      setArchive([])
      setXHistory({})
      setMagazineHtml(null)
      setCurrentArchiveEntry(null)
    } catch {}
  }

  const handleDeleteCurrent = () => {
    if (!currentArchiveEntry) return
    handleDeleteArchive(null, currentArchiveEntry.filename)
  }

  const handleRegenerateCurrent = () => {
    if (!currentArchiveEntry) return
    handleRegenerateArchive(null, currentArchiveEntry)
  }

  const openInNewTab = () => {
    if (!magazineHtml) return
    const blob = new Blob([magazineHtml], { type: 'text/html' })
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank')
  }

  const downloadHtml = () => {
    if (!magazineHtml) return
    const blob = new Blob([magazineHtml], { type: 'text/html' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `morning-edition-${new Date().toISOString().split('T')[0]}.html`
    a.click()
    URL.revokeObjectURL(url)
  }

  const downloadPdf = async () => {
    if (!currentArchiveEntry?.filename) return
    setPdfDownloading(true)
    try {
      const resp = await fetch(`/api/archive/${currentArchiveEntry.filename}/pdf`)
      if (!resp.ok) throw new Error('PDF generation failed')
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = currentArchiveEntry.filename.replace('.html', '.pdf')
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setError(e.message)
    } finally {
      setPdfDownloading(false)
    }
  }

  const sendEmail = async () => {
    if (!currentArchiveEntry?.filename || !emailTo.trim()) return
    const emails = emailTo.split(',').map(e => e.trim()).filter(Boolean)
    if (!emails.length) return
    setEmailSending(true)
    setEmailStatus(null)
    try {
      const resp = await fetch('/api/send-email', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: currentArchiveEntry.filename, to_emails: emails }),
      })
      if (!resp.ok) {
        const err = await resp.json()
        throw new Error(err.detail || 'Failed to send email')
      }
      const data = await resp.json()
      setEmailStatus({ ok: true, msg: `Sent to ${data.recipients} recipient${data.recipients > 1 ? 's' : ''}` })
      setTimeout(() => { setEmailModalOpen(false); setEmailStatus(null) }, 2000)
    } catch (e) {
      setEmailStatus({ ok: false, msg: e.message })
    } finally {
      setEmailSending(false)
    }
  }

  const openLinkedinModal = async () => {
    if (!currentArchiveEntry?.filename) return
    setLinkedinModalOpen(true)
    setLinkedinPosts(null)
    setLinkedinError(null)
    setLinkedinLoading(true)
    try {
      const resp = await fetch(`/api/linkedin-posts/${currentArchiveEntry.filename}?provider=${provider}`)
      if (!resp.ok) {
        const err = await resp.json()
        throw new Error(err.detail || 'Failed to generate LinkedIn post')
      }
      const data = await resp.json()
      setLinkedinPosts(data.posts || [])
      setLinkedinStyle((data.posts || [])[0]?.default_style || 'professional')
      setLinkedinTitle(data.magazine_title || 'Morning Edition')
    } catch (e) {
      setLinkedinError(e.message)
    } finally {
      setLinkedinLoading(false)
    }
  }

  // Button: reopen the existing history if there is one, otherwise write the first article
  const openXModal = () => {
    if (!currentArchiveEntry?.filename) return
    setXError(null)
    setXModalOpen(true)
    if (!xHistory[currentArchiveEntry.filename]?.items.length) generateXArticle()
  }

  // Each call picks a random story, never one already in this edition's history
  const generateXArticle = async () => {
    const filename = currentArchiveEntry?.filename
    if (!filename) return
    const items = xHistory[filename]?.items || []
    setXModalOpen(true)
    setXError(null)
    setXLoading(true)
    try {
      const resp = await fetch(`/api/x-article/${filename}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, exclude: items.map(a => a.story_index) }),
      })
      if (!resp.ok) {
        const err = await resp.json()
        throw new Error(err.detail || 'Failed to generate X article')
      }
      const a = (await resp.json()).article
      setXHistory(h => {
        const prev = h[filename]?.items || []
        return { ...h, [filename]: { items: [...prev, a], pos: prev.length } }
      })
      if (!items.length) setXStyle(a.default_style || 'professional') // keep the user's theme choice after that
    } catch (e) {
      setXError(e.message)
    } finally {
      setXLoading(false)
    }
  }

  const stepXHistory = (delta) => {
    const filename = currentArchiveEntry?.filename
    if (!filename) return
    setXHistory(h => {
      const e = h[filename]
      if (!e) return h
      const pos = Math.max(0, Math.min(e.items.length - 1, e.pos + delta))
      return { ...h, [filename]: { ...e, pos } }
    })
  }

  const downloadXBanner = async () => {
    if (!xArticle) return
    setXPngBusy(true)
    setXError(null)
    try {
      const resp = await fetch('/api/x-banner/png', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ art: xArticle.art, style: xStyle, seed: xArticle.banner_seed }),
      })
      if (!resp.ok) throw new Error('PNG rendering failed')
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      const match = resp.headers.get('Content-Disposition')?.match(/filename="(.+?)"/)
      a.href = url
      a.download = match ? match[1] : 'x-banner.png'
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setXError(e.message)
    } finally {
      setXPngBusy(false)
    }
  }

  // Minimal markdown for the preview: "### " headings, **bold**, paragraphs. No HTML injection.
  const renderXBody = (body) =>
    body.split(/\n{2,}/).map((block, i) => {
      const t = block.trim()
      if (!t) return null
      const inline = (txt) =>
        txt.split(/(\*\*[^*]+\*\*)/g).map((part, j) =>
          part.startsWith('**') && part.endsWith('**') && part.length > 4
            ? <strong key={j}>{part.slice(2, -2)}</strong>
            : part
        )
      if (t.startsWith('### ')) {
        return <h4 key={i} className="font-bold text-stone-900 text-base mt-6 mb-1.5">{t.slice(4)}</h4>
      }
      return <p key={i} className="text-sm text-stone-700 leading-relaxed mb-3">{inline(t)}</p>
    })

  const copyToClipboard = (text, index) => {
    navigator.clipboard.writeText(text).then(() => {
      setCopiedIndex(index)
      setTimeout(() => setCopiedIndex(null), 2000)
    })
  }

  const _linkedinExportPayload = () => ({
    posts: linkedinPosts,
    magazine_title: linkedinTitle,
    style: linkedinStyle,
  })

  const downloadLinkedinPng = async (card) => {
    if (!card) return
    setLinkedinPngBusy(true)
    setLinkedinError(null)
    try {
      const resp = await fetch('/api/linkedin-image/png', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ card, style: linkedinStyle }),
      })
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}))
        throw new Error(err.detail || 'PNG export failed')
      }
      const blob = await resp.blob()
      const match = (resp.headers.get('Content-Disposition') || '').match(/filename="(.+)"/)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = match ? match[1] : 'linkedin-card.png'
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setLinkedinError(e.message)
    } finally {
      setLinkedinPngBusy(false)
    }
  }

  const exportLinkedinHtml = async () => {
    if (!linkedinPosts) return
    setLinkedinExporting(true)
    try {
      const resp = await fetch('/api/linkedin-posts/export-html', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(_linkedinExportPayload()),
      })
      if (!resp.ok) throw new Error('HTML export failed')
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      const cd = resp.headers.get('Content-Disposition') || ''
      const match = cd.match(/filename="([^"]+)"/)
      a.download = match ? match[1] : 'linkedin-posts.html'
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setLinkedinError(e.message)
    } finally {
      setLinkedinExporting(false)
    }
  }

  const exportLinkedinPdf = async () => {
    if (!linkedinPosts) return
    setLinkedinExporting(true)
    try {
      const resp = await fetch('/api/linkedin-posts/export-pdf', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(_linkedinExportPayload()),
      })
      if (!resp.ok) throw new Error('PDF export failed')
      const blob = await resp.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      const cd = resp.headers.get('Content-Disposition') || ''
      const match = cd.match(/filename="([^"]+)"/)
      a.download = match ? match[1] : 'linkedin-posts.pdf'
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setLinkedinError(e.message)
    } finally {
      setLinkedinExporting(false)
    }
  }

  return (
    <div className="min-h-screen bg-stone-50 flex">

      {/* ── Left Sidebar: Archive ── */}
      <aside className={`${sidebarOpen ? 'w-72' : 'w-0'} shrink-0 transition-all duration-300 overflow-hidden border-r border-stone-200 bg-white`}>
        <div className="w-72 h-screen flex flex-col">
          {/* Sidebar Header */}
          <div className="px-5 py-5 border-b border-stone-100">
            <div className="flex items-center gap-2.5 text-stone-800">
              <span className="text-indigo-600">{Icons.archive}</span>
              <h2 className="font-semibold text-sm uppercase tracking-wider">Archive</h2>
              <span className="ml-auto bg-stone-100 text-stone-500 text-xs font-bold px-2 py-0.5 rounded-full">
                {archive.length}
              </span>
            </div>
          </div>

          {/* Archive List */}
          <div className="flex-1 overflow-y-auto">
            {archive.length === 0 ? (
              <div className="px-5 py-10 text-center">
                <div className="text-stone-300 mb-3 flex justify-center">{Icons.fileText}</div>
                <p className="text-stone-400 text-sm">No editions yet</p>
                <p className="text-stone-300 text-xs mt-1">Generated magazines appear here</p>
              </div>
            ) : (
              <ul className="py-2">
                {archive.map(entry => (
                  <li key={entry.filename}>
                    <button
                      onClick={() => loadFromArchive(entry)}
                      className="w-full text-left px-5 py-3.5 hover:bg-indigo-50/60 transition-colors group border-b border-stone-50"
                    >
                      <div className="flex items-start gap-3">
                        <span className="text-lg mt-0.5 text-indigo-400 shrink-0">
                          {sourceIcons[entry.source_ids?.[0] || entry.source_id] || '◆'}
                          {(entry.source_ids?.length || 0) > 1 && <span className="text-xs ml-0.5">+{entry.source_ids.length - 1}</span>}
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="text-sm font-semibold text-stone-700 truncate leading-tight">
                            {entry.title}
                          </p>
                          <p className="text-xs text-stone-400 mt-1 flex items-center gap-1.5">
                            <span className="inline-flex items-center gap-1">{Icons.clock} {entry.date}</span>
                            <span className="text-stone-300">·</span>
                            <span>{entry.time}</span>
                          </p>
                          <p className="text-xs text-stone-400 mt-0.5">
                            {entry.source} · {entry.story_count} stories
                          </p>
                        </div>
                        <div className="flex flex-col gap-1 opacity-0 group-hover:opacity-100 transition-all shrink-0 -mr-1">
                          <span
                            onClick={(e) => handleRegenerateArchive(e, entry)}
                            className="text-stone-300 hover:text-indigo-500 p-1 cursor-pointer"
                            title="Regenerate"
                          >
                            {Icons.refresh}
                          </span>
                          <span
                            onClick={(e) => handleDeleteArchive(e, entry.filename)}
                            className="text-stone-300 hover:text-red-400 p-1 cursor-pointer"
                            title="Delete"
                          >
                            {Icons.trash}
                          </span>
                        </div>
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Sidebar Footer */}
          {archive.length > 0 && (
            <div className="px-5 py-3 border-t border-stone-100">
              <button
                onClick={handleClearArchive}
                className="text-xs text-stone-400 hover:text-red-500 transition-colors"
              >
                Clear all archive
              </button>
            </div>
          )}
        </div>
      </aside>

      {/* ── Main Content ── */}
      <main className="flex-1 min-w-0 flex flex-col h-screen overflow-y-auto">

        {/* Top Bar */}
        <header className="bg-white border-b border-stone-200 sticky top-0 z-10">
          <div className="px-8 py-4 flex items-center gap-4">
            {/* Sidebar Toggle */}
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="text-stone-400 hover:text-stone-600 transition-colors p-1.5 -ml-1.5 rounded-lg hover:bg-stone-100"
              title={sidebarOpen ? 'Hide sidebar' : 'Show sidebar'}
            >
              {Icons.sidebar}
            </button>

            {/* Logo */}
            <div className="flex items-center gap-3">
              <span className="text-indigo-600">{Icons.newspaper}</span>
              <div>
                <h1 className="font-[Fraunces] text-2xl font-black text-stone-900 tracking-tight leading-none">
                  Morning Edition
                </h1>
              </div>
            </div>

            {/* Tagline */}
            <p className="hidden md:block text-stone-400 text-sm ml-2 border-l border-stone-200 pl-4">
              AI-curated tech magazine
            </p>

            {/* Right side: today's date */}
            <div className="ml-auto text-right">
              <p className="text-xs font-medium text-stone-500 uppercase tracking-wider">
                {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' })}
              </p>
            </div>
          </div>
        </header>

        {/* Content Area */}
        <div className="flex-1 px-8 py-8">

          {/* Controls Card */}
          <div className="bg-white rounded-2xl border border-stone-200 shadow-sm shadow-stone-200/50 p-7 mb-8">
            <label className="flex items-center gap-2 text-xs font-semibold text-stone-500 uppercase tracking-widest mb-2.5">
              <span className="text-indigo-500">{Icons.globe}</span>
              News Sources
              <span className="text-stone-400 font-normal normal-case tracking-normal ml-1">
                — select 1-5 to blend
              </span>
            </label>

            {/* Source Pills — News */}
            {(() => {
              const toggle = (id, isSelected) => {
                if (loading) return
                setSelectedSources(prev =>
                  isSelected ? prev.filter(x => x !== id) : prev.length >= 5 ? prev : [...prev, id]
                )
              }
              const pill = (s, hot) => {
                const isSelected = selectedSources.includes(s.id)
                const on = hot
                  ? 'bg-red-50 border-red-300 text-red-700 shadow-sm shadow-red-100'
                  : 'bg-indigo-50 border-indigo-300 text-indigo-700 shadow-sm shadow-indigo-100'
                return (
                  <button
                    key={s.id}
                    onClick={() => toggle(s.id, isSelected)}
                    disabled={loading}
                    title={s.description}
                    className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium border transition-all duration-200 cursor-pointer disabled:opacity-50 ${
                      isSelected ? on : 'bg-stone-50 border-stone-200 text-stone-500 hover:border-stone-300 hover:text-stone-700'
                    }`}
                  >
                    <span className={`text-base ${isSelected ? 'opacity-100' : 'opacity-50'}`}>
                      {sourceIcons[s.id] || '◆'}
                    </span>
                    {s.name}
                    {s.kind === 'opinion' && (
                      <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">opinion</span>
                    )}
                    {isSelected && <span className={hot ? 'text-red-400 ml-0.5' : 'text-indigo-400 ml-0.5'}>✓</span>}
                  </button>
                )
              }
              const news = sources.filter(s => (s.group || 'news') === 'news')
              const hot = sources.filter(s => s.group === 'hot_takes')
              const hasHot = selectedSources.some(id => sources.find(x => x.id === id)?.group === 'hot_takes')
              return (
                <>
                  <div className="flex flex-wrap gap-2 mb-5">{news.map(s => pill(s, false))}</div>

                  {hot.length > 0 && (
                    <div className="mb-5 rounded-xl border border-red-100 bg-red-50/40 p-4">
                      <div className="flex flex-wrap items-center gap-2 mb-3">
                        <span className="text-xs font-bold text-red-600 uppercase tracking-widest">🔥 Hot Takes</span>
                        <span className="text-[10px] font-bold uppercase tracking-wider bg-red-600 text-white px-1.5 py-0.5 rounded">Experiment</span>
                        <span className="text-stone-400 text-xs">
                          Opinionated and controversial voices. Selecting any of these switches the edition to the Hot Takes theme.
                        </span>
                      </div>
                      <div className="flex flex-wrap gap-2">{hot.map(s => pill(s, true))}</div>
                      {hasHot && (
                        <p className="text-xs text-red-600 mt-3">
                          Hot Takes theme on: claims are attributed to their authors, with pushback on every story.
                        </p>
                      )}
                    </div>
                  )}
                </>
              )
            })()}

            {/* Model Provider Settings */}
            <div className="flex items-center gap-3 mb-5">
              <span className="text-xs font-semibold text-stone-500 uppercase tracking-widest">
                Model Provider
              </span>
              <div role="radiogroup" aria-label="Model Provider" className="flex gap-2">
                {[
                  { id: 'ibm_ica', label: 'IBM ICA Models' },
                  { id: 'sap', label: 'SAP Models' },
                ].map(opt => (
                  <button
                    key={opt.id}
                    role="radio"
                    aria-checked={provider === opt.id}
                    onClick={() => !loading && setProvider(opt.id)}
                    disabled={loading}
                    className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold border transition-all duration-200 cursor-pointer disabled:opacity-50 ${
                      provider === opt.id
                        ? 'bg-indigo-50 border-indigo-300 text-indigo-700'
                        : 'bg-stone-50 border-stone-200 text-stone-500 hover:border-stone-300 hover:text-stone-700'
                    }`}
                  >
                    <span className={`w-2.5 h-2.5 rounded-full border ${
                      provider === opt.id ? 'border-indigo-500 bg-indigo-500' : 'border-stone-300'
                    }`} />
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-4">
              {/* Selection info */}
              <p className="text-stone-400 text-xs flex-1">
                {selectedSources.length === 0 && 'Select at least one source'}
                {selectedSources.length === 1 && `Single source: ${sources.find(s => s.id === selectedSources[0])?.name}`}
                {selectedSources.length > 1 && `Blending ${selectedSources.length} sources — Gemini will pick the best 10 stories across all`}
              </p>

              {/* Generate Button */}
              <button
                onClick={() => generateMagazine()}
                disabled={loading || !selectedSources.length}
                className="shrink-0 bg-indigo-600 hover:bg-indigo-700 disabled:bg-stone-300 disabled:cursor-not-allowed text-white font-semibold text-base px-8 py-3.5 rounded-xl transition-all duration-200 shadow-md shadow-indigo-200 hover:shadow-lg hover:shadow-indigo-300 active:scale-[0.98] flex items-center justify-center gap-2.5"
              >
                {loading ? (
                  <>
                    <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                    </svg>
                    Generating…
                  </>
                ) : (
                  <>
                    {Icons.sparkles}
                    Generate Magazine
                  </>
                )}
              </button>
            </div>

            {/* Progress Bar */}
            {loading && progress && (
              <div className="mt-6">
                <div className="flex items-center gap-3 mb-2">
                  <div className="flex gap-1">
                    {[0, 1, 2, 3, 4].map(i => (
                      <div
                        key={i}
                        className={`h-1.5 w-8 rounded-full transition-colors duration-500 ${
                          i <= progressStep ? 'bg-indigo-500' : 'bg-stone-200'
                        }`}
                      />
                    ))}
                  </div>
                  <span className="text-stone-500 text-sm font-medium">{progress}</span>
                </div>
              </div>
            )}

            {/* Error */}
            {error && (
              <div className="mt-5 bg-red-50 border border-red-200 rounded-xl px-5 py-4 text-red-600 text-sm flex items-start gap-3">
                <span className="text-red-400 mt-0.5">⚠</span>
                <span>{error}</span>
              </div>
            )}
          </div>

          {/* Magazine Preview */}
          {magazineHtml && (
            <div>
              {/* Action Bar */}
              <div className="flex flex-wrap items-center gap-2 mb-5">
                {(() => {
                  const pill = 'inline-flex items-center gap-2 whitespace-nowrap bg-white border font-medium px-3.5 sm:px-4 py-2 rounded-full transition-all text-sm shadow-sm disabled:opacity-50'
                  const neutral = `${pill} border-stone-200 hover:border-stone-300 text-stone-600 hover:text-stone-800`
                  const iconBtn = 'inline-flex items-center justify-center w-9 h-9 bg-white border rounded-full transition-all shadow-sm disabled:opacity-50'
                  return (
                    <>
                      <button onClick={openInNewTab} className={neutral} title="Full Screen">
                        {Icons.externalLink}
                        <span className="hidden sm:inline">Full Screen</span>
                      </button>

                      {/* Download (HTML + PDF) */}
                      <div className="relative" ref={downloadMenuRef}>
                        <button
                          onClick={() => setDownloadMenuOpen(o => !o)}
                          disabled={pdfDownloading}
                          className={neutral}
                          aria-haspopup="menu"
                          aria-expanded={downloadMenuOpen}
                          title="Download"
                        >
                          {pdfDownloading ? (
                            <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" /></svg>
                          ) : Icons.download}
                          <span className="hidden sm:inline">Download</span>
                          {Icons.chevronDown}
                        </button>
                        {downloadMenuOpen && (
                          <div role="menu" className="absolute left-0 top-full mt-2 z-20 min-w-[160px] bg-white border border-stone-200 rounded-2xl shadow-lg p-1.5">
                            <button
                              role="menuitem"
                              onClick={() => { setDownloadMenuOpen(false); downloadHtml() }}
                              className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm text-stone-600 hover:bg-stone-50 hover:text-stone-800 text-left"
                            >
                              {Icons.download} HTML
                            </button>
                            {currentArchiveEntry && (
                              <button
                                role="menuitem"
                                onClick={() => { setDownloadMenuOpen(false); downloadPdf() }}
                                className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm text-stone-600 hover:bg-stone-50 hover:text-stone-800 text-left"
                              >
                                {Icons.pdf} PDF
                              </button>
                            )}
                          </div>
                        )}
                      </div>

                      {currentArchiveEntry && (
                        <>
                          <button
                            onClick={() => { setEmailModalOpen(true); setEmailStatus(null) }}
                            className={`${pill} border-indigo-200 hover:border-indigo-300 text-indigo-600 hover:text-indigo-700`}
                            title="Email"
                          >
                            {Icons.mail}
                            <span className="hidden sm:inline">Email</span>
                          </button>
                          <button
                            onClick={openLinkedinModal}
                            className={`${pill} border-sky-200 hover:border-sky-300 text-sky-600 hover:text-sky-700`}
                            title="LinkedIn Post"
                          >
                            {Icons.linkedin}
                            <span className="hidden sm:inline">LinkedIn</span>
                          </button>
                          <button
                            onClick={openXModal}
                            className={`${pill} border-stone-300 hover:border-stone-400 text-stone-700 hover:text-stone-900`}
                            title="X Article"
                          >
                            {Icons.xlogo}
                            <span className="hidden sm:inline">X Article</span>
                          </button>
                        </>
                      )}

                      <div className="ml-auto flex items-center gap-2">
                        <div className="hidden md:flex items-center gap-1.5 text-stone-400 text-xs mr-1 whitespace-nowrap">
                          <span className="text-emerald-500">●</span>
                          Magazine ready
                        </div>
                        {currentArchiveEntry && (
                          <>
                            <button
                              onClick={handleRegenerateCurrent}
                              disabled={loading}
                              className={`${iconBtn} border-stone-200 hover:border-stone-300 text-stone-500 hover:text-stone-800`}
                              title="Regenerate"
                              aria-label="Regenerate"
                            >
                              {Icons.refreshLg}
                            </button>
                            <button
                              onClick={handleDeleteCurrent}
                              className={`${iconBtn} border-red-200 hover:border-red-300 text-red-500 hover:text-red-600`}
                              title="Delete"
                              aria-label="Delete"
                            >
                              {Icons.trashLg}
                            </button>
                          </>
                        )}
                      </div>
                    </>
                  )
                })()}
              </div>

              {/* Iframe Preview */}
              <div className="bg-white rounded-2xl overflow-hidden shadow-lg shadow-stone-200/60 border border-stone-200">
                <iframe
                  ref={iframeRef}
                  title="Morning Edition Magazine"
                  className="w-full border-0"
                  style={{ height: '80vh' }}
                />
              </div>
            </div>
          )}

          {/* Empty State */}
          {!magazineHtml && !loading && (
            <div className="flex flex-col items-center justify-center py-20">
              <div className="w-20 h-20 rounded-2xl bg-indigo-50 flex items-center justify-center mb-6">
                <span className="text-indigo-400 scale-150">{Icons.newspaper}</span>
              </div>
              <h2 className="font-[Fraunces] text-2xl font-bold text-stone-800 mb-2">
                Ready to curate
              </h2>
              <p className="text-stone-400 text-base max-w-sm text-center leading-relaxed">
                Select a source above and generate your personalized morning briefing powered by Claude & Gemini.
              </p>
              <div className="flex items-center gap-6 mt-8 text-xs text-stone-400">
                <span className="flex items-center gap-1.5">
                  {Icons.sparkles} AI-curated
                </span>
                <span className="text-stone-300">·</span>
                <span className="flex items-center gap-1.5">
                  {Icons.zap} 10 stories
                </span>
                <span className="text-stone-300">·</span>
                <span className="flex items-center gap-1.5">
                  {Icons.fileText} Magazine layout
                </span>
              </div>
            </div>
          )}

          {/* Loading State */}
          {loading && !magazineHtml && (
            <div className="flex flex-col items-center justify-center py-20">
              <div className="relative w-20 h-20 mb-8">
                <div className="absolute inset-0 rounded-2xl bg-indigo-100 animate-pulse" />
                <div className="absolute inset-0 flex items-center justify-center text-indigo-500">
                  {Icons.sparkles}
                </div>
              </div>
              <h2 className="font-[Fraunces] text-xl font-bold text-stone-700 mb-2">
                Crafting your edition…
              </h2>
              <p className="text-stone-400 text-sm">This typically takes 30–60 seconds</p>
            </div>
          )}
        </div>

        {/* Footer */}
        <footer className="px-8 py-4 border-t border-stone-100 text-xs text-stone-400 flex items-center gap-2">
          <span className="text-indigo-400">{Icons.sparkles}</span>
          Powered by Anthropic Claude & Google Gemini
          <span className="ml-auto">Morning Edition v1.0</span>
        </footer>
      </main>

      {/* ── X Article Modal ── */}
      {xModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm" onClick={() => setXModalOpen(false)}>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-3xl mx-4 overflow-hidden flex flex-col" style={{ maxHeight: '92vh' }} onClick={e => e.stopPropagation()}>

            <div className="px-6 py-5 border-b border-stone-100 flex items-center gap-3 shrink-0">
              <span className="text-stone-800">{Icons.xlogo}</span>
              <div>
                <h3 className="font-semibold text-stone-800 text-lg">X Article</h3>
                <p className="text-stone-400 text-xs mt-0.5">A first-person opinion piece on one random story, with a matching cover. Copy the text, download the banner, paste both into X.</p>
              </div>
              <button onClick={() => setXModalOpen(false)} className="ml-auto text-stone-400 hover:text-stone-600 p-1 rounded-lg hover:bg-stone-100 transition-colors">
                {Icons.x}
              </button>
            </div>

            {xArticle && (
              <div className="px-6 py-3.5 border-b border-stone-100 bg-stone-50 flex flex-wrap items-center gap-3 shrink-0">
                <label className="text-xs font-semibold text-stone-500 uppercase tracking-wider" htmlFor="x-theme">Banner theme</label>
                <select
                  id="x-theme"
                  value={xStyle}
                  onChange={e => setXStyle(e.target.value)}
                  className="text-xs font-semibold border border-stone-200 rounded-lg px-3 py-1.5 bg-white text-stone-700"
                >
                  <option value="professional">Professional</option>
                  <option value="editorial">Editorial</option>
                  <option value="dark">Dark</option>
                  <option value="hot">Hot Takes</option>
                </select>
                {xEntry && xEntry.items.length > 1 && (
                  <div className="flex items-center gap-1 ml-2" aria-label="Article history">
                    <button
                      onClick={() => stepXHistory(-1)}
                      disabled={xLoading || xEntry.pos === 0}
                      className="w-7 h-7 rounded-lg border border-stone-200 bg-white text-stone-600 hover:border-stone-400 disabled:opacity-30 text-sm"
                      title="Previous article"
                      aria-label="Previous article"
                    >‹</button>
                    <span className="text-xs font-semibold text-stone-500 tabular-nums px-1">{xEntry.pos + 1} / {xEntry.items.length}</span>
                    <button
                      onClick={() => stepXHistory(1)}
                      disabled={xLoading || xEntry.pos === xEntry.items.length - 1}
                      className="w-7 h-7 rounded-lg border border-stone-200 bg-white text-stone-600 hover:border-stone-400 disabled:opacity-30 text-sm"
                      title="Next article"
                      aria-label="Next article"
                    >›</button>
                  </div>
                )}
                <div className="flex-1" />
                <button
                  onClick={generateXArticle}
                  disabled={xLoading}
                  className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-xs font-semibold bg-white border border-stone-200 text-stone-600 hover:border-stone-400 hover:text-stone-900 transition-all disabled:opacity-50"
                >
                  {Icons.refreshLg}
                  Pick another random story
                </button>
              </div>
            )}

            <div className="flex-1 overflow-y-auto px-6 py-5">
              {xLoading && (
                <div className="flex flex-col items-center justify-center py-16 gap-3 text-stone-500 text-sm">
                  <svg className="animate-spin h-6 w-6" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" /></svg>
                  Picking a story, reading the original and writing the article. This can take a minute.
                </div>
              )}
              {xError && (
                <div className="bg-red-50 border border-red-200 rounded-xl px-5 py-4 text-red-600 text-sm flex items-start gap-3">
                  <span className="text-red-400 mt-0.5">⚠</span>
                  <span>{xError}</span>
                </div>
              )}

              {xArticle && !xLoading && (
                <div>
                  {/* Banner */}
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-stone-500">Cover banner · 1920×368</span>
                    <button
                      onClick={downloadXBanner}
                      disabled={xPngBusy}
                      className="flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-stone-800 hover:bg-stone-900 text-white transition-all disabled:opacity-50 shrink-0 ml-3"
                    >
                      {xPngBusy ? (
                        <svg className="animate-spin h-3.5 w-3.5" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" /></svg>
                      ) : Icons.download}
                      Download PNG
                    </button>
                  </div>
                  <img
                    src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(xArticle.svgs[xStyle] || xArticle.svgs.professional)}`}
                    alt="Abstract cover banner for the article"
                    className="w-full rounded-lg border border-stone-200 shadow-sm"
                    style={{ aspectRatio: '1920 / 368' }}
                  />

                  {/* Article */}
                  <div className="mt-6 flex items-start gap-3">
                    <div className="min-w-0 flex-1">
                      <p className="text-[11px] text-stone-400 mb-1">
                        About: {xArticle.story_headline} · {xArticle.word_count} words
                        {xArticle.source_quality === 'full'
                          ? ` · written from ${xArticle.sources_read.length} source${xArticle.sources_read.length === 1 ? '' : 's'}`
                          : ' · original not readable, so this is a shorter piece'}
                      </p>
                      <h2 className="font-[Fraunces] text-2xl font-black text-stone-900 leading-tight">{xArticle.title}</h2>
                      {xArticle.subtitle && <p className="text-stone-500 mt-1">{xArticle.subtitle}</p>}
                    </div>
                    <div className="flex gap-2 shrink-0">
                      <button
                        onClick={() => copyToClipboard(xArticle.title, 'x-title')}
                        className={`flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg transition-all ${copiedIndex === 'x-title' ? 'bg-emerald-500 text-white' : 'bg-stone-800 hover:bg-stone-900 text-white'}`}
                      >
                        {copiedIndex === 'x-title' ? Icons.check : Icons.copy}
                        {copiedIndex === 'x-title' ? 'Copied!' : 'Title'}
                      </button>
                      <button
                        onClick={() => copyToClipboard(xArticle.body, 'x-body')}
                        className={`flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg transition-all ${copiedIndex === 'x-body' ? 'bg-emerald-500 text-white' : 'bg-stone-800 hover:bg-stone-900 text-white'}`}
                      >
                        {copiedIndex === 'x-body' ? Icons.check : Icons.copy}
                        {copiedIndex === 'x-body' ? 'Copied!' : 'Article'}
                      </button>
                    </div>
                  </div>
                  <div className="mt-4 border-t border-stone-100 pt-4">{renderXBody(xArticle.body)}</div>

                  {xArticle.remaining_issues?.length > 0 && (
                    <div className="mt-4 bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 text-xs text-amber-800">
                      <p className="font-semibold mb-1">The automatic check still flagged this draft. Read it before posting:</p>
                      <ul className="list-disc pl-4 space-y-0.5">{xArticle.remaining_issues.map((m, i) => <li key={i}>{m}</li>)}</ul>
                    </div>
                  )}
                  <p className="text-[11px] text-stone-400 mt-4">
                    Opinion written by AI from the linked sources. Check the facts and make it your own before posting.
                  </p>
                </div>
              )}
            </div>

            <div className="px-6 py-4 border-t border-stone-100 flex items-center justify-end shrink-0">
              <button onClick={() => setXModalOpen(false)} className="px-5 py-2.5 rounded-xl text-sm font-medium text-stone-500 hover:text-stone-700 hover:bg-stone-100 transition-colors">
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── LinkedIn Posts Modal ── */}
      {linkedinModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm" onClick={() => setLinkedinModalOpen(false)}>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-2xl mx-4 overflow-hidden flex flex-col" style={{ maxHeight: '90vh' }} onClick={e => e.stopPropagation()}>

            {/* Modal Header */}
            <div className="px-6 py-5 border-b border-stone-100 flex items-center gap-3 shrink-0">
              <span className="text-sky-500">{Icons.linkedin}</span>
              <div>
                <h3 className="font-semibold text-stone-800 text-lg">LinkedIn Post</h3>
                <p className="text-stone-400 text-xs mt-0.5">Post + image card for the day's strongest story — upload the PNG, paste the post, add the link as the first comment</p>
              </div>
              <button onClick={() => setLinkedinModalOpen(false)} className="ml-auto text-stone-400 hover:text-stone-600 p-1 rounded-lg hover:bg-stone-100 transition-colors">
                {Icons.x}
              </button>
            </div>

            {/* Style Picker + Export Bar — only shown when posts are ready */}
            {linkedinPosts && (
              <div className="px-6 py-3.5 border-b border-stone-100 bg-stone-50 flex flex-wrap items-center gap-3 shrink-0">
                {/* Style pills */}
                <span className="text-xs font-semibold text-stone-500 uppercase tracking-wider shrink-0">Style</span>
                {[
                  ...(linkedinPosts[0]?.default_style === 'hot' ? [{ id: 'hot', label: 'Hot Takes', icon: '🔥' }] : []),
                  { id: 'professional', label: 'Professional', icon: '◼' },
                  { id: 'editorial',    label: 'Editorial',    icon: '◆' },
                  { id: 'dark',         label: 'Dark',         icon: '◉' },
                ].map(s => (
                  <button
                    key={s.id}
                    onClick={() => setLinkedinStyle(s.id)}
                    className={`flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold border transition-all ${
                      linkedinStyle === s.id
                        ? 'bg-sky-600 text-white border-sky-600 shadow-sm'
                        : 'bg-white text-stone-600 border-stone-200 hover:border-sky-300 hover:text-sky-600'
                    }`}
                  >
                    <span className={linkedinStyle === s.id ? 'opacity-100' : 'opacity-40'}>{s.icon}</span>
                    {s.label}
                  </button>
                ))}

                {/* Spacer */}
                <div className="flex-1" />

                {/* Export buttons */}
                <button
                  onClick={exportLinkedinHtml}
                  disabled={linkedinExporting}
                  className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-xs font-semibold bg-white border border-stone-200 text-stone-600 hover:border-sky-300 hover:text-sky-700 transition-all disabled:opacity-50"
                >
                  {Icons.download}
                  HTML
                </button>
                <button
                  onClick={exportLinkedinPdf}
                  disabled={linkedinExporting}
                  className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-xs font-semibold bg-sky-600 hover:bg-sky-700 text-white border border-sky-600 transition-all shadow-sm disabled:opacity-50"
                >
                  {linkedinExporting ? (
                    <svg className="animate-spin h-3.5 w-3.5" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" /></svg>
                  ) : Icons.pdf}
                  PDF
                </button>
              </div>
            )}

            {/* Modal Body */}
            <div className="overflow-y-auto flex-1 px-6 py-5 space-y-5">
              {linkedinLoading && (
                <div className="flex flex-col items-center justify-center py-16">
                  <svg className="animate-spin h-8 w-8 text-sky-500 mb-4" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  <p className="text-stone-500 text-sm font-medium">Claude is picking the day's strongest story and writing the post…</p>
                  <p className="text-stone-400 text-xs mt-1">This takes about 20–40 seconds</p>
                </div>
              )}

              {linkedinError && (
                <div className="bg-red-50 border border-red-200 rounded-xl px-5 py-4 text-red-600 text-sm flex items-start gap-3">
                  <span className="text-red-400 mt-0.5">⚠</span>
                  <span>{linkedinError}</span>
                </div>
              )}

              {linkedinPosts && linkedinPosts.map((item, idx) => (
                <div key={idx} className={`rounded-xl overflow-hidden border transition-all ${
                  linkedinStyle === 'dark'
                    ? 'border-slate-600 bg-slate-900'
                    : linkedinStyle === 'editorial'
                    ? 'border-amber-200 bg-amber-50/30'
                    : 'border-stone-200 bg-white'
                }`}>
                  {/* Card Header */}
                  <div className={`flex items-center justify-between px-4 py-3 border-b ${
                    linkedinStyle === 'dark'
                      ? 'bg-slate-800 border-slate-600'
                      : linkedinStyle === 'editorial'
                      ? 'bg-amber-50 border-amber-200'
                      : 'bg-stone-50 border-stone-100'
                  }`}>
                    <div className="flex items-center gap-2.5 min-w-0">
                      <span className={`text-xs font-bold px-2 py-0.5 rounded-full shrink-0 ${
                        linkedinStyle === 'dark'
                          ? 'text-teal-400 bg-teal-400/10 border border-teal-500/30'
                          : linkedinStyle === 'editorial'
                          ? 'text-amber-700 bg-amber-100 border border-amber-300'
                          : 'text-sky-600 bg-sky-50 border border-sky-200'
                      }`}>
                        {linkedinStyle === 'editorial'
                          ? ['I','II','III','IV','V','VI','VII','VIII','IX','X'][idx] || String(idx+1)
                          : linkedinStyle === 'dark'
                          ? `[${String(idx+1).padStart(2,'0')}]`
                          : String(idx+1).padStart(2,'0')
                        }
                      </span>
                      <span className={`text-sm font-semibold truncate ${
                        linkedinStyle === 'dark' ? 'text-slate-200' : 'text-stone-700'
                      }`}>
                        {item.headline}
                      </span>
                    </div>
                    <button
                      onClick={() => copyToClipboard(item.post, idx)}
                      className={`flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg transition-all shrink-0 ml-3 ${
                        copiedIndex === idx
                          ? 'bg-emerald-500 text-white'
                          : 'bg-sky-600 hover:bg-sky-700 text-white'
                      }`}
                    >
                      {copiedIndex === idx ? Icons.check : Icons.copy}
                      {copiedIndex === idx ? 'Copied!' : 'Copy'}
                    </button>
                  </div>
                  {/* Post Text */}
                  <div className="px-4 py-4">
                    <pre className={`text-sm whitespace-pre-wrap leading-relaxed ${
                      linkedinStyle === 'dark'
                        ? 'font-mono text-slate-300 text-xs'
                        : linkedinStyle === 'editorial'
                        ? 'font-serif text-stone-700'
                        : 'font-sans text-stone-700'
                    }`}>
                      {item.post}
                    </pre>
                  </div>

                  {/* Share card preview + PNG download */}
                  {item.svgs?.[linkedinStyle] && (
                    <div className="px-4 pb-4">
                      <div className="flex items-center justify-between mb-2">
                        <span className={`text-xs font-semibold uppercase tracking-wider ${linkedinStyle === 'dark' ? 'text-slate-400' : 'text-stone-500'}`}>
                          Image card · story: {item.story_headline}
                        </span>
                        <button
                          onClick={() => downloadLinkedinPng(item.card)}
                          disabled={linkedinPngBusy}
                          className="flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-700 text-white transition-all disabled:opacity-50 shrink-0 ml-3"
                        >
                          {linkedinPngBusy ? (
                            <svg className="animate-spin h-3.5 w-3.5" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" /></svg>
                          ) : Icons.download}
                          Download PNG
                        </button>
                      </div>
                      <img
                        src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(item.svgs[linkedinStyle])}`}
                        alt={`LinkedIn card: ${item.card?.title || ''}`}
                        style={{ width: '2in', height: '2in' }}
                        className="mx-auto rounded-lg border border-stone-200 shadow-sm"
                      />
                      <p className={`text-[11px] mt-2 text-center ${linkedinStyle === 'dark' ? 'text-slate-500' : 'text-stone-400'}`}>
                        Pick a style above to change the card theme. Square card, 2 in × 2 in (PNG 1200×1200 px).
                      </p>
                    </div>
                  )}

                  {/* First comment (link goes here, not in the post body) */}
                  {item.first_comment && (
                    <div className={`px-4 py-3 border-t flex items-start gap-3 ${
                      linkedinStyle === 'dark' ? 'border-slate-600 bg-slate-800' : 'border-stone-100 bg-stone-50'
                    }`}>
                      <div className="min-w-0 flex-1">
                        <p className={`text-xs font-semibold uppercase tracking-wider mb-1 ${linkedinStyle === 'dark' ? 'text-slate-400' : 'text-stone-500'}`}>
                          Post this as the first comment
                        </p>
                        <p className={`text-xs break-words ${linkedinStyle === 'dark' ? 'text-slate-300 font-mono' : 'text-stone-600'}`}>{item.first_comment}</p>
                      </div>
                      <button
                        onClick={() => copyToClipboard(item.first_comment, `c${idx}`)}
                        className={`flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg transition-all shrink-0 ${
                          copiedIndex === `c${idx}` ? 'bg-emerald-500 text-white' : 'bg-sky-600 hover:bg-sky-700 text-white'
                        }`}
                      >
                        {copiedIndex === `c${idx}` ? Icons.check : Icons.copy}
                        {copiedIndex === `c${idx}` ? 'Copied!' : 'Copy'}
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>

            {/* Modal Footer */}
            {linkedinPosts && (
              <div className="px-6 py-4 border-t border-stone-100 flex items-center justify-between shrink-0">
                <p className="text-xs text-stone-400">1 post + image card · <span className="capitalize">{linkedinStyle}</span> style</p>
                <button
                  onClick={() => setLinkedinModalOpen(false)}
                  className="px-5 py-2.5 rounded-xl text-sm font-medium text-stone-500 hover:text-stone-700 hover:bg-stone-100 transition-colors"
                >
                  Close
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── Email Modal ── */}
      {emailModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm" onClick={() => setEmailModalOpen(false)}>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 overflow-hidden" onClick={e => e.stopPropagation()}>
            {/* Modal Header */}
            <div className="px-6 py-5 border-b border-stone-100 flex items-center gap-3">
              <span className="text-indigo-500">{Icons.mail}</span>
              <h3 className="font-semibold text-stone-800 text-lg">Send Magazine via Email</h3>
              <button onClick={() => setEmailModalOpen(false)} className="ml-auto text-stone-400 hover:text-stone-600 p-1 rounded-lg hover:bg-stone-100 transition-colors">
                {Icons.x}
              </button>
            </div>

            {/* Modal Body */}
            <div className="px-6 py-5">
              <p className="text-stone-500 text-sm mb-4">
                Recipients will get a styled email digest with the full magazine PDF attached. All article links remain clickable in the PDF.
              </p>

              <label className="block text-xs font-semibold text-stone-500 uppercase tracking-wider mb-2">
                To (comma-separated)
              </label>
              <input
                type="text"
                value={emailTo}
                onChange={e => setEmailTo(e.target.value)}
                placeholder="alice@example.com, bob@example.com"
                className="w-full px-4 py-3 border border-stone-200 rounded-xl text-sm text-stone-800 placeholder:text-stone-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition-all"
                onKeyDown={e => e.key === 'Enter' && sendEmail()}
              />

              {currentArchiveEntry && (
                <div className="mt-4 flex items-center gap-2 text-xs text-stone-400 bg-stone-50 rounded-lg px-3 py-2">
                  {Icons.pdf}
                  <span>Attaching: <strong className="text-stone-600">{currentArchiveEntry.filename.replace('.html', '.pdf')}</strong></span>
                </div>
              )}

              {/* Status */}
              {emailStatus && (
                <div className={`mt-4 px-4 py-3 rounded-xl text-sm ${emailStatus.ok ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-red-50 text-red-600 border border-red-200'}`}>
                  {emailStatus.ok ? '✓' : '⚠'} {emailStatus.msg}
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div className="px-6 py-4 border-t border-stone-100 flex justify-end gap-3">
              <button
                onClick={() => setEmailModalOpen(false)}
                className="px-5 py-2.5 rounded-xl text-sm font-medium text-stone-500 hover:text-stone-700 hover:bg-stone-100 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={sendEmail}
                disabled={emailSending || !emailTo.trim()}
                className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 disabled:bg-stone-300 disabled:cursor-not-allowed text-white font-semibold px-6 py-2.5 rounded-xl transition-all text-sm shadow-md shadow-indigo-200"
              >
                {emailSending ? (
                  <>
                    <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" /></svg>
                    Sending…
                  </>
                ) : (
                  <>
                    {Icons.send}
                    Send
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App