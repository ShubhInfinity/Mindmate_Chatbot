'use client'

import { useState } from 'react'
import {
  BookOpen,
  ChartColumnIncreasing,
  HeartHandshake,
  Leaf,
  MessageCircleHeart,
  Menu,
  ShieldCheck,
  Wind,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from '@/components/ui/sheet'

export type MindMateView = 'chat' | 'grounding' | 'moods' | 'resources'

const navigationItems = [
  { id: 'chat', label: 'Supportive Chat', icon: MessageCircleHeart },
  { id: 'grounding', label: 'Grounding Exercises', icon: Wind },
  { id: 'moods', label: 'Mood Tracker', icon: ChartColumnIncreasing },
  { id: 'resources', label: 'Helpful Resources', icon: BookOpen },
] as const

type NavigationProps = {
  activeView: MindMateView
  onNavigate: (view: MindMateView) => void
}

function NavigationLinks({ activeView, onNavigate }: NavigationProps) {
  return (
    <nav className="side-nav" aria-label="Main navigation">
      <span className="side-nav-label">YOUR SPACE</span>
      {navigationItems.map(({ id, label, icon: Icon }) => (
        <button
          aria-current={activeView === id ? 'page' : undefined}
          className={`nav-item ${activeView === id ? 'is-active' : ''}`}
          key={id}
          onClick={() => onNavigate(id)}
          type="button"
        >
          <Icon aria-hidden="true" size={18} strokeWidth={1.8} />
          <span>{label}</span>
        </button>
      ))}
    </nav>
  )
}

function Brand() {
  return (
    <div className="brand-lockup" aria-label="MindMate">
      <span className="brand-mark"><HeartHandshake aria-hidden="true" size={21} strokeWidth={1.8} /></span>
      <span className="brand-name">mindmate<span>.</span></span>
    </div>
  )
}

export function PrivacyCard() {
  return (
    <section className="privacy-card" aria-label="Privacy information">
      <span className="privacy-icon"><ShieldCheck aria-hidden="true" size={17} /></span>
      <div>
        <strong>Design by Shubh</strong>
        <p>This interface doesn&apos;t save your chat after you leave. Your connected service may have its own data policy.</p>
      </div>
    </section>
  )
}

export function DesktopSidebar({ activeView, onNavigate }: NavigationProps) {
  return (
    <aside className="desktop-sidebar">
      <Brand />
      <NavigationLinks activeView={activeView} onNavigate={onNavigate} />
      <div className="sidebar-bottom">
        <PrivacyCard />
        <div className="profile-row">
          <span className="profile-avatar"><HeartHandshake aria-hidden="true" size={16} /></span>
          <span><strong>MindMate</strong><small>Non-clinical support</small></span>
        </div>
      </div>
    </aside>
  )
}

export function MobileNavigation({ activeView, onNavigate }: NavigationProps) {
  const [open, setOpen] = useState(false)

  function navigateAndClose(view: MindMateView) {
    onNavigate(view)
    setOpen(false)
  }

  return (
    <Sheet onOpenChange={setOpen} open={open}>
      <SheetTrigger aria-label="Open navigation" className="mobile-menu-trigger" title="Open navigation">
        <Menu aria-hidden="true" size={20} />
      </SheetTrigger>
      <SheetContent className="mobile-navigation-sheet" side="left">
        <SheetHeader className="mobile-sheet-header">
          <Brand />
          <SheetTitle className="sr-only">MindMate navigation</SheetTitle>
          <SheetDescription>Choose a MindMate section.</SheetDescription>
        </SheetHeader>
        <NavigationLinks activeView={activeView} onNavigate={navigateAndClose} />
        <div className="mobile-sheet-bottom"><PrivacyCard /></div>
      </SheetContent>
    </Sheet>
  )
}
