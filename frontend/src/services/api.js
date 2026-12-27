const API_BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function sendChatMessage(question, conversationId) {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      conversation_id: conversationId,
    }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed with status ${response.status}`);
  }

  return response.json();
}

export async function resetConversation(conversationId) {
  await fetch(
    `${API_BASE_URL}/api/chat/reset?conversation_id=${encodeURIComponent(conversationId)}`,
    { method: "POST" }
  );
}