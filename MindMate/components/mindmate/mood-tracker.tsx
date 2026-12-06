'use client'

import { useMemo, useState } from 'react'
import useSWR from 'swr'
import {
  Bar,
  BarChart,
  CartesianGrid,
  XAxis,
} from 'recharts'
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from '@/components/ui/chart'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { InputGroup, InputGroupTextarea } from '@/components/ui/input-group'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import type { Mood, MoodEntry } from '@/lib/mindmate-types'
import { fetchJson } from '@/lib/mindmate-api'
import { Cloud, CloudDrizzle, Frown, LoaderCircle, Minus, Smile, Sun } from 'lucide-react'

const moodOptions = [
  { value: 'happy', label: 'Happy', icon: Smile, tone: 'positive' },
  { value: 'calm', label: 'Calm', icon: Sun, tone: 'positive' },
  { value: 'neutral', label: 'Neutral', icon: Minus, tone: 'neutral' },
  { value: 'anxious', label: 'Anxious', icon: Cloud, tone: 'negative' },
  { value: 'sad', label: 'Sad', icon: Frown, tone: 'negative' },
  { value: 'stressed', label: 'Stressed', icon: CloudDrizzle, tone: 'negative' },
] as const

const chartConfig = {
  positive: { label: 'Positive', color: 'var(--chart-1)' },
  neutral: { label: 'Neutral', color: 'var(--chart-3)' },
  negative: { label: 'Negative', color: 'var(--chart-2)' },
} satisfies ChartConfig

function localDateString(date: Date) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function getWeekRange() {
  const start = new Date()
  start.setHours(0, 0, 0, 0)
  start.setDate(start.getDate() - ((start.getDay() + 6) % 7))
  const end = new Date(start)
  end.setDate(start.getDate() + 6)
  return { start: localDateString(start), end: localDateString(end), firstDay: start }
}

async function fetchMoodEntries(url: string) {
  const result = await fetchJson<{ entries: MoodEntry[] }>(url)
  return Array.isArray(result.entries) ? result.entries : []
}

