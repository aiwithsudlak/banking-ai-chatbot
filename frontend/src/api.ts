export type ChatResponse = {
  request_id: string;
  session_id: string;
  reply: string;
  options: string[];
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
    throw new ChatApiError(
      `The chat service returned HTTP ${response.status}.`,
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

  return {
    request_id: data.request_id,
    session_id: data.session_id,
    reply: data.reply,
    options: data.options,
  };
}
