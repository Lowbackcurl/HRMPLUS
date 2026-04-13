"use client";

import { useState, useRef, useEffect } from "react";
import { Send, Bot, User, RotateCcw } from "lucide-react";

interface Message {
  role: "hera" | "user";
  text: string;
  sources?: string[];
  timestamp: Date;
}

const INITIAL_MESSAGES: Message[] = [
  {
    role: "hera",
    text: "Goedemorgen! Ik ben HERA, je AI HR-assistent. Ik kan je helpen met vragen over beleid, verlof, declaraties en meer. Wat kan ik voor je doen?",
    timestamp: new Date(),
  },
];

const QUICK_QUESTIONS = [
  "Hoeveel vakantiedagen heb ik nog?",
  "Wat is het beleid voor thuiswerken?",
  "Hoe dien ik een declaratie in?",
  "Wanneer wordt mijn salarisstrook uitbetaald?",
  "Wat zijn de regels voor ziekteverlof?",
];

// Simulate HERA responses for the demo (replace with actual API call in prod)
function getHeraResponse(question: string): { text: string; sources: string[] } {
  const q = question.toLowerCase();

  if (q.includes("vakantiedagen") || q.includes("verlof") || q.includes("verlofbal")) {
    return {
      text: "Op basis van je dossier heb je nog **15 vakantiedagen** over in 2026. Je verlofbalans is opgebouwd uit 25 dagen per jaar. In februari zijn er 5 dagen gebruikt voor jouw vakantie en 5 dagen staan nog open (aanvraag van april). Wil je een verlofaanvraag indienen?",
      sources: ["Personeelshandboek §4 – Vakantiedagen"],
    };
  }
  if (q.includes("thuiswerk") || q.includes("remote") || q.includes("thuis")) {
    return {
      text: "Het thuiswerk beleid staat toe dat medewerkers **maximaal 3 dagen per week** thuis werken. Aan kantoor aanwezigheid: minstens 2 vaste kantoordagen per week, waarvan dinsdag voor de meeste teams verplicht is. Je leidinggevende kan hiervan afwijken. Heb je een specifieke vraag over jouw situatie?",
      sources: ["Beleid Hybride Werken 2026", "Personeelshandboek §7"],
    };
  }
  if (q.includes("declaratie") || q.includes("onkosten") || q.includes("kosten")) {
    return {
      text: "Declaraties kun je indienen via dit portaal onder **Declaraties → Nieuwe claim**. Upload de bon, kies de categorie en geef een omschrijving. FELIX controleert automatisch of de declaratie binnen het beleid valt. Bedragen onder € 75 worden doorgaans automatisch goedgekeurd. Grotere bedragen gaan naar jouw manager.",
      sources: ["Onkostenvergoeding beleid", "Personeelshandboek §9"],
    };
  }
  if (q.includes("salaris") || q.includes("loon") || q.includes("uitbetaald") || q.includes("payslip")) {
    return {
      text: "Salarissen worden uitbetaald op de **laatste werkdag van de maand**. Je salarisstrook ontvang je digitaal via dit portaal. Voor gedetailleerde vragen over jouw salaris of correcties: neem contact op met Payroll via payroll@bedrijf.nl. Ik escaleer complexe salarisvragen naar HR.",
      sources: ["Personeelshandboek §5 – Beloning"],
    };
  }
  if (q.includes("ziekte") || q.includes("ziek")) {
    return {
      text: "Bij ziekte meld je je **vóór 09:00** ziek bij je leidinggevende én in dit portaal. Voor de eerste 2 dagen is geen doktersverklaring nodig. Duurt je ziekte langer dan 5 werkdagen, dan neemt de arbodienst contact op. Ziekteverlof heeft geen invloed op je reguliere verlofbalans.",
      sources: ["Ziekteverzuimbeleid 2026", "Personeelshandboek §6"],
    };
  }

  return {
    text: "Bedankt voor je vraag. Ik heb gezocht in de HR kennisbank maar geen specifieke informatie gevonden die direct antwoord geeft. Ik raad je aan dit met HR te bespreken: **hr@bedrijf.nl** of gebruik de escalatieknop hieronder. Kan ik je ergens anders mee helpen?",
    sources: [],
  };
}

