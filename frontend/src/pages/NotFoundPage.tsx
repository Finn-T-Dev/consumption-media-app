import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <>
      <h1 className="text-2xl font-bold">Page not found</h1>
      <Link to="/" className="mt-2 inline-block text-indigo-300 hover:text-indigo-200">
        Back to the home page
      </Link>
    </>
  )
}
