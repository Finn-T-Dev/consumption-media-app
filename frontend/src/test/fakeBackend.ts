import { vi } from 'vitest'
import type { User } from '../api/auth'
import type { GameDetails, GameFilters } from '../api/games'
import type { MovieDetails } from '../api/movies'
import type { Category, MediaType, Review, ReviewRequest } from '../api/reviews'

export const alice: User = {
  id: 1,
  username: 'alice',
  email: 'alice@example.com',
  is_admin: false,
  must_change_password: false,
}

export const hades: GameDetails = {
  id: 274755,
  name: 'Hades',
  original_name: null,
  released: '2020-09-17',
  description: 'Defy the god of the dead.',
  image_url: null,
  website: null,
  platforms: ['PC', 'Nintendo Switch'],
  genres: ['Action', 'Indie'],
  developers: ['Supergiant Games'],
  publishers: [],
  metacritic: 93,
  rawg_rating: 4.41,
  rawg_rating_count: 2134,
  rawg_url: 'https://rawg.io/games/hades-2018',
}

export const inception: MovieDetails = {
  id: 27205,
  title: 'Inception',
  original_title: null,
  released: '2010-07-15',
  tagline: 'Your mind is the scene of the crime.',
  description: 'A thief steals secrets from dreams.',
  image_url: null,
  website: null,
  genres: ['Action', 'Science Fiction'],
  directors: ['Christopher Nolan'],
  cast: ['Leonardo DiCaprio', 'Elliot Page'],
  runtime_minutes: 148,
  tmdb_rating: 8.373,
  tmdb_rating_count: 41038,
  tmdb_url: 'https://www.themoviedb.org/movie/27205',
}

const filters: GameFilters = {
  platforms: [{ id: 7, name: 'Nintendo' }],
  genres: [{ id: 4, name: 'Action' }],
}

const categories: Record<MediaType, Category[]> = {
  game: [
    { key: 'gameplay', label: 'Gameplay' },
    { key: 'overall', label: 'Overall' },
  ],
  movie: [
    { key: 'plot', label: 'Plot/Narrative' },
    { key: 'overall', label: 'Overall' },
  ],
}

export function makeReview(changes: Partial<Review> = {}): Review {
  return {
    id: 1,
    user_id: 2,
    username: 'bob',
    would_recommend: true,
    hours_played: 40,
    first_watch: null,
    watch_reason: null,
    scores: {
      gameplay: { score: 9, text: 'Great fun.' },
      overall: { score: 8, text: '' },
    },
    created_at: '2026-12-01T12:00:00Z',
    updated_at: '2026-12-01T12:00:00Z',
    ...changes,
  }
}

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status })
}

function error(status: number, code: string, message: string): Response {
  return json(status, { detail: { code, message } })
}

function listReviews(type: MediaType, reviews: Review[]): Response {
  const overall = reviews.map((review) => review.scores.overall.score)
  const sum = overall.reduce((total, score) => total + score, 0)
  return json(200, {
    categories: categories[type],
    average_score: overall.length > 0 ? sum / overall.length : null,
    reviews,
  })
}

function myReviews(user: User, reviews: Review[], type: MediaType, id: number, title: string) {
  return reviews
    .filter((review) => review.user_id === user.id)
    .map((review) => ({
      media_type: type,
      media_id: String(id),
      title,
      image_url: null,
      overall_score: review.scores.overall.score,
      would_recommend: review.would_recommend,
      hours_played: review.hours_played,
      first_watch: review.first_watch,
      updated_at: review.updated_at,
    }))
}

/**
 * Replaces fetch() with a tiny in-memory version of our API, so tests exercise the real API
 * client. Change `sessionUser` mid-test to simulate e.g. an expired session, or `games` and
 * `totalGames` to change what a search finds. `searches` records each search's parameters. `reviews` are all of Hades, and `movieReviews` of Inception.
 */
