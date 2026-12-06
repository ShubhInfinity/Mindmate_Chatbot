'use client'

import { useEffect, useState } from 'react'
import { Check, Circle, Leaf, Pause, Play, RotateCcw, Wind } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'

type BreathPhase = { label: string; seconds: number }
type BreathTechnique = { id: string; title: string; subtitle: string; description: string; phases: BreathPhase[] }

const groundingPrompts = [
  'Name 5 things you can see',
  'Notice 4 things you can feel',
  'Listen for 3 things you can hear',
  'Notice 2 things you can smell',
  'Name 1 thing you can taste',
]

const breathingTechniques: BreathTechnique[] = [
  { id: 'calm', title: 'Calm', subtitle: 'Longer exhale · 4 in / 6 out', description: 'A gentle rhythm with a slightly longer exhale. Keep every breath comfortable.', phases: [{ label: 'Breathe in gently', seconds: 4 }, { label: 'Breathe out slowly', seconds: 6 }] },
  { id: 'relax', title: 'Relax', subtitle: 'Even rhythm · 4 in / 4 out', description: 'An even, unhurried rhythm. Let your shoulders soften if that feels okay.', phases: [{ label: 'Breathe in softly', seconds: 4 }, { label: 'Breathe out easily', seconds: 4 }] },
  { id: 'steady', title: 'Steady', subtitle: 'Short and even · 3 in / 3 out', description: 'A simple short rhythm. You can return to your normal breathing at any time.', phases: [{ label: 'Breathe in', seconds: 3 }, { label: 'Breathe out', seconds: 3 }] },
  { id: 'belly', title: 'Belly breathing', subtitle: 'Gentle rhythm · 4 in / 5 out', description: 'If comfortable, let your belly move naturally with each breath. No need to force it.', phases: [{ label: 'Breathe in gently', seconds: 4 }, { label: 'Breathe out gently', seconds: 5 }] },
]

