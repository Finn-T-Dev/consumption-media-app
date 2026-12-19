import type { Review } from '../api/reviews'
import { Checkbox } from '../components/Checkbox'
import { TextArea } from '../components/TextArea'

export function MovieFields({ review }: { review?: Review }) {
  return (
    <>
      <TextArea
        label="What drew you to this film / made you want to watch it? (optional)"
        name="watch_reason"
        defaultValue={review?.watch_reason ?? ''}
        maxLength={5000}
      />
      <Checkbox
        label="This was my first time watching"
        name="first_watch"
        defaultChecked={review?.first_watch ?? false}
      />
    </>
  )
}
