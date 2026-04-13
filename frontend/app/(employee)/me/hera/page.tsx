"use client";

/**
 * Employee self-service HERA chat.
 * Scoped to the employee's own data — HERA enforces privacy guardrails.
 */

import { useState, useRef, useEffect } from "react";
import { Send, Bot, User } from "lucide-react";

interface Message {
  role: "hera" | "user";
  text: string;
  timestamp: Date;
}

const INITIAL: Message[] = [
  {
    role: "hera",
    text: "Hoi! Ik ben HERA, je persoonlijke HR-assistent. Ik kan je helpen met vragen over verlof, declaraties, beleid en meer. Wat kan ik voor je doen?",
    timestamp: new Date(),
  },
];

const QUICK = [
  "Hoeveel vakantiedagen heb ik nog?",
  "Hoe vraag ik verlof aan?",
  "Waar vind ik mijn salarisstrook?",
  "Wat is het beleid voor thuiswerken?",
  "Hoe meld ik me ziek?",
];

function mockResponse(q: string): string {
  const lower = q.toLowerCase();
  if (lower.includes("vakantie") || lower.includes("verlof") || lower.includes("dagen"))
    return "Je hebt nog **15 vakantiedagen** over in 2026. Je aanvraag van 14–18 april staat nog open. Wil je een nieuwe verlofaanvraag indienen?";
  if (lower.includes("salarisstrook") || lower.includes("salaris") || lower.includes("loon"))
    return "Je salarisstrook vind je onder **Mijn profiel → Salarisstroken**. Je laatste salarisstrook is van maart 2026. Voor vragen over correcties: payroll@bedrijf.nl.";
  if (lower.includes("thuiswerk") || lower.includes("thuis"))
    return "Je mag **maximaal 3 dagen per week** thuiswerken. Dinsdag is voor jouw team een vaste kantoordag. Bespreek afwijkingen met je leidinggevende.";
  if (lower.includes("ziek") || lower.includes("ziekmeld"))
    return "Meld je vóór **09:00** ziek via dit portaal én bij je leidinggevende. Geen doktersverklaring nodig voor de eerste 2 dagen. Bij langer dan 5 werkdagen neemt de arbodienst contact op.";
  if (lower.includes("declaratie") || lower.includes("kosten"))
    return "Ga naar **Declaraties** in het menu om een bon in te dienen. Bedragen onder € 75 keurt FELIX automatisch goed. Grotere bedragen gaan naar je manager.";
  return "Bedankt voor je vraag! Ik heb gezocht maar geen specifiek antwoord gevonden. Neem contact op met HR via **hr@bedrijf.nl** of gebruik de knop hieronder om een HR-ticket aan te maken.";
}

function renderBold(text: string) {
  return text.split(/(\*\*[^*]+\*\*)/).map((part, i) =>
    part.startsWith("**") && part.endsWith("**")
      ? <strong key={i}>{part.slice(2, -2)}</strong>
      : <span key={i}>{part}</span>
  );
}

