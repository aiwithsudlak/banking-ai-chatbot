export type ChatResponse = {
  request_id: string;
  session_id: string;
  reply: string;
};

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

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

export async function sendChatMessage(
  message: string,
  sessionId: string | null,
): Promise<ChatResponse> {
  const body = sessionId ? { message, session_id: sessionId } : { message };
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  let data: unknown;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  const requestId = response.headers.get('X-Request-ID');
  if (!response.ok) {
    throw new ChatApiError(
      `The chat service returned HTTP ${response.status}.`,
      response.status,
      requestId,
    );
  }

  if (
    !isRecord(data) ||
    typeof data.request_id !== 'string' ||
    typeof data.session_id !== 'string' ||
    typeof data.reply !== 'string'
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
  };
}
