import { useState } from "react";
import client from "../api/client";
import { Bot, Send, CheckCircle2, Sparkles, XCircle } from "lucide-react";

export default function AiChatPanel({ projectId, onReviewBacklog, onStatusConfirmed }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [confirmingKey, setConfirmingKey] = useState("");

  const handleSend = async (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loading) return;

    setError("");
    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    const userMsg = { role: "user", content: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await client.post(`/api/projects/${projectId}/ai/chat`, {
        message: trimmed,
        history,
      });
      const data = res.data;
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.reply,
          toolsUsed: data.tools_used || [],
          proposedBacklog: data.proposed_backlog || null,
          proposedStatusChanges: (data.proposed_status_changes || []).map((p) => ({
            ...p,
            statusState: "pending",
          })),
        },
      ]);
    } catch (err) {
      setError(err.response?.data?.detail || "Assistant request failed");
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmStatus = async (msgIdx, propIdx, proposal) => {
    const key = `${msgIdx}-${propIdx}`;
    setConfirmingKey(key);
    setError("");
    try {
      await client.post(`/api/projects/${projectId}/ai/confirm-status`, {
        task_id: proposal.task_id,
        task_type: proposal.task_type,
        new_status: proposal.proposed_status,
      });
      setMessages((prev) =>
        prev.map((m, i) =>
          i === msgIdx
            ? {
                ...m,
                proposedStatusChanges: m.proposedStatusChanges.map((p, j) =>
                  j === propIdx ? { ...p, statusState: "confirmed" } : p
                ),
              }
            : m
        )
      );
      onStatusConfirmed();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to confirm status change");
    } finally {
      setConfirmingKey("");
    }
  };

  const handleDismissStatus = (msgIdx, propIdx) => {
    setMessages((prev) =>
      prev.map((m, i) =>
        i === msgIdx
          ? {
              ...m,
              proposedStatusChanges: m.proposedStatusChanges.map((p, j) =>
                j === propIdx ? { ...p, statusState: "dismissed" } : p
              ),
            }
          : m
      )
    );
  };

  return (
    <section className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-sm text-slate-900 flex items-center gap-1.5">
          <Bot className="w-4 h-4 text-indigo-600" />
          AI Scrum Assistant
        </h3>
        <span className="text-xs text-slate-500">
          Search tasks, check duplicates, propose status updates or backlog
        </span>
      </div>

      {messages.length > 0 && (
        <div className="max-h-80 overflow-y-auto space-y-3 border border-slate-100 rounded-lg p-3 bg-slate-50">
          {messages.map((msg, mIdx) => (
            <div
              key={mIdx}
              className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}
            >
              <div
                className={`max-w-[85%] rounded-lg px-3 py-2 text-sm whitespace-pre-wrap ${
                  msg.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "bg-white border border-slate-200 text-slate-800"
                }`}
              >
                {msg.content}
              </div>

              {msg.toolsUsed?.length > 0 && (
                <div className="flex flex-wrap gap-1 mt-1">
                  {msg.toolsUsed.map((t) => (
                    <span
                      key={t}
                      className="text-[11px] px-1.5 py-0.5 rounded bg-slate-200 text-slate-600"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              )}

              {msg.proposedBacklog && (
                <div className="mt-2 bg-indigo-50 border border-indigo-200 rounded-lg p-2.5 flex items-center justify-between gap-3 max-w-[85%]">
                  <div className="text-xs text-indigo-900">
                    Proposed backlog ready ({msg.proposedBacklog.epics?.length || 0} epics).
                  </div>
                  <button
                    type="button"
                    onClick={() => onReviewBacklog(msg.proposedBacklog)}
                    className="inline-flex items-center gap-1 text-xs font-medium bg-indigo-600 hover:bg-indigo-700 text-white px-2.5 py-1 rounded"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    Review & Save
                  </button>
                </div>
              )}

              {msg.proposedStatusChanges?.length > 0 && (
                <div className="mt-2 space-y-1.5 max-w-[85%] w-full">
                  {msg.proposedStatusChanges.map((prop, pIdx) => (
                    <div
                      key={`${prop.task_id}-${pIdx}`}
                      className="bg-amber-50 border border-amber-200 rounded-lg p-2.5 flex flex-wrap items-center justify-between gap-2"
                    >
                      <div className="text-xs text-amber-900">
                        <span className="font-semibold">{prop.title}</span>:{" "}
                        <span>{prop.current_status}</span> →{" "}
                        <span className="font-semibold">{prop.proposed_status}</span>
                      </div>

                      {prop.statusState === "pending" && (
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            disabled={confirmingKey === `${mIdx}-${pIdx}`}
                            onClick={() => handleConfirmStatus(mIdx, pIdx, prop)}
                            className="inline-flex items-center gap-1 text-xs font-medium bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white px-2.5 py-1 rounded"
                          >
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            Confirm
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDismissStatus(mIdx, pIdx)}
                            className="inline-flex items-center gap-1 text-xs font-medium bg-white border border-slate-300 text-slate-600 hover:bg-slate-100 px-2 py-1 rounded"
                          >
                            <XCircle className="w-3.5 h-3.5" />
                            Dismiss
                          </button>
                        </div>
                      )}
                      {prop.statusState === "confirmed" && (
                        <span className="text-xs font-medium text-emerald-700">Confirmed</span>
                      )}
                      {prop.statusState === "dismissed" && (
                        <span className="text-xs text-slate-500">Dismissed</span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {error && (
        <div className="p-2.5 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">
          {error}
        </div>
      )}

      <form onSubmit={handleSend} className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about tasks, duplicates, status updates, or generate stories..."
          className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg inline-flex items-center gap-1.5"
        >
          <Send className="w-4 h-4" />
          {loading ? "Thinking..." : "Send"}
        </button>
      </form>
    </section>
  );
}