export function GroundingView() {
  const [completedPrompts, setCompletedPrompts] = useState<string[]>([])
  const [breathingMode, setBreathingMode] = useState<'guided' | 'custom'>('guided')
  const [selectedTechniqueId, setSelectedTechniqueId] = useState('calm')
  const [breathCycle, setBreathCycle] = useState({ phase: 0, remaining: breathingTechniques[0].phases[0].seconds })
  const [isBreathing, setIsBreathing] = useState(false)
  const [elapsed, setElapsed] = useState(0)

  const selectedTechnique = breathingTechniques.find((technique) => technique.id === selectedTechniqueId) ?? breathingTechniques[0]
  const activeTechnique = breathingMode === 'guided' ? breathingTechniques[0] : selectedTechnique
  const currentPhase = activeTechnique.phases[breathCycle.phase] ?? activeTechnique.phases[0]

  useEffect(() => {
    if (!isBreathing) return
    const interval = window.setInterval(() => {
      setElapsed((seconds) => Math.min(seconds + 1, 60))
      setBreathCycle((cycle) => {
        if (cycle.remaining > 1) return { ...cycle, remaining: cycle.remaining - 1 }
        const nextPhase = (cycle.phase + 1) % activeTechnique.phases.length
        return { phase: nextPhase, remaining: activeTechnique.phases[nextPhase].seconds }
      })
    }, 1000)
    return () => window.clearInterval(interval)
  }, [activeTechnique, isBreathing])

  useEffect(() => {
    if (elapsed >= 60) setIsBreathing(false)
  }, [elapsed])

  function togglePrompt(prompt: string) {
    setCompletedPrompts((current) => current.includes(prompt) ? current.filter((item) => item !== prompt) : [...current, prompt])
  }

  function selectMode(value: string[]) {
    const nextMode = value[0]
    if (nextMode !== 'guided' && nextMode !== 'custom') return
    setBreathingMode(nextMode)
    setIsBreathing(false)
    setElapsed(0)
    setBreathCycle({ phase: 0, remaining: (nextMode === 'guided' ? breathingTechniques[0] : selectedTechnique).phases[0].seconds })
  }

  function selectTechnique(value: string[]) {
    const nextTechnique = breathingTechniques.find((technique) => technique.id === value[0])
    if (!nextTechnique) return
    setSelectedTechniqueId(nextTechnique.id)
    setIsBreathing(false)
    setElapsed(0)
    setBreathCycle({ phase: 0, remaining: nextTechnique.phases[0].seconds })
  }

  function toggleBreathing() {
    if (elapsed >= 60) {
      setElapsed(0)
      setBreathCycle({ phase: 0, remaining: activeTechnique.phases[0].seconds })
    }
    setIsBreathing((current) => !current)
  }

  return (
    <div className="view-page grounding-page">
      <div className="view-heading-row">
        <div><p className="eyebrow">PAUSE · BREATHE · NOTICE</p><h2>A little room to reset.</h2><p>Try one gentle exercise. Stop or skip whenever you like.</p></div>
        <span className="section-mark"><Leaf aria-hidden="true" size={20} /></span>
      </div>

      <div className="exercise-grid">
        <section className="exercise-card senses-card">
          <div className="exercise-card-top"><span className="exercise-icon"><Leaf aria-hidden="true" size={19} /></span><span className="exercise-duration">1–2 MIN · AT YOUR PACE</span></div>
          <h3>5–4–3–2–1 grounding</h3>
          <p>Bring your attention gently to your surroundings. There&apos;s no need to get every answer “right.”</p>
          <div className="sense-progress" aria-live="polite">{completedPrompts.length} of {groundingPrompts.length} noticed</div>
          <ul className="sense-list">
            {groundingPrompts.map((prompt) => {
              const complete = completedPrompts.includes(prompt)
              return <li key={prompt}><button aria-pressed={complete} className={`sense-item ${complete ? 'is-complete' : ''}`} onClick={() => togglePrompt(prompt)} type="button"><span className="sense-check">{complete ? <Check aria-hidden="true" size={15} /> : <Circle aria-hidden="true" size={15} />}</span><span>{prompt}</span></button></li>
            })}
          </ul>
          <Button className="reset-exercise" onClick={() => setCompletedPrompts([])} size="sm" variant="ghost"><RotateCcw aria-hidden="true" data-icon="inline-start" />Start over</Button>
        </section>

        <section className="exercise-card breathing-card">
          <div className="exercise-card-top"><span className="exercise-icon"><Wind aria-hidden="true" size={19} /></span><span className="exercise-duration">1 MIN · OPTIONAL</span></div>
          <h3>Breathing techniques</h3>
          <p>Choose a gentle pace or follow the guided rhythm. No breath holds; stop if it feels uncomfortable.</p>
          <ToggleGroup aria-label="Breathing mode" className="breathing-mode-toggle" onValueChange={selectMode} value={[breathingMode]}>
            <ToggleGroupItem value="guided" variant="outline">Guided</ToggleGroupItem>
            <ToggleGroupItem value="custom" variant="outline">Choose a rhythm</ToggleGroupItem>
          </ToggleGroup>

          {breathingMode === 'custom' && <ToggleGroup aria-label="Choose a breathing rhythm" className="breathing-technique-grid" onValueChange={selectTechnique} value={[selectedTechniqueId]}>
            {breathingTechniques.map((technique) => (
              <ToggleGroupItem className="breathing-technique" key={technique.id} value={technique.id} variant="outline">
                <strong>{technique.title}</strong><small>{technique.subtitle}</small>
              </ToggleGroupItem>
            ))}
          </ToggleGroup>}

          <div className={`breath-orbit ${isBreathing ? 'is-breathing' : ''}`} aria-live="polite">
            <div className="breath-orbit-inner"><Wind aria-hidden="true" size={22} /><span>{isBreathing ? currentPhase.label : elapsed >= 60 ? 'One minute complete' : breathingMode === 'guided' ? 'Whenever you’re ready' : selectedTechnique.title}</span><small>{isBreathing ? `${breathCycle.remaining} sec` : activeTechnique.subtitle}</small></div>
          </div>
          <div className="breathing-controls"><Button onClick={toggleBreathing} type="button" variant={isBreathing ? 'outline' : 'default'}>{isBreathing ? <Pause aria-hidden="true" data-icon="inline-start" /> : <Play aria-hidden="true" data-icon="inline-start" />}{isBreathing ? 'Pause' : elapsed > 0 && elapsed < 60 ? 'Continue' : elapsed >= 60 ? 'Try again' : 'Begin a minute'}</Button><span>{Math.min(elapsed, 60)} / 60 sec</span></div>
          <p className="exercise-note">If focusing on breathing doesn&apos;t feel comfortable, try the senses exercise instead.</p>
        </section>
      </div>

      <section className="grounding-note"><span><Wind aria-hidden="true" size={18} /></span><div><strong>Gentle is enough.</strong><p>These are simple awareness exercises, not treatment. Choose what feels okay for you today.</p></div></section>
    </div>
  )
}
