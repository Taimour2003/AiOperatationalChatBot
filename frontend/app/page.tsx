"use client";
import { useState, useRef, useEffect } from "react";

export default function ChatBotFrontend() {
  // Authentication states
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [adminEmail, setAdminEmail] = useState("");
  const [loginError, setLoginError] = useState("");
  const [loginLoading, setLoginLoading] = useState(false);

  // Chat states
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Welcome Admin! How can I help you manage users today? (Add, Update, or Delete)",
    },
  ]);
  const [input, setInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  // Auto scroll to latest message
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Handle Admin Auth/Login
  const handleLogin = async (e) => {
    e.preventDefault();
    if (!adminEmail.trim()) return;

    setLoginLoading(true);
    setLoginError("");

    try {
      const response = await fetch("http://localhost:8000/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: adminEmail.trim() }),
      });

      const data = await response.json();

      if (response.ok && data.success) {
        setIsLoggedIn(true);
        // Add personalized greeting from backend response
        setMessages([
          {
            role: "assistant",
            text: `👋 ${data.message} How can I help you manage database users today?`,
          },
        ]);
      } else {
        setLoginError(
          data.detail || "Access denied. Admin email not verified.",
        );
      }
    } catch (error) {
      setLoginError(
        "❌ Cannot connect to FastAPI server. Ensure backend is running.",
      );
    } finally {
      setLoginLoading(false);
    }
  };

  // Handle Chatbot Command Pipeline
  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage = input.trim();
    setInput("");

    setMessages((prev) => [...prev, { role: "user", text: userMessage }]);
    setChatLoading(true);

    try {
      const response = await fetch("http://localhost:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMessage }),
      });

      const data = await response.json();

      if (response.ok && data.status === "success") {
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            text: data.message,
            status: "success",
            meta: data.data,
          },
        ]);
      } else {
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            text: `❌ Error: ${data.detail || "Failed to execute."}`,
            status: "error",
          },
        ]);
      }
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: "❌ Connection lost with the backend server.",
          status: "error",
        },
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  // -----------------------------------------------------------------
  // 🚪 CONDITION 1: SHOW LOGIN SCREEN IF NOT AUTHENTICATED
  // -----------------------------------------------------------------
  if (!isLoggedIn) {
    return (
      <div className="flex h-screen items-center justify-center bg-gray-900 px-4 text-gray-100">
        <div className="w-full max-w-md rounded-2xl border border-gray-800 bg-gray-800/50 p-8 shadow-2xl backdrop-blur-xl">
          <div className="text-center">
            <span className="text-4xl">🔐</span>
            <h2 className="mt-4 text-2xl font-bold tracking-tight text-emerald-400">
              Admin Verification
            </h2>
            <p className="mt-2 text-sm text-gray-400">
              Enter your email to auto-login to the system
            </p>
          </div>

          <form onSubmit={handleLogin} className="mt-8 space-y-4">
            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-gray-400">
                Admin Email Address
              </label>
              <input
                type="email"
                required
                value={adminEmail}
                onChange={(e) => setAdminEmail(e.target.value)}
                placeholder="admin@company.com"
                className="mt-2 w-full rounded-xl border border-gray-700 bg-gray-900 px-4 py-3 text-sm text-gray-100 placeholder-gray-600 focus:border-emerald-500 focus:outline-none transition"
              />
            </div>

            {loginError && (
              <p className="rounded-lg bg-red-950/40 border border-red-900/50 p-3 text-xs text-red-400 font-medium">
                {loginError}
              </p>
            )}

            <button
              type="submit"
              disabled={loginLoading}
              className="w-full rounded-xl bg-emerald-600 py-3 text-sm font-semibold text-white transition hover:bg-emerald-500 active:scale-[0.98] disabled:opacity-50"
            >
              {loginLoading
                ? "Verifying Identity..."
                : "Verify & Access Chatbot"}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // -----------------------------------------------------------------
  // 🤖 CONDITION 2: SHOW MAIN CHAT INTERFACE IF LOGGED IN
  // -----------------------------------------------------------------
  return (
    <div className="flex flex-col h-screen bg-gray-900 text-gray-100 font-sans">
      {/* Header */}
      <header className="bg-gray-800 p-4 shadow-md border-b border-gray-700">
        <div className="max-w-4xl mx-auto flex items-center justify-between">
          <h1 className="text-xl font-bold text-emerald-400 flex items-center gap-2">
            <span>🤖</span> Admin Chatbot System
          </h1>
          <button
            onClick={() => {
              setIsLoggedIn(false);
              setAdminEmail("");
            }}
            className="text-xs bg-red-950/40 text-red-400 hover:bg-red-900/40 px-3 py-1.5 rounded-xl border border-red-900/30 transition active:scale-95"
          >
            Logout 🚪
          </button>
        </div>
      </header>

      {/* Chat Area */}
      <main className="flex-1 overflow-y-auto p-4 md:p-6 max-w-4xl w-full mx-auto space-y-4">
        {messages.map((msg, index) => (
          <div
            key={index}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] rounded-2xl p-4 shadow-sm ${
                msg.role === "user"
                  ? "bg-emerald-600 text-white rounded-br-none"
                  : msg.status === "error"
                    ? "bg-red-950/40 border border-red-900/50 text-red-300 rounded-bl-none"
                    : "bg-gray-800 text-gray-200 border border-gray-700 rounded-bl-none"
              }`}
            >
              <p className="text-sm leading-relaxed whitespace-pre-wrap">
                {msg.text}
              </p>

              {msg.meta && Object.keys(msg.meta).length > 0 && (
                <div className="mt-3 text-xs bg-gray-900/50 p-2 rounded border border-gray-700 text-emerald-400 font-mono overflow-x-auto">
                  <pre>{JSON.stringify(msg.meta, null, 2)}</pre>
                </div>
              )}
            </div>
          </div>
        ))}
        {chatLoading && (
          <div className="flex justify-start">
            <div className="bg-gray-800 text-emerald-400 border border-gray-700 rounded-2xl p-4 rounded-bl-none text-sm flex items-center gap-2">
              <span className="w-2 h-2 bg-emerald-400 rounded-full animate-ping"></span>
              Executing dynamic administrative payload...
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </main>

      {/* Input Footer */}
      <footer className="bg-gray-800 p-4 border-t border-gray-700 shadow-xl">
        <form
          onSubmit={handleSendMessage}
          className="max-w-4xl mx-auto flex gap-3"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type an admin command (e.g., 'add user John, john@gmail.com, +92332')"
            disabled={chatLoading}
            className="flex-1 bg-gray-900 border border-gray-700 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-emerald-500 text-gray-100 placeholder-gray-500 transition disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={chatLoading}
            className="bg-emerald-600 hover:bg-emerald-500 text-white font-medium px-6 py-3 rounded-xl text-sm transition shadow-lg active:scale-95 disabled:opacity-50"
          >
            Send
          </button>
        </form>
      </footer>
    </div>
  );
}
