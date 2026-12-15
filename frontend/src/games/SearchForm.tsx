import { useEffect, useRef, type SubmitEvent } from 'react'
import { Link } from 'react-router'
import { Button } from '../components/Button'
import { SelectField } from '../components/SelectField'
import { useGameFilters } from './hooks'
import { cleanSearchParams, FILTER_NAMES, type FilterName } from './searchParams'

const SORT_OPTIONS = [
  { value: '', label: 'Best match' },
  { value: 'popularity', label: 'Most popular' },
  { value: 'metacritic', label: 'Metacritic score' },
  { value: 'newest', label: 'Newest' },
  { value: 'name', label: 'Name' },
]

const SCORE_OPTIONS = [
  { value: '', label: 'Any' },
  ...[90, 80, 70, 60, 50].map((score) => ({ value: score, label: `${score} or more` })),
]

const FIRST_YEAR = 1970
const NEXT_YEAR = new Date().getFullYear() + 1
const YEAR_OPTIONS = [
  { value: '', label: 'Any' },
  ...Array.from({ length: NEXT_YEAR - FIRST_YEAR + 1 }, (_, i) => {
    const year = NEXT_YEAR - i
    return { value: year, label: String(year) }
  }),
]

interface SearchFormProps {
  params: URLSearchParams
  onSearch: (params: URLSearchParams) => void
}

/** Choosing a filter searches straight away; typing waits for Enter or the button. */
export function SearchForm({ params, onSearch }: SearchFormProps) {
  const { data: filters } = useGameFilters()
  const formRef = useRef<HTMLFormElement>(null)
  const queryRef = useRef<HTMLInputElement>(null)
  const query = params.get('query') ?? ''

  // The text box keeps its own value while typing. Bring it in line when the URL changes,
  // for example after pressing the back button.
  useEffect(() => {
    if (queryRef.current) queryRef.current.value = query
  }, [query])

  function search() {
    if (!formRef.current) return
    const next = new URLSearchParams()
    for (const [name, value] of new FormData(formRef.current)) next.set(name, String(value))
    onSearch(cleanSearchParams(next)) // "page" isn't a form field, so this returns to page 1
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    search()
  }

  const filterProps = (name: FilterName) => ({
    name,
    value: params.get(name) ?? '',
    onChange: search,
  })
  const toOptions = (items: { id: number; name: string }[] = []) => [
    { value: '', label: 'Any' },
    ...items.map((item) => ({ value: item.id, label: item.name })),
  ]
  const hasFilters = FILTER_NAMES.some((name) => params.has(name))

  return (
    <form ref={formRef} role="search" onSubmit={handleSubmit} className="space-y-4">
      <div className="flex gap-2">
        <input
          ref={queryRef}
          type="search"
          name="query"
          aria-label="Search for a game"
          placeholder="Search for a game"
          defaultValue={query}
          maxLength={100}
          className="min-w-0 flex-1 rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-slate-100 placeholder:text-slate-400 focus:border-indigo-400 focus:outline-2 focus:outline-indigo-400"
        />
        <Button type="submit">Search</Button>
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        <SelectField
          label="Platform"
          options={toOptions(filters?.platforms)}
          {...filterProps('platform')}
        />
        <SelectField label="Genre" options={toOptions(filters?.genres)} {...filterProps('genre')} />
        <SelectField label="From year" options={YEAR_OPTIONS} {...filterProps('year_from')} />
        <SelectField label="To year" options={YEAR_OPTIONS} {...filterProps('year_to')} />
        <SelectField
          label="Metacritic"
          options={SCORE_OPTIONS}
          {...filterProps('min_metacritic')}
        />
        <SelectField label="Sort by" options={SORT_OPTIONS} {...filterProps('sort')} />
      </div>
      {hasFilters && (
        <Link to="/" className="inline-block text-sm text-indigo-300 hover:text-indigo-200">
          Clear search
        </Link>
      )}
    </form>
  )
}
