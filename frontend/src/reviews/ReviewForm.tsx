import type { SubmitEvent } from 'react'
import { getErrorMessage } from '../api/client'
import type { Category, MediaRef, Review } from '../api/reviews'
import { Button } from '../components/Button'
import { Checkbox } from '../components/Checkbox'
import { ErrorMessage } from '../components/ErrorMessage'
import { SelectField } from '../components/SelectField'
import { TextArea } from '../components/TextArea'
import { EXTRA_FIELDS } from './extraFields'
import { useSaveReview } from './hooks'

// 10, 9.5, 9 ... 0. It starts blank so nobody submits a score they didn't choose.
const SCORE_OPTIONS = [
  { value: '', label: 'Choose…' },
  ...Array.from({ length: 21 }, (_, i) => 10 - i / 2).map((score) => ({
    value: score,
    label: String(score),
  })),
]

interface ReviewFormProps {
  media: MediaRef
  categories: Category[]
  /** The review being edited, if there is one. */
  review?: Review
  onClose: () => void
}

export function ReviewForm({ media, categories, review, onClose }: ReviewFormProps) {
  const save = useSaveReview(media)
  const { Fields: ExtraFields, read: readExtraFields } = EXTRA_FIELDS[media.type]

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    save.mutate(
      {
        would_recommend: form.has('would_recommend'), // unticked boxes aren't sent at all
        ...readExtraFields(form),
        scores: Object.fromEntries(
          categories.map(({ key }) => [
            key,
            { score: Number(form.get(`${key}-score`)), text: String(form.get(`${key}-text`)) },
          ]),
        ),
      },
      { onSuccess: onClose },
    )
  }

  return (
    <form
      onSubmit={handleSubmit}
      aria-label="Your review"
      className="space-y-6 rounded-xl border border-slate-800 bg-slate-900/60 p-4 sm:p-6"
    >
      {categories.map(({ key, label }) => (
        <fieldset key={key}>
          <legend className="mb-2 font-semibold">{label}</legend>
          <div className="grid gap-3 sm:grid-cols-[8rem_1fr]">
            <SelectField
              label="Score"
              name={`${key}-score`}
              options={SCORE_OPTIONS}
              defaultValue={review?.scores[key]?.score ?? ''}
              required
            />
            <TextArea
              label="Comments (optional)"
              name={`${key}-text`}
              defaultValue={review?.scores[key]?.text}
              maxLength={5000}
            />
          </div>
        </fieldset>
      ))}
      <ExtraFields review={review} />
      <Checkbox
        label="I would recommend this"
        name="would_recommend"
        defaultChecked={review?.would_recommend}
      />
      {save.isError && <ErrorMessage>{getErrorMessage(save.error)}</ErrorMessage>}
      <div className="flex items-center gap-4">
        <Button type="submit" disabled={save.isPending}>
          {save.isPending ? 'Saving…' : 'Save review'}
        </Button>
        <button
          type="button"
          onClick={onClose}
          className="cursor-pointer text-sm text-slate-300 hover:text-white"
        >
          Cancel
        </button>
      </div>
    </form>
  )
}
