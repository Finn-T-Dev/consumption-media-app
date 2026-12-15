import { useId, type ComponentProps } from 'react'

interface SelectFieldProps extends ComponentProps<'select'> {
  label: string
  options: { value: string | number; label: string }[]
}

export function SelectField({ label, options, ...selectProps }: SelectFieldProps) {
  const id = useId()
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium text-slate-300">
        {label}
      </label>
      <select
        id={id}
        className="w-full rounded-md border border-slate-600 bg-slate-900 px-2 py-2 text-slate-100 focus:border-indigo-400 focus:outline-2 focus:outline-indigo-400"
        {...selectProps}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  )
}
