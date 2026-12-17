import { useState } from "react";
import { apiRequest } from "../services/api";
import "../styles/SupportAssistant.css";

export default function SupportAssistant() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const sendMessage = async (event) => {
    event.preventDefault();

    const message = input.trim();

    if (!message || loading) {
      return;
    }

    setError("");
    setInput("");
    setMessages((previous) => [
      ...previous,
      { role: "user", content: message },
    ]);
    setLoading(true);

    try {
      const response = await apiRequest("/workflows/agent", {
        method: "POST",
        body: { message },
      });

      if (!response?.answer) {
        throw new Error("The assistant returned an empty response.");
      }

      setMessages((previous) => [
        ...previous,
        { role: "assistant", content: response.answer },
      ]);
    } catch (err) {
      setError(err.message || "Unable to contact the Support Assistant.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="support-page">
      <div className="support-heading">
        <div>
          <span className="page-eyebrow">WORKFLOW ASSISTANCE</span>
          <h1>Support Assistant</h1>
          <p>
            Ask questions about support requests or request assistance with
            submitting a support request.
          </p>
        </div>

        <div className="assistant-status">
          <span className="status-dot"></span>
          Assistant available
        </div>
      </div>

      <div className="support-chat-container">
        {messages.length === 0 ? (
          <div className="support-welcome">
            <div className="support-welcome-icon">✦</div>
            <h2>How can I help you?</h2>
            <p>
              Describe your support issue or ask about the status of a support
              request.
            </p>
            <div className="support-examples">
              <span>Example questions</span>
              <p>"I need help with my laptop."</p>
              <p>"Can you check the status of my support request?"</p>
            </div>
          </div>
        ) : (
          <div className="support-messages" aria-live="polite">
            {messages.map((message, index) => (
              <div
                key={index}
                className={`support-message ${message.role}`}
              >
                <div className="support-message-label">
                  {message.role === "user" ? "You" : "Support Assistant"}
                </div>
                <div className="support-message-content">
                  {message.content}
                </div>
              </div>
            ))}
          </div>
        )}

        {loading && (
          <div className="support-loading">
            <span className="loading-spinner"></span>
            <span>Assistant is preparing a response...</span>
          </div>
        )}

        {error && (
          <div className="error-panel" role="alert">
            {error}
          </div>
        )}

        <form className="support-question-form" onSubmit={sendMessage}>
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Describe your support issue or ask a question..."
            rows={3}
            maxLength={2000}
            disabled={loading}
            aria-label="Message to Support Assistant"
          />

          <div className="support-input-footer">
            <span>Maximum 2000 characters</span>
            <button
              type="submit"
              disabled={loading || !input.trim()}
            >
              {loading ? "Sending..." : "Send message"}
            </button>
          </div>
        </form>

        <p className="support-approval-note">
          Support requests submitted through the assistant are proposals
          requiring approval before they become actual support requests.
        </p>
      </div>
    </div>
  );
}