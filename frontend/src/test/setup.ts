// Adds DOM matchers like toBeInTheDocument() to Vitest's expect.
import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// Start every test with an empty page and the real fetch().
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})
