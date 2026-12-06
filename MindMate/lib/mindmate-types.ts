export type Mood = 'happy' | 'calm' | 'neutral' | 'anxious' | 'sad' | 'stressed'

export type MoodEntry = {
  id?: string
  date: string
  mood: Mood
  note?: string
}
