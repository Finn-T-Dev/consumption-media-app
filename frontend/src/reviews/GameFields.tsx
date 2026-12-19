import type { Review } from '../api/reviews'
import { TextField } from '../components/TextField'

export function GameFields({ review }: { review?: Review }) {
  return (
    <div className="max-w-48">
      <TextField
        label="Hours played (optional)"
        name="hours_played"
        type="number"
        min={0}
        max={100000}
        step={0.1}
        defaultValue={review?.hours_played ?? ''}
      />
    </div>
  )
}
