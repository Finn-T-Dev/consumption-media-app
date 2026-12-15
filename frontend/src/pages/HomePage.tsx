import { useCurrentUser } from '../auth/hooks'

export function HomePage() {
  const { data: user } = useCurrentUser()
  return (
    <>
      <h1 className="text-2xl font-bold">Welcome, {user?.username}</h1>
      <p className="mt-2 text-slate-400">Game search is coming next.</p>
    </>
  )
}
