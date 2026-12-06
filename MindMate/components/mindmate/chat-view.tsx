'use client'

import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  HeartHandshake,
  Leaf,
  LoaderCircle,
  MessageCircleHeart,
  Phone,
  Send,
  ShieldCheck,
  Sparkles,
  Wind,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from '@/components/ui/empty'
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupTextarea,
} from '@/components/ui/input-group'
import type { MindMateView } from './navigation'

type SafetyResource = {
  name: string
  detail: string
  contact: string
  href?: string | null
}

type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  createdAt: string
  safetyLevel?: 'standard' | 'urgent-support' | 'clinical-boundary'
  source?: 'ai' | 'guided' | 'safety'
  provider?: string | null
  resources?: SafetyResource[]
}

type ChatViewProps = { onNavigate: (view: MindMateView) => void }

const suggestions = [
  { label: "I'm feeling stressed", icon: Wind },
  { label: 'I need someone to listen', icon: HeartHandshake },
  { label: 'Help me relax', icon: Leaf },
  { label: 'I want to understand my emotions', icon: Sparkles },
]

const topicPrompts = [
  { title: 'Mental wellbeing', detail: 'Check in with how you feel', prompt: 'I would like to talk about how I have been feeling.', icon: HeartHandshake },
  { title: 'Stress & study', detail: 'Pressure, deadlines, or exams', prompt: 'I have been feeling stressed about studying and deadlines.', icon: BookOpen },
  { title: 'Sleep & rest', detail: 'Make room for a calmer evening', prompt: 'I would like to talk about sleep and rest.', icon: Sparkles },
  { title: 'Support a friend', detail: 'Listen without needing to fix it', prompt: 'I am worried about a friend and want to support them.', icon: HeartHandshake },
  { title: 'Grounding', detail: 'Return attention to this moment', prompt: 'Can you help me try a gentle grounding exercise?', icon: Wind },
]

function TopicsRail({ onChoose }: { onChoose: (prompt: string) => void }) {
  return (
    <aside className="topics-rail" aria-label="Conversation topics">
      <div className="topics-rail-heading"><span className="topics-rail-mark"><MessageCircleHeart aria-hidden="true" size={17} /></span><div><h2>Topics</h2><p>Choose what feels close.</p></div></div>
      <span className="topic-group-label">START WITH THIS</span>
      <nav className="topic-list" aria-label="Suggested topics">
        {topicPrompts.map(({ title, detail, prompt, icon: Icon }) => (
          <button className="topic-item" key={title} onClick={() => onChoose(prompt)} type="button">
            <span className="topic-item-icon"><Icon aria-hidden="true" size={16} /></span>
            <span className="topic-item-copy"><strong>{title}</strong><small>{detail}</small></span>
            <ArrowUpRight aria-hidden="true" className="topic-item-arrow" size={14} />
          </button>
        ))}
      </nav>
      <div className="topic-privacy-note"><ShieldCheck aria-hidden="true" size={15} /><span>Nothing is shared until you send a message.</span></div>
    </aside>
  )
}

function formatTime(value: string) {
  return new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' }).format(new Date(value))
}

function MessageRow({ message }: { message: ChatMessage }) {
  const isAssistant = message.role === 'assistant'
  const isSafetyOverride =
    message.source === 'safety' ||
    message.safetyLevel === 'urgent-support' ||
    message.safetyLevel === 'clinical-boundary'

  return (
    <article className={`message-row ${isAssistant ? 'assistant-message' : 'user-message'}`}>
      {isAssistant && <span className="assistant-avatar"><MessageCircleHeart aria-hidden="true" size={17} /></span>}
      <div className="message-stack">
        <div className={`message-bubble ${isSafetyOverride ? 'is-safety-bubble' : ''}`}>
          {isSafetyOverride ? (
            <span className="message-safety-label">
              <ShieldCheck size={13} aria-hidden="true" />
              {message.safetyLevel === 'urgent-support' ? 'Urgent safety support' : 'Clinical boundary'}
            </span>
          ) : isAssistant && message.source ? (
            <span className={`message-source-tag ${message.source === 'ai' ? 'is-ai' : 'is-guided'}`}>
              {message.source === 'ai'
                ? `AI response${message.provider ? ` · ${message.provider}` : ''}`
                : 'Guided support'}
            </span>
          ) : null}
          <p>{message.content}</p>
          {isSafetyOverride && message.resources && message.resources.length > 0 && (
            <div className="message-resources" aria-label="Support helplines">
              {message.resources.map((resource) =>
                resource.href ? (
                  <a className="message-resource-chip" href={resource.href} key={`${resource.name}-${resource.contact}`}>
                    <Phone aria-hidden="true" size={12} />
                    <span>{resource.name}: <strong>{resource.contact}</strong></span>
                  </a>
                ) : (
                  <span className="message-resource-chip" key={`${resource.name}-${resource.contact}`}>
                    <span>{resource.name}: <strong>{resource.contact}</strong></span>
                  </span>
                ),
              )}
            </div>
          )}
        </div>
        <time className="message-time" dateTime={message.createdAt}>{formatTime(message.createdAt)}</time>
      </div>
    </article>
  )
}

