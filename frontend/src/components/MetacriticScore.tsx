/** Metacritic's own colour bands: green from 75, yellow from 50, red below. */
function colour(score: number): string {
  if (score >= 75) return 'bg-green-700'
  if (score >= 50) return 'bg-yellow-700'
  return 'bg-red-700'
}

export function MetacriticScore({ score }: { score: number }) {
  return (
    <span
      title="Metacritic score"
      className={`inline-block rounded px-2 py-0.5 text-sm font-bold text-white ${colour(score)}`}
    >
      <span className="sr-only">Metacritic score: </span>
      {score}
    </span>
  )
}
