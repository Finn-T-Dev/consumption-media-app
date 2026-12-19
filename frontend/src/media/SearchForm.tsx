import { useEffect, useRef, type SubmitEvent } from 'react'
import { Link } from 'react-router'
import { Button } from '../components/Button'
import { SelectField } from '../components/SelectField'
import type { Option } from './filterOptions'

export interface Filter {
  /** The parameter's name in the URL. */
  name: string
  label: string
  options: Option[]
}

interface SearchFormProps {
  /** What is being searched for, such as "game". */
  noun: string
  params: URLSearchParams
  filters: Filter[]
  /** Set if the filters can't be used together with a text search. */
  filtersNeedNoText?: boolean
  onSearch: (params: URLSearchParams) => void
}

/** Choosing a filter searches straight away; typing waits for Enter or the button. */
export function SearchForm({
  noun,
  params,
  filters,
  filtersNeedNoText = false,
  onSearch,
}: SearchFormProps) {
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
    onSearch(next) // "page" isn't a form field, so this returns to page 1
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    search()
  }

  const isNarrowed = [...params.keys()].some((name) => name !== 'page')
  const placeholder = `Search for a ${noun}`

  return (
    <form ref={formRef} role="search" onSubmit={handleSubmit} className="space-y-4">
      <div className="flex gap-2">
        <input
          ref={queryRef}
          type="search"
          name="query"
          aria-label={placeholder}
          placeholder={placeholder}
          defaultValue={query}
          maxLength={100}
          className="min-w-0 flex-1 rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-slate-100 placeholder:text-slate-400 focus:border-indigo-400 focus:outline-2 focus:outline-indigo-400"
        />
        <Button type="submit">Search</Button>
      </div>
      {filtersNeedNoText && query ? (
        <p className="text-sm text-slate-400">
          Filters can't be combined with a text search. Clear the search to use them.
        </p>
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-flow-col lg:auto-cols-fr lg:grid-cols-none">
          {filters.map(({ name, label, options }) => (
            <SelectField
              key={name}
              label={label}
              name={name}
              options={options}
              value={params.get(name) ?? ''}
              onChange={search}
            />
          ))}
        </div>
      )}
      {isNarrowed && (
        <Link to={{ search: '' }} className="inline-block text-sm text-indigo-300 hover:text-indigo-200">
          Clear search
        </Link>
      )}
    </form>
  )
}
