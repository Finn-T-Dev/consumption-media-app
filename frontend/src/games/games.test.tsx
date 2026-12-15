import { screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { hades, installFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

const findSearchBox = () => screen.findByRole('searchbox', { name: 'Search for a game' })

describe('searching', () => {
  it('browses all games to begin with', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    renderApp()
    expect(await screen.findByRole('link', { name: 'Hades' })).toBeInTheDocument()
    expect(screen.getByText('1 game')).toBeInTheDocument()
    expect(backend.searches).toEqual([''])
  })

  it('searches for text, then narrows it with a filter', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    const user = renderApp()
    await user.type(await findSearchBox(), ' hades {Enter}')
    await waitFor(() => expect(backend.searches.at(-1)).toBe('query=hades'))

    await screen.findByRole('option', { name: 'Nintendo' })
    await user.selectOptions(screen.getByLabelText('Platform'), 'Nintendo')
    await waitFor(() => expect(backend.searches.at(-1)).toBe('query=hades&platform=7'))
    expect(screen.getByLabelText('Platform')).toHaveDisplayValue('Nintendo')

    await user.click(screen.getByRole('link', { name: 'Clear search' }))
    expect(screen.getByLabelText('Platform')).toHaveDisplayValue('Any')
    expect(await findSearchBox()).toHaveValue('')
  })

  it('restores a search from the address', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    renderApp('/?query=zelda&sort=newest&unknown=1')
    expect(await findSearchBox()).toHaveValue('zelda')
    expect(screen.getByLabelText('Sort by')).toHaveDisplayValue('Newest')
    await waitFor(() => expect(backend.searches).toEqual(['query=zelda&sort=newest']))
  })

  it('moves between pages, and starts again at page 1 for a new search', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    backend.totalGames = 45
    const user = renderApp('/?query=a&page=2')
    expect(await screen.findByText('Page 2 of 3')).toBeInTheDocument()
    await user.click(screen.getByRole('link', { name: 'Next' }))
    expect(await screen.findByText('Page 3 of 3')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Next' })).not.toBeInTheDocument()

    await user.type(await findSearchBox(), 'b{Enter}')
    expect(await screen.findByText('Page 1 of 3')).toBeInTheDocument()
    expect(backend.searches.at(-1)).toBe('query=ab')
  })

  it('says when nothing was found', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    backend.games = []
    backend.totalGames = 0
    renderApp('/?query=qwertyuiop')
    expect(await screen.findByText(/No games found/)).toBeInTheDocument()
  })

  it('returns to login if the session has ended', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    const user = renderApp()
    const searchBox = await findSearchBox()
    backend.sessionUser = null
    await user.type(searchBox, 'hades{Enter}')
    expect(await screen.findByLabelText('Username')).toBeInTheDocument()
  })
})

describe('game page', () => {
  it('shows the details and links back to the search', async () => {
    installFakeBackend({ loggedIn: true })
    const user = renderApp('/?query=hades')
    await user.click(await screen.findByRole('link', { name: 'Hades' }))

    expect(await screen.findByRole('heading', { name: 'Hades' })).toBeInTheDocument()
    expect(screen.getByText('Supergiant Games')).toBeInTheDocument()
    expect(screen.getByText('PC, Nintendo Switch')).toBeInTheDocument()
    expect(screen.getByText('4.4 out of 5 (2,134 ratings)')).toBeInTheDocument()
    expect(screen.getByText(hades.description)).toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: '← Back to search' }))
    expect(await findSearchBox()).toHaveValue('hades')
  })

  it('shows a not-found page for unknown games', async () => {
    installFakeBackend({ loggedIn: true })
    renderApp('/games/999')
    expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
  })
})
