'use client'

import { useEffect, useState } from 'react'
import { MessageSquarePlus, ShieldCheck } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { BackendHealth } from '@/lib/mindmate-api'
import { ChatView } from './chat-view'
import { GroundingView } from './grounding-view'
import { MoodTracker } from './mood-tracker'
import { DesktopSidebar, MobileNavigation, type MindMateView } from './navigation'
import { ResourcesView } from './resources-view'

const viewCopy: Record<MindMateView, { title: string; subtitle: string }> = {
  chat: { title: 'Your safe space to talk.', subtitle: 'A little support, one conversation at a time.' },
  grounding: { title: 'Make a little room to reset.', subtitle: 'Simple grounding exercises, at your pace.' },
  moods: { title: 'Check in with yourself.', subtitle: 'A gentle way to notice how your week has felt.' },
  resources: { title: 'Support, when you need it.', subtitle: 'Explore a next step that feels right for you.' },
}

export function MindMateApp() {
  const [activeView, setActiveView] = useState<MindMateView>('chat')
  const [conversationKey, setConversationKey] = useState(0)
  const [backendStatus, setBackendStatus] = useState<'checking' | 'connected' | 'offline'>('checking')
  const [providerLabel, setProviderLabel] = useState('Guardrails')
  const copy = viewCopy[activeView]

  useEffect(() => {
    let active = true
    let timer: ReturnType<typeof setTimeout> | undefined

    async function checkHealth() {
      try {
        const res = await fetch('/api/health', {
          cache: 'no-store',
          signal: AbortSignal.timeout(5_000),
        })
        if (!res.ok) throw new Error('offline')
        const data = (await res.json()) as BackendHealth
        if (!active) return
        setBackendStatus('connected')
        const provider =
          data.llm_configured && data.llm_provider !== 'guided'
            ? `${data.llm_provider} + guardrails`
            : 'guided + guardrails'
        setProviderLabel(provider)
      } catch {
        if (!active) return
        setBackendStatus('offline')
        timer = setTimeout(() => {
          if (active) void checkHealth()
        }, 8_000)
      }
    }

    void checkHealth()
    return () => {
      active = false
      if (timer) clearTimeout(timer)
    }
  }, [])

  function startNewConversation() {
    setConversationKey((key) => key + 1)
  }

  return (
    <div className="app-shell">
      <DesktopSidebar activeView={activeView} onNavigate={setActiveView} />
      <div className="main-column">
        <header className="topbar">
          <MobileNavigation activeView={activeView} onNavigate={setActiveView} />
          <div className="topbar-copy"><h1>{copy.title}</h1><p>{copy.subtitle}</p></div>
          <div className="topbar-actions">
            {activeView === 'chat' && (
              <Button aria-label="Start a new conversation" className="new-conversation-button" onClick={startNewConversation} size="sm" variant="outline">
                <MessageSquarePlus aria-hidden="true" data-icon="inline-start" />
                <span>New chat</span>
              </Button>
            )}
            <span className={`backend-status-pill is-${backendStatus}`} title="Python FastAPI Backend Status">
              <i aria-hidden="true" />
              <span>{backendStatus === 'connected' ? providerLabel : backendStatus === 'offline' ? 'FastAPI offline' : 'Connecting...'}</span>
            </span>
            <span className="privacy-indicator"><ShieldCheck aria-hidden="true" size={15} /><span>Design by Shubh</span></span>
          </div>
        </header>
        <main className="app-content" id="main-content">
          {activeView === 'chat' && <ChatView key={conversationKey} onNavigate={setActiveView} />}
          {activeView === 'grounding' && <GroundingView />}
          {activeView === 'moods' && <MoodTracker />}
          {activeView === 'resources' && <ResourcesView />}
        </main>
      </div>
    </div>
  )
}
