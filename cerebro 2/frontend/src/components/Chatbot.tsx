"use client";
import React, { useState, useRef } from "react";

type Agent = "ANXIETY" | "ANGER" | "SADNESS" | "JOY" | "LOGIC";
interface ChatMessage {
  role: "user" | "agent";
  text: string;
  agent?: Agent;
}

const AGENT_META: Record<Agent, { color: string; img: string }> = {
  ANXIETY: { color: "purple", img: "/assets/images/fear.png" },
  ANGER: { color: "red", img: "/assets/images/anger.png" },
  SADNESS: { color: "blue", img: "/assets/images/sadness.png" },
  JOY: { color: "yellow", img: "/assets/images/joyicon.png" },
  LOGIC: { color: "cyan", img: "/assets/images/logicicon.png" },
};
async function playAgentSpeech(agent: Agent, text: string, audioRef: React.MutableRefObject<HTMLAudioElement | null>) {
  const res = await fetch("/api/tts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, agent }),
  });
  if (!res.ok) return;
  const blob = await res.blob();
  if (audioRef.current) audioRef.current.pause();
  const audio = new Audio(URL.createObjectURL(blob));
  audioRef.current = audio;
  await audio.play();
}

const Chatbot = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const sendMessage = async () => {
    if (!input.trim()) return;
    setMessages((msgs) => [...msgs, { role: "user", text: input }]);
    setLoading(true);
    setInput("");
    // Call backend Gemini endpoint
    const res = await fetch("/api/chatbot", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: input })
    });
    const data = await res.json();
    // Multi-agent replies
    if (data.replies && Array.isArray(data.replies)) {
      for (const reply of data.replies) {
        setMessages((msgs) => [...msgs, { role: "agent", agent: reply.agent, text: reply.text }]);
        // Play audio for each agent
        if (reply.agent && reply.text) {
          playAgentSpeech(reply.agent as Agent, reply.text, audioRef).catch(() => undefined);
        }
      }
    }
    setLoading(false);
  };

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col items-end">
      {!open && (
        <button
          className="rounded-full shadow-lg bg-white border-2 border-purple-400 p-3 hover:bg-purple-100 transition"
          style={{ width: 60, height: 60 }}
          aria-label="Open chatbot"
          onClick={() => setOpen(true)}
        >
          <img src="/assets/images/joyicon.png" alt="Chatbot" className="w-10 h-10" />
        </button>
      )}
      {open && (
        <div className="flex flex-col items-end">
          <div className="fixed inset-0 bg-black/30 z-40" onClick={() => setOpen(false)} />
          <div className="relative z-50">
            <div className="w-80 bg-white/90 rounded-2xl shadow-2xl border-2 border-purple-300 p-4 mb-2 flex flex-col max-h-[60vh] overflow-y-auto">
              {messages.map((msg, i) =>
                msg.role === "user" ? (
                  <div key={i} className="flex justify-end mb-2">
                    <div className="bg-purple-100 text-purple-900 px-4 py-2 rounded-2xl max-w-[70%] shadow">{msg.text}</div>
                  </div>
                ) : (
                  <div key={i} className="flex items-start gap-2 mb-2">
                    <img src={msg.agent ? AGENT_META[msg.agent].img : ""} alt={msg.agent} className="w-10 h-10 rounded-full border-2" style={{ borderColor: msg.agent ? AGENT_META[msg.agent].color : undefined }} />
                    <div className="bg-white px-4 py-2 rounded-2xl shadow border-2" style={{ borderColor: msg.agent ? AGENT_META[msg.agent].color : undefined, color: msg.agent ? AGENT_META[msg.agent].color : undefined }}>
                      <div className="font-bold text-xs mb-1 uppercase">{msg.agent}</div>
                      {msg.text}
                    </div>
                  </div>
                )
              )}
              {loading && <div className="text-gray-400 text-sm">Thinking...</div>}
            </div>
            <div className="flex gap-2 w-80">
              <input
                className="flex-1 px-4 py-2 rounded-l-2xl border-2 border-purple-300 focus:outline-none"
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => e.key === "Enter" && sendMessage()}
                placeholder="Ask the agents..."
                disabled={loading}
              />
              <button
                className="px-4 py-2 bg-purple-600 text-white rounded-r-2xl font-bold shadow hover:bg-purple-700 transition"
                onClick={sendMessage}
                disabled={loading}
              >
                Send
              </button>
              <button
                className="ml-2 px-2 py-2 rounded-full bg-gray-200 hover:bg-gray-300 text-gray-700 font-bold border border-gray-400"
                aria-label="Close chatbot"
                onClick={() => setOpen(false)}
              >
                ×
              </button>
              <button
                className="ml-2 px-2 py-2 rounded-full bg-purple-200 hover:bg-purple-300 text-purple-700 font-bold border border-purple-400"
                aria-label="Clear chat"
                onClick={() => setMessages([])}
              >
                🗑
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Chatbot;