export function MoodTracker() {
  const [selectedMood, setSelectedMood] = useState<Mood | null>(null)
  const [note, setNote] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [savedMessage, setSavedMessage] = useState('')
  const range = useMemo(getWeekRange, [])
  const endpoint = `/api/moods?from=${range.start}&to=${range.end}`
  const { data: entries = [], error, isLoading, mutate } = useSWR(endpoint, fetchMoodEntries)

  const moodByDate = useMemo(() => new Map(entries.map((entry) => [entry.date, entry])), [entries])
  const chartData = useMemo(() => Array.from({ length: 7 }, (_, index) => {
    const date = new Date(range.firstDay)
    date.setDate(range.firstDay.getDate() + index)
    const key = localDateString(date)
    const entry = moodByDate.get(key)
    const mood = moodOptions.find((option) => option.value === entry?.mood)
    return {
      day: new Intl.DateTimeFormat(undefined, { weekday: 'short' }).format(date),
      date: key,
      positive: mood?.tone === 'positive' ? 1 : null,
      neutral: mood?.tone === 'neutral' ? 1 : null,
      negative: mood?.tone === 'negative' ? 1 : null,
      mood: mood?.label ?? 'No check-in',
    }
  }), [moodByDate, range])

  const weekLabel = `${new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' }).format(new Date(`${range.start}T12:00:00`))} – ${new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' }).format(new Date(`${range.end}T12:00:00`))}`

  async function saveMood() {
    if (!selectedMood || isSaving) return
    setIsSaving(true)
    setSaveError('')
    setSavedMessage('')

    try {
      const response = await fetch('/api/moods', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mood: selectedMood, note: note.trim(), date: localDateString(new Date()) }),
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(data?.error || 'Your mood could not be saved. Please try again.')
      setSelectedMood(null)
      setNote('')
      setSavedMessage('Your check-in was saved.')
      await mutate()
    } catch (requestError) {
      setSaveError(requestError instanceof Error ? requestError.message : 'Mood service unavailable.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="view-page mood-page">
      <div className="view-heading-row">
        <div><p className="eyebrow">A GENTLE CHECK-IN</p><h2>How have you been feeling?</h2><p>Notice your mood with curiosity, not judgment. You can skip this anytime.</p></div>
        <span className="week-chip">{weekLabel}</span>
      </div>

      <Card className="mood-entry-card">
        <CardHeader>
          <CardTitle>Choose what fits today</CardTitle>
          <CardDescription>There are no right or wrong answers.</CardDescription>
        </CardHeader>
        <CardContent className="mood-entry-content">
          <ToggleGroup
            aria-label="Select today's mood"
            className="mood-options"
            onValueChange={(value) => setSelectedMood((value[0] || null) as Mood | null)}
            value={selectedMood ? [selectedMood] : []}
          >
            {moodOptions.map(({ value, label, icon: Icon }) => (
              <ToggleGroupItem aria-label={label} className="mood-option" key={value} value={value} variant="outline">
                <Icon aria-hidden="true" size={21} strokeWidth={1.7} />
                <span>{label}</span>
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
          <label className="note-label" htmlFor="mood-note">Add a note <span>Optional · only if useful</span></label>
          <InputGroup className="mood-note-input">
            <InputGroupTextarea id="mood-note" maxLength={500} onChange={(event) => setNote(event.target.value)} placeholder="Anything you'd like to remember about today?" rows={2} value={note} />
          </InputGroup>
          <div className="mood-save-row">
            <span className="form-feedback" aria-live="polite">{savedMessage || saveError || (error ? 'Mood history is unavailable. Check the FastAPI connection.' : '')}</span>
            <Button disabled={!selectedMood || isSaving} onClick={() => void saveMood()} type="button">
              {isSaving ? <LoaderCircle aria-hidden="true" className="spin" data-icon="inline-start" /> : null}
              Save check-in
            </Button>
          </div>
        </CardContent>
      </Card>

      <div className="mood-dashboard-grid">
        <Card className="history-card">
          <CardHeader className="history-header">
            <div><CardTitle>This week</CardTitle><CardDescription>Your check-ins, based on what you chose.</CardDescription></div>
            <div className="mood-legend" aria-label="Chart legend"><span><i className="legend-positive" />Positive</span><span><i className="legend-neutral" />Neutral</span><span><i className="legend-negative" />Negative</span></div>
          </CardHeader>
          <CardContent>
            {isLoading ? <div className="chart-loading" aria-label="Loading mood history"><LoaderCircle className="spin" /></div> : (
              <ChartContainer className="mood-chart" config={chartConfig}>
                <BarChart accessibilityLayer data={chartData} margin={{ top: 10, right: 5, bottom: 0, left: 5 }}>
                  <CartesianGrid vertical={false} strokeDasharray="4 4" />
                  <XAxis axisLine={false} dataKey="day" tickLine={false} tickMargin={10} />
                  <ChartTooltip content={<ChartTooltipContent labelKey="day" />} />
                  <Bar dataKey="positive" fill="var(--color-positive)" maxBarSize={30} name="Positive" radius={[8, 8, 3, 3]} stackId="mood" />
                  <Bar dataKey="neutral" fill="var(--color-neutral)" maxBarSize={30} name="Neutral" radius={[8, 8, 3, 3]} stackId="mood" />
                  <Bar dataKey="negative" fill="var(--color-negative)" maxBarSize={30} name="Negative" radius={[8, 8, 3, 3]} stackId="mood" />
                </BarChart>
              </ChartContainer>
            )}
            {error ? <p className="chart-empty-note">Connect your FastAPI mood endpoint to load your check-ins. No sample mood data is shown.</p> : entries.length === 0 && !isLoading ? <p className="chart-empty-note">Your week will appear here after you save a mood check-in.</p> : null}
            <div className="mood-history-strip">
              <div className="mood-history-heading"><strong>Mood history</strong><span>Based on your check-ins</span></div>
              <div className="mood-history-days" role="list" aria-label="Mood history for this week">
                {chartData.map((day) => {
                  const mood = moodOptions.find((option) => option.label === day.mood)
                  const Icon = mood?.icon
                  return <div className="mood-history-day" key={day.date} role="listitem" aria-label={`${day.day}: ${day.mood}`}>
                    <span className={`mood-history-mark ${mood ? `tone-${mood.tone}` : 'is-empty'}`}>{Icon ? <Icon aria-hidden="true" size={16} /> : <span aria-hidden="true">—</span>}</span>
                    <small>{day.day}</small>
                  </div>
                })}
              </div>
            </div>
            <p className="chart-footnote">A mood check-in is a personal reflection, not a clinical score or diagnosis.</p>
          </CardContent>
        </Card>

        <Card className="recent-card">
          <CardHeader><CardTitle>Recent check-ins</CardTitle><CardDescription>Your latest saved moods.</CardDescription></CardHeader>
          <CardContent>
            {error ? <p className="recent-empty">Unable to load check-ins while the FastAPI service is disconnected.</p> : entries.length === 0 && !isLoading ? <p className="recent-empty">No check-ins yet. Add one whenever it feels right.</p> : (
              <ul className="recent-mood-list">
                {[...entries].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 5).map((entry, index) => {
                  const mood = moodOptions.find((option) => option.value === entry.mood)
                  const Icon = mood?.icon ?? Minus
                  return <li key={entry.id ?? `${entry.date}-${entry.mood}-${index}`}><span className={`recent-mood-icon tone-${mood?.tone ?? 'neutral'}`}><Icon aria-hidden="true" size={16} /></span><span><strong>{mood?.label ?? entry.mood}</strong><small>{new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' }).format(new Date(`${entry.date}T12:00:00`))}</small></span></li>
                })}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
