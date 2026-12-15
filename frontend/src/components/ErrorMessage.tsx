/** role="alert" makes screen readers announce the message as soon as it appears. */
export function ErrorMessage({ children }: { children: string }) {
  return (
    <p
      role="alert"
      className="rounded-md border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-200"
    >
      {children}
    </p>
  )
}
