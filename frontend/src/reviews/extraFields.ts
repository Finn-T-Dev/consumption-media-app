import type { ComponentType } from 'react'
import type { GameExtras, MediaType, MovieExtras, Review } from '../api/reviews'
import { GameFields } from './GameFields'
import { MovieFields } from './MovieFields'

interface ExtraFields {
  /** The form fields that only this type of media has. */
  Fields: ComponentType<{ review?: Review }>
  /** Reads those fields when the form is submitted. */
  read: (form: FormData) => GameExtras | MovieExtras
}

/** TypeScript insists on an entry for every MediaType, so a new type can't be forgotten here. */
export const EXTRA_FIELDS: Record<MediaType, ExtraFields> = {
  game: {
    Fields: GameFields,
    read: (form) => {
      const hours = String(form.get('hours_played'))
      return { hours_played: hours === '' ? null : Number(hours) }
    },
  },
  movie: {
    Fields: MovieFields,
    read: (form) => ({
      first_watch: form.has('first_watch'), // unticked boxes aren't sent at all
      watch_reason: String(form.get('watch_reason')),
    }),
  },
}
