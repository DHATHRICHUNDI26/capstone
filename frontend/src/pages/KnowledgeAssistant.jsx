import { useState } from "react";
import { apiRequest } from "../services/api";
import "../styles/KnowledgeAssistant.css";
import "../styles/Documents.css";
export default function KnowledgeAssistant() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();

    if (!question.trim() || loading) return;

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await apiRequest("/rag/query", {
        method: "POST",
        body: { question: question.trim() },
      });

      setResult(data);
      setQuestion("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="knowledge-page">
      <div className="knowledge-heading">
        <div>
          <span className="page-eyebrow">AI POWERED KNOWLEDGE</span>
          <h1>Knowledge Assistant</h1>
          <p>Find answers from your organization's knowledge documents.</p>
        </div>
        <div className="assistant-status">
          <span className="status-dot"></span>
          AI Assistant
        </div>
      </div>

      <div className="chat-container">
        {!result && !loading && (
          <div className="welcome-panel">
            <div className="welcome-icon">✦</div>
            <h2>How can I help you today?</h2>
            <p>
              Ask a question about your organization's documents.
              I'll search the available knowledge and provide an answer
              with supporting sources.
            </p>
          </div>
        )}

        <form className="question-form" onSubmit={handleSubmit}>
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask anything about your documents..."
            rows={3}
            required
          />

          <div className="input-footer">
            <span>Answers are based on accessible knowledge documents.</span>
            <button type="submit" disabled={loading || !question.trim()}>
              {loading ? "Searching..." : "Ask Assistant →"}
            </button>
          </div>
        </form>

        {loading && (
          <div className="loading-panel">
            <span className="loading-spinner"></span>
            Searching your knowledge documents...
          </div>
        )}

        {error && <div className="error-panel">{error}</div>}

        {result && (
          <div className="response-panel">
            <div className="response-heading">
              <span className="response-icon">✦</span>
              <div>
                <h2>Assistant Response</h2>
                <span>Generated from your knowledge base</span>
              </div>
            </div>

            <div className="answer-content">{result.answer}</div>

            <div className="sources-section">
              <h3>Supporting Sources</h3>

              {result.sources.length === 0 ? (
                <p className="no-sources">No source documents found.</p>
              ) : (
                <div className="source-list">
                  {result.sources.map((source, index) => (
                    <div
                      className="source-card"
                      key={`${source.document_id}-${index}`}
                    >
                      <div className="source-number">{index + 1}</div>
                      <div className="source-details">
                        <strong>{source.filename}</strong>
                        <span>
                          Page: {source.page_number ?? "N/A"}
                        </span>
                      </div>
                      <div className="relevance-score">
                        {Number(source.relevance_score).toFixed(3)}
                        <span>Relevance</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}