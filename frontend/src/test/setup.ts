// Adds DOM matchers like toBeInTheDocument() to Vitest's expect.
import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, beforeEach, vi } from 'vitest'

// jsdom has no layout, so it can't scroll.
beforeEach(() => {
  vi.stubGlobal('scrollTo', vi.fn())
})

// Start every test with an empty page and the real fetch().
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})
