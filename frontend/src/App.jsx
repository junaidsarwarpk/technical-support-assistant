import { useState } from "react";
import ChatWindow from "./components/ChatWindow";
import { sendMessage } from "./api/chat";
import "./index.css";

const QUICK_PROMPTS = [
  {
    label: "Test 1: Money",
    message: "hey can't afford the $13/month care+ anymore, need to cancel",
    email: "sarah.chen@email.com",
  },
  {
    label: "Test 2: Overheating",
    message: "this phone keeps overheating, want to return it and cancel everything",
    email: "mike.rodriguez@email.com",
  },
  {
    label: "Test 3: Value",
    message: "paying for care+ but never used it, maybe just get rid of it?",
    email: "lisa.kim@email.com",
  },
  {
    label: "Test 4: Tech",
    message: "my phone won't charge anymore, tried different cables",
    email: "james.wilson@email.com",
  },
  {
    label: "Test 5: Billing",
    message: "got charged $15.99 but thought care+ was $12.99, what's the extra?",
    email: "maria.garcia@email.com",
  },
];

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [email, setEmail] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [activeAgent, setActiveAgent] = useState("greeter");
  const [loading, setLoading] = useState(false);
  const [showDebug, setShowDebug] = useState(true);
  const [debugInfo, setDebugInfo] = useState({
    tool_calls: [],
    rag_queries: [],
    intent: null,
    resolution: null,
  });

  async function handleSend(text, overrideEmail) {
    const message = text || input.trim();
    if (!message || loading) return;

    const customerEmail = overrideEmail || email || null;
    setMessages((prev) => [...prev, { role: "user", content: message }]);
    setInput("");
    setLoading(true);

    try {
      const data = await sendMessage({
        message,
        sessionId,
        customerEmail,
      });

      setSessionId(data.session_id);
      setActiveAgent(data.active_agent);
      setDebugInfo({
        tool_calls: data.tool_calls || [],
        rag_queries: data.rag_queries || [],
        intent: data.intent,
        resolution: data.resolution,
      });
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Error: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleQuickPrompt(prompt) {
    setEmail(prompt.email);
    handleSend(prompt.message, prompt.email);
  }

  function handleNewChat() {
    setMessages([]);
    setSessionId(null);
    setActiveAgent("greeter");
    setDebugInfo({ tool_calls: [], rag_queries: [], intent: null, resolution: null });
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h1>TechFlow</h1>
        <p className="tagline">Customer Support Bot</p>
        <button type="button" className="new-chat-btn" onClick={handleNewChat}>
          New Conversation
        </button>
        <div className="email-field">
          <label htmlFor="email">Customer Email</label>
          <input
            id="email"
            type="email"
            placeholder="sarah.chen@email.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div className="quick-prompts">
          <h3>Test Scenarios</h3>
          {QUICK_PROMPTS.map((p) => (
            <button
              key={p.label}
              type="button"
              className="quick-btn"
              onClick={() => handleQuickPrompt(p)}
              disabled={loading}
            >
              {p.label}
            </button>
          ))}
        </div>
      </aside>

      <main className="main">
        <ChatWindow
          messages={messages}
          activeAgent={activeAgent}
          loading={loading}
          debugInfo={debugInfo}
          showDebug={showDebug}
          onToggleDebug={() => setShowDebug((v) => !v)}
        />
        <form
          className="input-bar"
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
        >
          <input
            type="text"
            placeholder="Type your message..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={loading}
          />
          <button type="submit" disabled={loading || !input.trim()}>
            Send
          </button>
        </form>
      </main>
    </div>
  );
}
