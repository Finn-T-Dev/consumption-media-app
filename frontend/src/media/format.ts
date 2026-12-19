const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'long', timeZone: 'UTC' })

/** "2020-09-17" → "17 September 2020", or however the visitor's language writes it. */
export function formatDate(isoDate: string | null): string {
  if (!isoDate) return 'Unknown'
  const date = new Date(isoDate)
  return Number.isNaN(date.getTime()) ? isoDate : dateFormat.format(date)
}

export function formatList(values: string[]): string {
  return values.length > 0 ? values.join(', ') : 'Unknown'
}

/** 148 → "2h 28m" */
export function formatRuntime(minutes: number | null): string {
  if (minutes === null) return 'Unknown'
  return minutes < 60 ? `${minutes}m` : `${Math.floor(minutes / 60)}h ${minutes % 60}m`
}

/** The day something happened, in the visitor's own time zone. */
export function formatDay(timestamp: string): string {
  return new Date(timestamp).toLocaleDateString(undefined, { dateStyle: 'long' })
}
