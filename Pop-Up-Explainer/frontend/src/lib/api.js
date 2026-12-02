async function request(path, options) {
  let res
  try {
    res = await fetch(path, options)
  } catch {
    throw new Error('Cannot reach the backend. Is it running on port 8080?')
  }
  let body = null
  try {
    body = await res.json()
  } catch {
    // non-JSON error page from the proxy
  }
  if (!res.ok) {
    const detail = typeof body?.detail === 'string' ? body.detail : Array.isArray(body?.detail) ? 'Please check the concept and try again.' : ''
    throw new Error(detail || `Request failed (${res.status}).`)
  }
  return body
}

export const getStatus = () => request('/api/status')
export const getExample = () => request('/api/example')

export const generateScene = (concept) =>
  request('/api/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ concept }),
  })
