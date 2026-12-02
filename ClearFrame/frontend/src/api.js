// Upload with progress (fetch cannot report upload progress, XHR can).
export function analyzeVideo(file, onUploadProgress, onUploaded) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', '/api/analyze')
    xhr.upload.onprogress = (e) => e.lengthComputable && onUploadProgress(e.loaded / e.total)
    xhr.upload.onload = () => onUploaded()
    xhr.onerror = () => reject(new Error('Could not reach the ClearFrame backend. Is it running?'))
    xhr.onload = () => {
      let body = {}
      try { body = JSON.parse(xhr.responseText) } catch { /* not JSON */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(body)
      else reject(new Error(body.detail || `Request failed (${xhr.status})`))
    }
    const form = new FormData()
    form.append('file', file)
    xhr.send(form)
  })
}

async function json(res) {
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(body.detail || `Request failed (${res.status})`)
  return body
}

export const startRemoval = (jobId, boxes) =>
  fetch(`/api/jobs/${jobId}/remove`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ boxes }),
  }).then(json)

export const getJob = (jobId) => fetch(`/api/jobs/${jobId}`).then(json)
export const getHealth = () => fetch('/api/health').then(json)
export const frameUrl = (jobId, i) => `/api/jobs/${jobId}/frame/${i}`