export default function HeraPage() {
  const [messages, setMessages] = useState<Message[]>(INITIAL_MESSAGES);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage(text: string) {
    if (!text.trim() || loading) return;
    setInput("");
    setLoading(true);

    const userMsg: Message = { role: "user", text: text.trim(), timestamp: new Date() };
    setMessages(prev => [...prev, userMsg]);

    // Simulate API latency
    await new Promise(r => setTimeout(r, 800 + Math.random() * 600));

    const { text: responseText, sources } = getHeraResponse(text);
    const heraMsg: Message = {
      role: "hera",
      text: responseText,
      sources,
      timestamp: new Date(),
    };
    setMessages(prev => [...prev, heraMsg]);
    setLoading(false);
  }

  function reset() {
    setMessages(INITIAL_MESSAGES);
    setInput("");
  }

  // Simple markdown bold parser
  function renderText(text: string) {
    const parts = text.split(/(\*\*[^*]+\*\*)/g);
    return parts.map((part, i) => {
      if (part.startsWith("**") && part.endsWith("**")) {
        return <strong key={i}>{part.slice(2, -2)}</strong>;
      }
      return <span key={i}>{part}</span>;
    });
  }

  return (
    <div style={{ display: "flex", gap: 20, height: "calc(100vh - 128px)" }}>
      {/* Chat panel */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column" }}>
        {/* Header */}
        <div className="hrm-card" style={{
          marginBottom: 12, display: "flex", alignItems: "center",
          justifyContent: "space-between", padding: "14px 20px",
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{
              width: 38, height: 38, borderRadius: 10,
              background: "#E81A6B", display: "flex",
              alignItems: "center", justifyContent: "center",
              fontSize: 12, fontWeight: 700,
            }}>HE</div>
            <div>
              <p style={{ fontSize: 14, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>HERA · HR Assistent</p>
              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <div style={{ width: 6, height: 6, borderRadius: "50%", background: "#1AE8A0" }} />
                <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>Online · Claude claude-sonnet-4-5</p>
              </div>
            </div>
          </div>
          <button
            onClick={reset}
            style={{
              display: "flex", alignItems: "center", gap: 6, padding: "6px 12px",
              background: "rgba(255,255,255,0.07)", border: "1px solid var(--border)",
              borderRadius: 20, cursor: "pointer", color: "var(--text-secondary)", fontSize: 12,
            }}
          >
            <RotateCcw size={12} /> Nieuw gesprek
          </button>
        </div>

        {/* Messages */}
        <div className="hrm-card" style={{
          flex: 1, overflowY: "auto", display: "flex", flexDirection: "column",
          gap: 14, padding: 20,
        }}>
          {messages.map((msg, i) => (
            <div key={i} style={{
              display: "flex", gap: 10,
              flexDirection: msg.role === "user" ? "row-reverse" : "row",
              alignItems: "flex-start",
            }}>
              <div style={{
                width: 30, height: 30, borderRadius: "50%", flexShrink: 0,
                background: msg.role === "hera" ? "#E81A6B" : "var(--orange)",
                display: "flex", alignItems: "center", justifyContent: "center",
              }}>
                {msg.role === "hera" ? <Bot size={14} /> : <User size={14} />}
              </div>
              <div style={{ maxWidth: "75%" }}>
                <div style={{
                  background: msg.role === "user" ? "var(--orange)" : "rgba(255,255,255,0.08)",
                  borderRadius: msg.role === "user" ? "14px 4px 14px 14px" : "4px 14px 14px 14px",
                  padding: "10px 14px", fontSize: 13, lineHeight: 1.6,
                }}>
                  {renderText(msg.text)}
                </div>
                {msg.sources && msg.sources.length > 0 && (
                  <div style={{ display: "flex", gap: 6, marginTop: 6, flexWrap: "wrap" }}>
                    {msg.sources.map(src => (
                      <span key={src} style={{
                        fontSize: 9, background: "rgba(107,26,232,0.15)", color: "#9B6FE8",
                        padding: "2px 8px", borderRadius: 20,
                      }}>📄 {src}</span>
                    ))}
                  </div>
                )}
                <p style={{ fontSize: 9, color: "var(--text-tertiary)", marginTop: 4 }}>
                  {msg.timestamp.toLocaleTimeString("nl-NL", { hour: "2-digit", minute: "2-digit" })}
                </p>
              </div>
            </div>
          ))}

          {loading && (
            <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
              <div style={{
                width: 30, height: 30, borderRadius: "50%", background: "#E81A6B",
                display: "flex", alignItems: "center", justifyContent: "center",
              }}>
                <Bot size={14} />
              </div>
              <div style={{
                background: "rgba(255,255,255,0.08)", borderRadius: "4px 14px 14px 14px",
                padding: "12px 16px", display: "flex", gap: 4, alignItems: "center",
              }}>
                {[0, 1, 2].map(i => (
                  <div key={i} style={{
                    width: 6, height: 6, borderRadius: "50%",
                    background: "var(--text-secondary)",
                    animation: `bounce 1.2s ${i * 0.2}s infinite`,
                  }} />
                ))}
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
          <input
            className="hrm-input"
            placeholder="Stel een vraag aan HERA…"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === "Enter" && !e.shiftKey && sendMessage(input)}
            disabled={loading}
            style={{ flex: 1 }}
          />
          <button
            onClick={() => sendMessage(input)}
            disabled={loading || !input.trim()}
            style={{
              width: 42, height: 42, borderRadius: "50%", border: "none",
              background: input.trim() && !loading ? "var(--orange)" : "rgba(255,255,255,0.1)",
              color: "#fff", cursor: input.trim() && !loading ? "pointer" : "default",
              display: "flex", alignItems: "center", justifyContent: "center",
              transition: "background 0.15s",
            }}
          >
            <Send size={16} />
          </button>
        </div>
      </div>

      {/* Sidebar: quick questions + privacy note */}
      <div style={{ width: 220, display: "flex", flexDirection: "column", gap: 12 }}>
        <div className="hrm-card">
          <p style={{ fontSize: 11, fontWeight: 600, marginBottom: 10, textTransform: "uppercase", letterSpacing: 1 }}>
            Snelle vragen
          </p>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {QUICK_QUESTIONS.map(q => (
              <button
                key={q}
                onClick={() => sendMessage(q)}
                disabled={loading}
                style={{
                  textAlign: "left", padding: "8px 10px", borderRadius: 8, fontSize: 11,
                  background: "rgba(255,255,255,0.05)", border: "1px solid var(--border)",
                  color: "var(--text-secondary)", cursor: "pointer", lineHeight: 1.4,
                  transition: "all 0.15s",
                }}
                onMouseEnter={e => {
                  (e.currentTarget as HTMLButtonElement).style.background = "rgba(255,255,255,0.1)";
                  (e.currentTarget as HTMLButtonElement).style.color = "#fff";
                }}
                onMouseLeave={e => {
                  (e.currentTarget as HTMLButtonElement).style.background = "rgba(255,255,255,0.05)";
                  (e.currentTarget as HTMLButtonElement).style.color = "var(--text-secondary)";
                }}
              >
                {q}
              </button>
            ))}
          </div>
        </div>

        <div className="hrm-card" style={{ fontSize: 11, color: "var(--text-secondary)", lineHeight: 1.6 }}>
          <p style={{ fontWeight: 600, marginBottom: 6, color: "var(--text-primary)" }}>
            🔒 Privacy
          </p>
          <p>HERA deelt nooit persoonlijke data van collega&apos;s. Gevoelige vragen worden doorgestuurd naar HR.</p>
        </div>

        <div className="hrm-card">
          <p style={{ fontSize: 11, fontWeight: 600, marginBottom: 8 }}>Escaleer naar HR</p>
          <p style={{ fontSize: 11, color: "var(--text-secondary)", lineHeight: 1.5, marginBottom: 10 }}>
            Klacht, conflict of juridische kwestie?
          </p>
          <button className="btn-ghost" style={{ width: "100%", fontSize: 12, textAlign: "center" }}>
            Maak HR ticket
          </button>
        </div>
      </div>

      <style>{`
        @keyframes bounce {
          0%, 80%, 100% { transform: scale(0.8); opacity: 0.5; }
          40% { transform: scale(1.2); opacity: 1; }
        }
      `}</style>
    </div>
  );
}
