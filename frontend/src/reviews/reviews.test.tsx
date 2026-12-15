import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { alice, hades, installFakeBackend, makeReview } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

const GAME_PAGE = `/games/${hades.id}`
const myReview = makeReview({ id: 5, user_id: alice.id, username: 'alice' })

describe('reviews', () => {
  it('shows other people’s reviews and the average', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    backend.reviews = [makeReview()]
    renderApp(GAME_PAGE)
    const review = await screen.findByRole('article', { name: 'Review by bob' })
    expect(review).toHaveTextContent('Recommends this')
    expect(review).toHaveTextContent('40 hours played')
    expect(review).toHaveTextContent('Great fun.')
    expect(within(review).queryByRole('button')).not.toBeInTheDocument()
    expect(screen.getByText('8 out of 10 (1 review)')).toBeInTheDocument()
  })

  it('writes a review', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    const user = renderApp(GAME_PAGE)
    await user.click(await screen.findByRole('button', { name: 'Write a review' }))

    const gameplay = within(screen.getByRole('group', { name: 'Gameplay' }))
    await user.selectOptions(gameplay.getByLabelText('Score'), '9.5')
    await user.type(gameplay.getByLabelText(/Comments/), 'Superb')
    // Overall has no score yet, so the browser refuses to submit.
    await user.click(screen.getByRole('button', { name: 'Save review' }))
    expect(backend.reviews).toEqual([])

    const overall = within(screen.getByRole('group', { name: 'Overall' }))
    await user.selectOptions(overall.getByLabelText('Score'), '0')
    await user.type(screen.getByLabelText(/Hours played/), '12.5')
    await user.click(screen.getByLabelText('I would recommend this'))
    await user.click(screen.getByRole('button', { name: 'Save review' }))

    const saved = await screen.findByRole('article', { name: 'Review by alice' })
    expect(saved).toHaveTextContent('Superb')
    expect(backend.reviews).toMatchObject([
      {
        would_recommend: true,
        hours_played: 12.5,
        scores: { gameplay: { score: 9.5, text: 'Superb' }, overall: { score: 0, text: '' } },
      },
    ])
    expect(screen.getByText('0 out of 10 (1 review)')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Write a review' })).not.toBeInTheDocument()
  })

  it('edits your review, keeping what you typed if saving fails', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    backend.reviews = [myReview]
    backend.failNextSave = true
    const user = renderApp(GAME_PAGE)
    await user.click(await screen.findByRole('button', { name: 'Edit your review' }))

    expect(screen.getByLabelText(/Hours played/)).toHaveValue(40)
    expect(screen.getByLabelText('I would recommend this')).toBeChecked()
    const overall = within(screen.getByRole('group', { name: 'Overall' }))
    expect(overall.getByLabelText('Score')).toHaveDisplayValue('8')
    await user.selectOptions(overall.getByLabelText('Score'), '6')
    await user.clear(screen.getByLabelText(/Hours played/))

    await user.click(screen.getByRole('button', { name: 'Save review' }))
    expect(await screen.findByRole('alert')).toHaveTextContent("isn't responding")
    expect(overall.getByLabelText('Score')).toHaveDisplayValue('6')

    await user.click(screen.getByRole('button', { name: 'Save review' }))
    expect(await screen.findByText('6 out of 10 (1 review)')).toBeInTheDocument()
    expect(backend.reviews[0].hours_played).toBeNull()
  })

  it('deletes your review, but only after you confirm', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    backend.reviews = [myReview, makeReview()]
    const confirm = vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true)
    vi.stubGlobal('confirm', confirm)
    const user = renderApp(GAME_PAGE)
    const deleteButton = await screen.findByRole('button', { name: 'Delete' })

    await user.click(deleteButton)
    expect(backend.reviews).toHaveLength(2)
    await user.click(deleteButton)
    await waitFor(() => expect(backend.reviews).toEqual([makeReview()]))
    expect(await screen.findByRole('button', { name: 'Write a review' })).toBeInTheDocument()
    expect(screen.getByRole('article', { name: 'Review by bob' })).toBeInTheDocument()
  })
})

describe('my reviews page', () => {
  it('lists only your reviews and links to the game and back', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    backend.reviews = [myReview, makeReview()]
    const user = renderApp()
    await user.click(await screen.findByRole('link', { name: 'My reviews' }))

    const row = await screen.findByRole('listitem')
    expect(row).toHaveTextContent('Overall score: 8 / 10')
    expect(row).toHaveTextContent('40 hours played')
    expect(row).toHaveTextContent('Recommended')

    await user.click(within(row).getByRole('link', { name: 'Hades' }))
    await user.click(await screen.findByRole('button', { name: 'Edit your review' }))
    const overall = within(screen.getByRole('group', { name: 'Overall' }))
    await user.selectOptions(overall.getByLabelText('Score'), '3.5')
    await user.click(screen.getByRole('button', { name: 'Save review' }))
    await screen.findByRole('article', { name: 'Review by alice' })

    await user.click(screen.getByRole('link', { name: '← Back to my reviews' }))
    expect(await screen.findByText('3.5')).toBeInTheDocument()
  })

  it('suggests finding a game when there are none', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    backend.reviews = [makeReview()]
    renderApp('/my-reviews')
    expect(await screen.findByRole('link', { name: 'Find a game to review' })).toBeInTheDocument()
  })
})
