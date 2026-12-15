import { useId, type ComponentProps } from 'react'

export function TextArea({ label, ...textareaProps }: ComponentProps<'textarea'> & { label: string }) {
  const id = useId()
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium text-slate-300">
        {label}
      </label>
      <textarea
        id={id}
        rows={3}
        className="w-full rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-slate-100 focus:border-indigo-400 focus:outline-2 focus:outline-indigo-400"
        {...textareaProps}
      />
    </div>
  )
}
