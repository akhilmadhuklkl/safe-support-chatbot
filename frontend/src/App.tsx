import { useEffect, useMemo, useState } from 'react'
import { Bot, CheckCircle2, CircleHelp, ExternalLink, MessageCircle, Send, ShieldCheck, Sparkles, UserRound } from 'lucide-react'
import { getHealth, sendFeedback, sendMessage } from './api'
import type { ChatResponse } from './types'

type Message = { role: 'user' | 'assistant'; text: string; response?: ChatResponse }
const prompts = ['How do I reset my password?', 'How do I cancel my subscription?', 'Can I get a refund?']

export default function App() {
  const conversationId = useMemo(() => crypto.randomUUID(), [])
  const [messages, setMessages] = useState<Message[]>([{ role: 'assistant', text: 'Hi! I’m your support copilot. Ask about accounts, billing, refunds, or subscriptions.', response: undefined }])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingStage, setLoadingStage] = useState(0)
  const [online, setOnline] = useState(false)

  useEffect(() => { getHealth().then(setOnline) }, [])

  async function submit(value = input) {
    const message = value.trim(); if (!message || loading) return
    setMessages(current => [...current, { role: 'user', text: message }]); setInput(''); setLoading(true); setLoadingStage(0)
    try {
      const responsePromise = sendMessage(message, conversationId)
      const minimumAnalysisTime = new Promise(resolve => window.setTimeout(resolve, 1800))
      const response = await Promise.all([responsePromise, minimumAnalysisTime]).then(([result]) => result)
      setMessages(current => [...current, { role: 'assistant', text: response.answer, response }])
    } catch { setMessages(current => [...current, { role: 'assistant', text: 'I could not reach the support service. Please check that the backend is running.' }]) }
    finally { setLoading(false); setLoadingStage(0) }
  }

  useEffect(() => {
    if (!loading) return
    const timer = window.setInterval(() => setLoadingStage(stage => (stage + 1) % 3), 600)
    return () => window.clearInterval(timer)
  }, [loading])

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Sparkles size={18} /></div><span>Safe Support</span></div>
      <div className="sidebar-card"><ShieldCheck size={18} /><div><strong>Guardrails active</strong><small>Source-grounded answers only</small></div></div>
      <div className="side-section"><span>CAPABILITIES</span><p><CheckCircle2 size={15} /> Verified knowledge</p><p><CheckCircle2 size={15} /> Privacy-aware memory</p><p><CheckCircle2 size={15} /> Human escalation</p></div>
      <div className="sidebar-footer"><span className={`dot ${online ? 'online' : ''}`} /> {online ? 'Backend connected' : 'Backend offline'}</div>
    </aside>
    <main className="workspace">
      <header className="topbar"><div><p className="kicker">CUSTOMER SUPPORT / AI ASSISTANT</p><h1>How can we help?</h1></div><div className="top-status"><span className={`dot ${online ? 'online' : ''}`} /> {online ? 'Live' : 'Offline'}</div></header>
      <section className="chat-panel">
        <div className="conversation-head"><div><strong>Support conversation</strong><small>Answers are backed by approved help articles</small></div><MessageCircle size={19} /></div>
        <div className="messages">{messages.map((message, index) => <MessageBubble key={index} message={message} />)}{loading && <div className="message-row"><div className="avatar ai"><Bot size={17} /></div><div className="bubble typing"><div className="typing-dots"><i /><i /><i /></div><span className="loading-label">{['Analyzing your question', 'Searching approved knowledge', 'Preparing the best answer'][loadingStage]}<b>...</b></span></div></div>}</div>
        <div className="composer-area"><div className="prompt-row">{prompts.map(prompt => <button key={prompt} onClick={() => submit(prompt)} disabled={loading}><CircleHelp size={14} />{prompt}</button>)}</div><form onSubmit={event => { event.preventDefault(); submit() }} className="composer"><input value={input} onChange={event => setInput(event.target.value)} placeholder="Describe your support question..." disabled={loading} /><button aria-label="Send message" disabled={loading || !input.trim()}><Send size={18} /></button></form><small className="composer-note"><ShieldCheck size={13} /> Your conversation is handled with privacy-aware guardrails.</small></div>
      </section>
    </main>
  </div>
}

function MessageBubble({ message }: { message: Message }) {
  const response = message.response
  return <div className={`message-row ${message.role === 'user' ? 'user-row' : ''}`}><div className={`avatar ${message.role === 'user' ? 'user' : 'ai'}`}>{message.role === 'user' ? <UserRound size={17} /> : <Bot size={17} />}</div><div className={`bubble ${response?.should_handoff ? 'handoff' : ''}`}><div className="bubble-text">{message.text}</div>{response && <div className="response-meta"><span className={response.should_handoff ? 'warn' : ''}>{response.should_handoff ? `Handoff · ${response.handoff_reason}` : `Confidence · ${Math.round(response.confidence * 100)}%`}</span>{response.sources.map(source => source.url ? <a key={source.title} href={source.url} target="_blank" rel="noreferrer">{source.title}<ExternalLink size={12} /></a> : <span key={source.title}>{source.title}</span>)}<span className="feedback"><button onClick={() => sendFeedback(response.request_id ?? '', 1)} aria-label="Helpful">Helpful</button><button onClick={() => sendFeedback(response.request_id ?? '', -1)} aria-label="Not helpful">Not helpful</button></span></div>}</div></div>
}