export default function EmployeeHeraPage() {
  const [messages, setMessages] = useState<Message[]>(INITIAL);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  async function send(text: string) {
    if (!text.trim() || loading) return;
    setInput("");
    setLoading(true);
    setMessages(prev => [...prev, { role: "user", text: text.trim(), timestamp: new Date() }]);
    await new Promise(r => setTimeout(r, 700 + Math.random() * 500));
    setMessages(prev => [...prev, { role: "hera", text: mockResponse(text), timestamp: new Date() }]);
    setLoading(false);
  }

  return (
    <div style={{ maxWidth: 720, margin: "0 auto" }}>
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 20 }}>
        <div style={{
          width: 44, height: 44, borderRadius: 12, background: "#E81A6B",
          display: "flex", alignItems: "center", justifyContent: "center", fontSize: 13, fontWeight: 700,
        }}>HE</div>
        <div>
          <h1 style={{ fontSize: 20, fontFamily: "Syne, sans-serif" }}>HERA · HR Assistent</h1>
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <div style={{ width: 6, height: 6, borderRadius: "50%", background: "#1AE8A0" }} />
            <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>Online · antwoorden op basis van HR-beleid</p>
          </div>
        </div>
      </div>

      {/* Quick questions */}
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 16 }}>
        {QUICK.map(q => (
          <button
            key={q}
            onClick={() => send(q)}
            disabled={loading}
            style={{
              padding: "5px 12px", borderRadius: 20, fontSize: 11,
              background: "rgba(255,255,255,0.07)", border: "1px solid var(--border)",
              color: "var(--text-secondary)", cursor: "pointer",
            }}
          >{q}</button>
        ))}
      </div>

      {/* Messages */}
      <div className="hrm-card" style={{ minHeight: 380, maxHeight: "60vh", overflowY: "auto", padding: 20, display: "flex", flexDirection: "column", gap: 14 }}>
        {messages.map((msg, i) => (
          <div key={i} style={{ display: "flex", gap: 10, flexDirection: msg.role === "user" ? "row-reverse" : "row", alignItems: "flex-start" }}>
            <div style={{
              width: 28, height: 28, borderRadius: "50%", flexShrink: 0,
              background: msg.role === "hera" ? "#E81A6B" : "var(--orange)",
              display: "flex", alignItems: "center", justifyContent: "center",
            }}>
              {msg.role === "hera" ? <Bot size={13} /> : <User size={13} />}
            </div>
            <div style={{ maxWidth: "78%" }}>
              <div style={{
                background: msg.role === "user" ? "var(--orange)" : "rgba(255,255,255,0.08)",
                borderRadius: msg.role === "user" ? "14px 4px 14px 14px" : "4px 14px 14px 14px",
                padding: "9px 13px", fontSize: 13, lineHeight: 1.6,
              }}>
                {renderBold(msg.text)}
              </div>
              <p style={{ fontSize: 9, color: "var(--text-tertiary)", marginTop: 4 }}>
                {msg.timestamp.toLocaleTimeString("nl-NL", { hour: "2-digit", minute: "2-digit" })}
              </p>
            </div>
          </div>
        ))}

        {loading && (
          <div style={{ display: "flex", gap: 10 }}>
            <div style={{ width: 28, height: 28, borderRadius: "50%", background: "#E81A6B", display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Bot size={13} />
            </div>
            <div style={{ background: "rgba(255,255,255,0.08)", borderRadius: "4px 14px 14px 14px", padding: "10px 14px", display: "flex", gap: 4 }}>
              {[0, 1, 2].map(i => (
                <div key={i} style={{ width: 5, height: 5, borderRadius: "50%", background: "var(--text-secondary)", animation: `bounce 1.2s ${i * 0.2}s infinite` }} />
              ))}
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input */}
      <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
        <input
          className="hrm-input"
          placeholder="Stel een vraag…"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === "Enter" && !e.shiftKey && send(input)}
          disabled={loading}
          style={{ flex: 1 }}
        />
        <button
          onClick={() => send(input)}
          disabled={loading || !input.trim()}
          style={{
            width: 42, height: 42, borderRadius: "50%", border: "none",
            background: input.trim() && !loading ? "var(--orange)" : "rgba(255,255,255,0.1)",
            color: "#fff", cursor: input.trim() && !loading ? "pointer" : "default",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}
        >
          <Send size={16} />
        </button>
      </div>

      <p style={{ fontSize: 11, color: "var(--text-tertiary)", textAlign: "center", marginTop: 12 }}>
        HERA deelt nooit gegevens van collega&apos;s · gevoelige vragen worden doorgestuurd naar HR
      </p>

      <style>{`@keyframes bounce { 0%,80%,100%{transform:scale(.8);opacity:.5} 40%{transform:scale(1.2);opacity:1} }`}</style>
    </div>
  );
}
