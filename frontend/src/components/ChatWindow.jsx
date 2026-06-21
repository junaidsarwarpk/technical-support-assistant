import { useEffect, useRef } from "react";
import MessageBubble from "./MessageBubble";
import AgentBadge from "./AgentBadge";

export default function ChatWindow({
  messages,
  activeAgent,
  loading,
  debugInfo,
  showDebug,
  onToggleDebug,
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  return (
    <div className="chat-window">
      <div className="chat-header">
        <div>
          <h2>TechFlow Support</h2>
          <p>Care+ customer assistance</p>
        </div>
        <AgentBadge agent={activeAgent} />
      </div>

      <div className="messages">
        {messages.length === 0 && (
          <div className="empty-state">
            <p>How can we help you today?</p>
            <p className="hint">Try one of the 5 test scenarios from the assignment.</p>
          </div>
        )}
        {messages.map((msg, i) => (
          <MessageBubble key={i} role={msg.role} content={msg.content} />
        ))}
        {loading && <div className="typing">Agent is thinking...</div>}
        <div ref={bottomRef} />
      </div>

      <div className="debug-section">
        <button type="button" className="debug-toggle" onClick={onToggleDebug}>
          {showDebug ? "Hide" : "Show"} Debug Panel
        </button>
        {showDebug && (
          <div className="debug-panel">
            <h4>Tool Calls</h4>
            <pre>{JSON.stringify(debugInfo.tool_calls, null, 2)}</pre>
            <h4>RAG Queries</h4>
            <pre>{JSON.stringify(debugInfo.rag_queries, null, 2)}</pre>
            <h4>Intent / Resolution</h4>
            <pre>
              {JSON.stringify(
                { intent: debugInfo.intent, resolution: debugInfo.resolution },
                null,
                2
              )}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
