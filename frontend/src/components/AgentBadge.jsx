const AGENT_LABELS = {
  greeter: "Greeter & Orchestrator",
  retention: "Retention Specialist",
  processor: "Account Processor",
  done: "Complete",
};

const AGENT_COLORS = {
  greeter: "#2563eb",
  retention: "#7c3aed",
  processor: "#059669",
  done: "#64748b",
};

export default function AgentBadge({ agent }) {
  const label = AGENT_LABELS[agent] || agent;
  const color = AGENT_COLORS[agent] || "#64748b";

  return (
    <div className="agent-badge" style={{ borderColor: color, color }}>

      <span className="agent-dot" style={{ background: color }} />
      {label}
    </div>
  );
}
