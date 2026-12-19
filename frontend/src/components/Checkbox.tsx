import type { ComponentProps } from 'react'

export function Checkbox({ label, ...inputProps }: ComponentProps<'input'> & { label: string }) {
  return (
    <label className="flex items-center gap-2">
      <input type="checkbox" className="size-4 accent-indigo-500" {...inputProps} />
      {label}
    </label>
  )
}
