import type { FilterOption } from '../api/search'

export interface Option {
  value: string | number
  label: string
}

export const ANY: Option = { value: '', label: 'Any' }

/** Turns the backend's choices into dropdown options. They're undefined until loaded. */
export function toOptions(items: FilterOption[] = []): Option[] {
  return [ANY, ...items.map((item) => ({ value: item.id, label: item.name }))]
}

/** Next year, this year, last year... back to `firstYear`. */
export function yearOptions(firstYear: number): Option[] {
  const nextYear = new Date().getFullYear() + 1
  return [
    ANY,
    ...Array.from({ length: nextYear - firstYear + 1 }, (_, i) => {
      const year = nextYear - i
      return { value: year, label: String(year) }
    }),
  ]
}