export function ChatView({ onNavigate }: ChatViewProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [retryMessages, setRetryMessages] = useState<ChatMessage[] | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, isLoading])

  async function requestReply(conversation: ChatMessage[]) {
    setIsLoading(true)
    setError('')

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          messages: conversation.slice(-10).map(({ role, content }) => ({ role, content })),
        }),
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) {
        throw new Error(data?.error || data?.detail || 'The support service is unavailable. Please try again later.')
      }
      if (typeof data?.reply !== 'string' || !data.reply.trim()) {
        throw new Error('The support service returned an invalid response.')
      }

      setMessages([...conversation, {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: data.reply,
        createdAt: new Date().toISOString(),
        safetyLevel: data.safety ?? 'standard',
        source: data.source ?? 'guided',
        provider: data.provider ?? null,
        resources: Array.isArray(data.resources) ? data.resources : [],
      }])
      setRetryMessages(null)
    } catch (requestError) {
      setRetryMessages(conversation)
      setError(requestError instanceof Error ? requestError.message : 'The support service is unavailable.')
    } finally {
      setIsLoading(false)
    }
  }

  async function sendMessage(value = input) {
    const content = value.trim()
    if (!content || isLoading) return

    const nextMessages: ChatMessage[] = [...messages, {
      id: crypto.randomUUID(),
      role: 'user',
      content,
      createdAt: new Date().toISOString(),
    }]
    setMessages(nextMessages)
    setInput('')
    await requestReply(nextMessages)
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void sendMessage()
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing && event.keyCode !== 229) {
      event.preventDefault()
      void sendMessage()
    }
  }

  return (
    <div className="chat-layout">
      <TopicsRail onChoose={(prompt) => void sendMessage(prompt)} />
      <section className="chat-primary" aria-label="Supportive conversation">
        <div className="conversation-scroll" aria-live="polite" aria-relevant="additions text">
          {messages.length === 0 ? (
            <Empty className="chat-empty">
              <EmptyHeader>
                <EmptyMedia className="empty-message-icon" variant="icon"><MessageCircleHeart aria-hidden="true" /></EmptyMedia>
                <EmptyTitle>Welcome to your supportive space.</EmptyTitle>
                <EmptyDescription>Share as much or as little as you like. Choose a prompt to start, or write in your own words.</EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <div className="suggestion-grid" aria-label="Conversation suggestions">
                  {suggestions.map(({ label, icon: Icon }) => (
                    <button className="suggestion-card" key={label} onClick={() => void sendMessage(label)} type="button">
                      <span className="suggestion-icon"><Icon aria-hidden="true" size={17} /></span>
                      <span>{label}</span>
                      <ArrowUpRight aria-hidden="true" className="suggestion-arrow" size={15} />
                    </button>
                  ))}
                </div>
              </EmptyContent>
            </Empty>
          ) : (
            <div className="message-list" role="log" aria-label="Conversation messages">
              {messages.map((message) => <MessageRow key={message.id} message={message} />)}
              {isLoading && (
                <div className="message-row assistant-message">
                  <span className="assistant-avatar"><MessageCircleHeart aria-hidden="true" size={17} /></span>
                  <div className="message-stack"><div aria-label="Waiting for the support service" className="message-bubble typing-indicator"><i /><i /><i /></div></div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {error && (
          <div className="chat-error" role="alert">
            <div><strong>We couldn&apos;t reach your support service.</strong><p>{error}</p></div>
            {retryMessages && <Button onClick={() => void requestReply(retryMessages)} size="sm" variant="outline">Retry</Button>}
          </div>
        )}

        <div className="composer-dock">
          <form className="composer-form" onSubmit={handleSubmit}>
            <label className="sr-only" htmlFor="chat-message">Share what&apos;s on your mind</label>
            <InputGroup className="message-composer">
              <InputGroupTextarea
                id="chat-message"
                maxLength={1200}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Share what's on your mind..."
                rows={1}
                value={input}
              />
              <InputGroupAddon align="inline-end">
                <InputGroupButton aria-label="Send message" className="composer-send" disabled={!input.trim() || isLoading} size="icon-sm" type="submit" variant="default">
                  {isLoading ? <LoaderCircle aria-hidden="true" className="spin" /> : <Send aria-hidden="true" />}
                </InputGroupButton>
              </InputGroupAddon>
            </InputGroup>
          </form>
          <div className="composer-meta"><span>Non-clinical support with rule-based guardrails, not a substitute for professional care.</span><span>{input.length}/1200</span></div>
        </div>
      </section>

      <aside className="chat-aside" aria-label="Wellbeing information">
        <div className="aside-heading"><span>HERE FOR YOU</span><Sparkles aria-hidden="true" size={15} /></div>
        <section className="aside-card grounding-card">
          <div className="aside-card-icon"><Wind aria-hidden="true" size={18} /></div>
          <span className="aside-eyebrow">A MOMENT TO RESET</span>
          <h2>Come back to this moment.</h2>
          <p>Notice a few things around you, one sense at a time. No need to rush.</p>
          <button className="text-action" onClick={() => onNavigate('grounding')} type="button">Explore grounding <ArrowRight aria-hidden="true" size={15} /></button>
        </section>
        <section className="aside-card resources-card">
          <div className="aside-card-icon"><BookOpen aria-hidden="true" size={18} /></div>
          <span className="aside-eyebrow">SUPPORT, AT YOUR PACE</span>
          <h2>Small steps still count.</h2>
          <p>Reach out to someone you trust, or explore options for professional support.</p>
          <button className="text-action" onClick={() => onNavigate('resources')} type="button">View resources <ArrowRight aria-hidden="true" size={15} /></button>
        </section>
        <div className="emergency-card">
          <ShieldCheck aria-hidden="true" size={18} />
          <div><strong>Need urgent help?</strong><p>If someone is in immediate danger, call local emergency services. India: 112 · Tele-MANAS: 14416.</p></div>
        </div>
        <p className="aside-disclaimer">MindMate offers non-clinical support. It isn&apos;t a therapist, diagnostic tool, or emergency service.</p>
      </aside>
    </div>
  )
}