export function installFakeBackend(options: { account?: User; loggedIn?: boolean } = {}) {
  const account = options.account ?? alice
  const backend = {
    password: 'correct password',
    sessionUser: options.loggedIn ? account : null,
    games: [hades],
    totalGames: 1,
    searches: [] as string[],
    reviews: [] as Review[],
    movieReviews: [] as Review[],
    failNextSave: false,
    loginBlocked: false,
  }

  const fakeFetch = async (url: string, init?: RequestInit): Promise<Response> => {
    const rawBody = typeof init?.body === 'string' ? init.body : '{}'
    const body: Record<string, string> = JSON.parse(rawBody)

    const [path, queryString = ''] = url.split('?')

    if (/^\/api\/v1\/(games|movies)/.test(path) && !backend.sessionUser) {
      return error(401, 'not_authenticated', 'Please log in.')
    }

    switch (`${init?.method} ${path}`) {
      case 'GET /api/v1/games': {
        backend.searches.push(queryString)
        const page = Number(new URLSearchParams(queryString).get('page') ?? 1)
        const total = backend.totalGames
        return json(200, {
          items: backend.games,
          total,
          page,
          page_count: Math.ceil(total / 20),
          has_next: page * 20 < total,
        })
      }
      case 'GET /api/v1/games/filters':
        return json(200, filters)
      case `GET /api/v1/games/${hades.id}`:
        return json(200, hades)
      case `GET /api/v1/games/${hades.id}/reviews`:
        return listReviews('game', backend.reviews)
      case 'GET /api/v1/movies':
        backend.searches.push(queryString)
        return json(200, { items: [inception], total: 1, page: 1, page_count: 1, has_next: false })
      case 'GET /api/v1/movies/filters':
        return json(200, { genres: [{ id: 27, name: 'Horror' }] })
      case `GET /api/v1/movies/${inception.id}`:
        return json(200, inception)
      case `GET /api/v1/movies/${inception.id}/reviews`:
        return listReviews('movie', backend.movieReviews)
      case `PUT /api/v1/movies/${inception.id}/review`: {
        const saved = makeReview({
          hours_played: null,
          ...(JSON.parse(rawBody) as ReviewRequest),
          id: 200,
          user_id: account.id,
          username: account.username,
        })
        backend.movieReviews = [saved]
        return json(200, saved)
      }
      case `DELETE /api/v1/movies/${inception.id}/review`:
        backend.movieReviews = []
        return new Response(null, { status: 204 })
      case 'GET /api/v1/my-reviews':
        return json(200, [
          ...myReviews(account, backend.reviews, 'game', hades.id, hades.name),
          ...myReviews(account, backend.movieReviews, 'movie', inception.id, inception.title),
        ])
      case `PUT /api/v1/games/${hades.id}/review`: {
        if (backend.failNextSave) {
          backend.failNextSave = false
          return error(502, 'game_database_unavailable', "The game database isn't responding.")
        }
        const saved = makeReview({
          ...(JSON.parse(rawBody) as ReviewRequest),
          id: 100,
          user_id: account.id,
          username: account.username,
        })
        backend.reviews = [saved, ...backend.reviews.filter((r) => r.user_id !== account.id)]
        return json(200, saved)
      }
      case `DELETE /api/v1/games/${hades.id}/review`:
        backend.reviews = backend.reviews.filter((review) => review.user_id !== account.id)
        return new Response(null, { status: 204 })
      case 'GET /api/v1/games/999':
        return error(404, 'game_not_found', "We couldn't find that game.")
      case 'POST /api/v1/auth/login':
        if (backend.loginBlocked) {
          return error(429, 'too_many_attempts', 'Too many failed logins. Try again later.')
        }
        if (body.username !== account.username || body.password !== backend.password) {
          return error(401, 'invalid_credentials', 'Incorrect username or password.')
        }
        backend.sessionUser = account
        return json(200, backend.sessionUser)
      case 'POST /api/v1/auth/logout':
        backend.sessionUser = null
        return new Response(null, { status: 204 })
      case 'GET /api/v1/auth/me':
        if (!backend.sessionUser) return error(401, 'not_authenticated', 'Please log in.')
        return json(200, backend.sessionUser)
      case 'POST /api/v1/auth/change-password':
        if (!backend.sessionUser) return error(401, 'not_authenticated', 'Please log in.')
        if (body.current_password !== backend.password) {
          return error(400, 'incorrect_password', 'Your current password is incorrect.')
        }
        backend.password = body.new_password
        backend.sessionUser = { ...backend.sessionUser, must_change_password: false }
        return json(200, backend.sessionUser)
      default:
        throw new Error(`Unexpected request: ${init?.method} ${url}`)
    }
  }
  vi.stubGlobal('fetch', vi.fn(fakeFetch))
  return backend
}
