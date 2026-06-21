export async function sendMessage({ message, sessionId, customerEmail }) {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      customer_email: customerEmail || null,
    }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || "Failed to send message");
  }

  return response.json();
}

export async function checkHealth() {
  const response = await fetch("/api/health");
  return response.json();
}
