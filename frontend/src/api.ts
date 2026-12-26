export type ChatCitation = {
  source: string;
  section?: string | null;
  score?: number | null;
};

export type ChatResponse = {
  request_id: string;
  session_id: string;
  reply: string;
  options: string[];
  citations: ChatCitation[];
};

export type ChatVersion = 'v1' | 'v2' | 'v3';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '') ?? '';

export class ChatApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly requestId: string | null,
  ) {
    super(message);
    this.name = 'ChatApiError';
  }
}

export async function sendChatMessage(
  message: string,
  sessionId: string | null,
  version: ChatVersion = 'v1',
): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/api/${version}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      ...(sessionId ? { session_id: sessionId } : {}),
    }),
  });

  const requestId = response.headers.get('X-Request-ID');
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof data === 'object' &&
      data !== null &&
      'detail' in data &&
      typeof data.detail === 'string'
        ? data.detail
        : `The chat service returned HTTP ${response.status}.`;
    throw new ChatApiError(
      detail,
      response.status,
      requestId,
    );
  }

  if (
    typeof data !== 'object' ||
    data === null ||
    !('request_id' in data) ||
    typeof data.request_id !== 'string' ||
    !('session_id' in data) ||
    typeof data.session_id !== 'string' ||
    !('reply' in data) ||
    typeof data.reply !== 'string' ||
    !('options' in data) ||
    !Array.isArray(data.options) ||
    !data.options.every((option) => typeof option === 'string')
  ) {
    throw new ChatApiError(
      'The chat service returned an unexpected response.',
      response.status,
      requestId,
    );
  }

  const citations: ChatCitation[] = [];
  if ('citations' in data) {
    if (
      !Array.isArray(data.citations) ||
      !data.citations.every(
        (citation) =>
          typeof citation === 'object' &&
          citation !== null &&
          'source' in citation &&
          typeof citation.source === 'string' &&
          (!('section' in citation) ||
            citation.section === null ||
            typeof citation.section === 'string') &&
          (!('score' in citation) ||
            citation.score === null ||
            typeof citation.score === 'number'),
      )
    ) {
      throw new ChatApiError(
        'The chat service returned invalid citations.',
        response.status,
        requestId,
      );
    }
    citations.push(...data.citations);
  }

  return {
    request_id: data.request_id,
    session_id: data.session_id,
    reply: data.reply,
    options: data.options,
    citations,
  };
}
