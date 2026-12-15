export interface SSEMessage {
  event: string
  data: unknown
}

/**
 * POSTs to `url` and yields each Server-Sent Event the response streams
 * back, parsed from "event: <name>\ndata: <json>\n\n" frames. Shared by
 * both the brief-generation and Q&A flows, which hit different endpoints
 * but speak the same event framing.
 */
export async function* streamSSE(
  url: string,
  body: unknown,
  signal?: AbortSignal,
): AsyncGenerator<SSEMessage> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })

  if (!response.ok || !response.body) {
    throw new Error(`Request to ${url} failed with status ${response.status}`)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    let boundary = buffer.indexOf('\n\n')
    while (boundary !== -1) {
      const frame = buffer.slice(0, boundary)
      buffer = buffer.slice(boundary + 2)
      const message = parseFrame(frame)
      if (message) yield message
      boundary = buffer.indexOf('\n\n')
    }
  }
}

function parseFrame(frame: string): SSEMessage | null {
  let event = ''
  let data = ''
  for (const line of frame.split('\n')) {
    if (line.startsWith('event: ')) event = line.slice('event: '.length)
    else if (line.startsWith('data: ')) data = line.slice('data: '.length)
  }
  if (!event) return null
  return { event, data: JSON.parse(data) }
}
