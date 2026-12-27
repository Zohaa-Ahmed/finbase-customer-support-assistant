import { useState, useRef, useEffect } from "react";
import { sendChatMessage, resetConversation } from "./services/api";
import "./App.css";

const SUGGESTED_QUESTIONS = [
  {
    category: "Fixed Deposits",
    question: "What is the minimum fixed deposit amount and senior citizen FD rate?",
  },
  {
    category: "Payments & UPI",
    question: "What are the UPI limits after resetting my PIN?",
  },
  {
    category: "Credit Cards",
    question: "What are the annual fees and cashback benefits on the FinBase Neo Credit Card?",
  },
  {
    category: "Personal Loans",
    question: "What is the foreclosure charge if I close my personal loan within 18 months?",
  },
  {
    category: "KYC & Security",
    question: "What documents are accepted for KYC?",
  },
  {
    category: "Out of Scope Test",
    question: "Does FinBase offer a 30-year home loan?",
  },
];

const INITIAL_MESSAGE = {
  role: "assistant",
  content:
    "Hello! I'm FinBase's AI Customer Support Assistant. Ask me anything about Fixed Deposits, UPI & Payments, Credit Cards, Savings Accounts, Personal Loans, or KYC & Security.",
  sources: [],
  grounded: true,
};

export default function App() {
  const [messages, setMessages] = useState([INITIAL_MESSAGE]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [conversationId] = useState(() => `session_${Date.now()}`);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSend = async (customQuestion) => {
    const text = (customQuestion ?? input).trim();
    if (!text || loading) return;

    setError("");
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);

    try {
      const data = await sendChatMessage(text, conversationId);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.answer,
          sources: data.sources || [],
          grounded: data.grounded,
          rewrittenQuery: data.rewritten_query,
        },
      ]);
    } catch (err) {
      setError(err.message || "Unable to reach FinBase support server.");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    try {
      await resetConversation(conversationId);
    } catch {
      // Ignore reset network errors
    }
    setMessages([INITIAL_MESSAGE]);
    setError("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="app-container">
      <header className="header">
        <div className="brand">
          <div className="logo">FB</div>
          <div>
            <h1>FinBase Support</h1>
            <p className="subtitle">
              <span className="status-dot" /> Online · AI-Powered Policy Assistant
            </p>
          </div>
        </div>
        <button className="reset-btn" onClick={handleReset} disabled={loading}>
          New Chat
        </button>
      </header>

      <main className="chat-main">
        {messages.length === 1 && (
          <section className="suggestions-section">
            <h2>How can we help you today?</h2>
            <div className="suggestions-grid">
              {SUGGESTED_QUESTIONS.map((item, idx) => (
                <button
                  key={idx}
                  className="suggestion-card"
                  onClick={() => handleSend(item.question)}
                  disabled={loading}
                >
                  <span className="suggestion-tag">{item.category}</span>
                  <span className="suggestion-text">{item.question}</span>
                </button>
              ))}
            </div>
          </section>
        )}

        <div className="messages-list">
          {messages.map((msg, idx) => (
            <div key={idx} className={`message-row ${msg.role}`}>
              <div className={`message-bubble ${msg.role}`}>
                <div className="message-content">{msg.content}</div>

                {msg.role === "assistant" && msg.grounded === false && (
                  <div className="ungrounded-badge">
                    Not found in FinBase knowledge base
                  </div>
                )}

                {msg.sources && msg.sources.length > 0 && (
                  <div className="sources-box">
                    <div className="sources-title">Verified Sources</div>
                    <div className="sources-list">
                      {msg.sources.map((src, sIdx) => (
                        <div key={sIdx} className="source-card">
                          <div className="source-header">
                            <strong>{src.document}</strong>
                            <span className="source-meta">
                              Page {src.page} · {Math.round(src.similarity * 100)}% match
                            </span>
                          </div>
                          <div className="source-section">{src.section}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message-row assistant">
              <div className="message-bubble assistant loading-bubble">
                Searching FinBase policies...
              </div>
            </div>
          )}

          {error && <div className="error-banner">{error}</div>}
          <div ref={bottomRef} />
        </div>
      </main>

      <footer className="input-bar">
        <input
          type="text"
          placeholder="Ask a question about FinBase products, fees, limits, or policies..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
        />
        <button
          className="send-btn"
          onClick={() => handleSend()}
          disabled={loading || !input.trim()}
        >
          Send
        </button>
      </footer>
    </div>
  );
}