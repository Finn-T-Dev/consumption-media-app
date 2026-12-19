import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { inception, installFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

const findSearchBox = () => screen.findByRole('searchbox', { name: 'Search for a movie' })

describe('searching for movies', () => {
  it('can be reached from the header, and filters the list', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    const user = renderApp()
    await user.click(await screen.findByRole('link', { name: 'Movies' }))
    expect(await screen.findByRole('link', { name: 'Inception' })).toBeInTheDocument()
    expect(screen.getByText('1 movie')).toBeInTheDocument()

    await screen.findByRole('option', { name: 'Horror' })
    await user.selectOptions(screen.getByLabelText('Genre'), 'Horror')
    await waitFor(() => expect(backend.searches.at(-1)).toBe('genre=27'))
  })

  it('drops the filters for a text search, because TMDB cannot combine them', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    const user = renderApp('/movies?genre=27&sort=newest')
    await user.type(await findSearchBox(), 'inception{Enter}')
    await waitFor(() => expect(backend.searches.at(-1)).toBe('query=inception'))
    expect(screen.queryByLabelText('Genre')).not.toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: 'Clear search' }))
    expect(await screen.findByLabelText('Genre')).toHaveDisplayValue('Any')
    expect(await findSearchBox()).toHaveValue('')
  })
})

it('shows a movie and links back to the search', async () => {
  installFakeBackend({ loggedIn: true })
  const user = renderApp('/movies?query=inception')
  await user.click(await screen.findByRole('link', { name: 'Inception' }))

  expect(await screen.findByRole('heading', { name: 'Inception' })).toBeInTheDocument()
  expect(screen.getByText('Christopher Nolan')).toBeInTheDocument()
  expect(screen.getByText('2h 28m')).toBeInTheDocument()
  expect(screen.getByText('8.4 out of 10 (41,038 ratings)')).toBeInTheDocument()

  await user.click(screen.getByRole('link', { name: '← Back to search' }))
  expect(await findSearchBox()).toHaveValue('inception')
})

it('writes, lists and edits a movie review', async () => {
  const backend = installFakeBackend({ loggedIn: true })
  const user = renderApp(`/movies/${inception.id}`)
  await user.click(await screen.findByRole('button', { name: 'Write a review' }))
  expect(screen.queryByLabelText(/Hours played/)).not.toBeInTheDocument()

  for (const name of ['Plot/Narrative', 'Overall']) {
    const category = within(screen.getByRole('group', { name }))
    await user.selectOptions(category.getByLabelText('Score'), '9.5')
  }
  await user.type(screen.getByLabelText(/What drew you to this film/), 'The trailer')
  await user.click(screen.getByLabelText('This was my first time watching'))
  await user.click(screen.getByRole('button', { name: 'Save review' }))

  const saved = await screen.findByRole('article', { name: 'Review by alice' })
  expect(saved).toHaveTextContent('First watch')
  expect(saved).toHaveTextContent('The trailer')
  expect(backend.movieReviews).toMatchObject([
    { would_recommend: false, first_watch: true, watch_reason: 'The trailer' },
  ])
  expect(backend.reviews).toEqual([])

  await user.click(screen.getByRole('link', { name: 'My reviews' }))
  const row = await screen.findByRole('listitem')
  expect(row).toHaveTextContent('Movie')
  await user.click(within(row).getByRole('link', { name: 'Inception' }))
  await user.click(await screen.findByRole('button', { name: 'Edit your review' }))
  expect(screen.getByLabelText('This was my first time watching')).toBeChecked()
  expect(screen.getByLabelText(/What drew you to this film/)).toHaveValue('The trailer')
})
