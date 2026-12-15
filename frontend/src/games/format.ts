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
