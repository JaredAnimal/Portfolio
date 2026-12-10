import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'

test('Music Matrix slideshow preserves order, stays lazy, and supports keyboard navigation', async ({ page }) => {
  const requests: string[] = []
  await page.route('**/releases/download/FFT/**', route => { requests.push(route.request().url()); return route.abort() })
  await page.goto('./#/projects/music-matrix')
  const slideshow = page.getByRole('region', { name: 'Music Matrix demonstrations' })
  await expect(slideshow).toBeVisible()
  const video = slideshow.locator('video')
  await expect(video).toHaveAttribute('preload', 'none')
  await expect(video).not.toHaveAttribute('src')
  await expect(video).toHaveCSS('object-fit', 'contain')
  for (const [position, id] of [4, 5, 3, 2, 1, 4].entries()) {
    const shown = (position % 5) + 1
    await expect(slideshow.getByRole('button', { name: `Show Video ${shown}`, exact: true })).toHaveAttribute('aria-pressed', 'true')
    await expect(slideshow.locator('.video-slideshow__caption')).toContainText(`Video ${shown}`)
    await expect(slideshow.locator('.video-slideshow__choices button').nth(shown - 1)).toHaveText(`0${shown}`)
    await expect(slideshow.getByRole('link', { name: 'Open original' })).toHaveAttribute('href', new RegExp(`Video${id}\\.MOV$`))
    await slideshow.getByRole('button', { name: 'Next video' }).click()
  }
  await slideshow.getByRole('button', { name: 'Show Video 1', exact: true }).click()
  await page.keyboard.press('ArrowLeft')
  await expect(slideshow.getByRole('button', { name: 'Show Video 5', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await page.keyboard.press('ArrowRight')
  await expect(slideshow.getByRole('button', { name: 'Show Video 1', exact: true })).toHaveAttribute('aria-pressed', 'true')
  expect(requests).toEqual([])
  await slideshow.getByRole('button', { name: 'Play Video 1', exact: true }).click()
  await expect.poll(() => requests.length).toBeGreaterThan(0)
  expect(requests.every(url => url.endsWith('/Video4.MOV'))).toBe(true)
  await expect(slideshow.getByRole('status')).toContainText('couldn’t play')
  await slideshow.getByRole('button', { name: 'Next video' }).click()
  await expect(slideshow.getByRole('button', { name: 'Play Video 2', exact: true })).toBeVisible()
  await expect(video).not.toHaveAttribute('src')
  await expect(slideshow.getByRole('status')).toHaveCount(0)
})

test('Music Matrix slideshow fits mobile and desktop without cropping and supports preview swipes', async ({ page }) => {
  await page.route('**/releases/download/FFT/**', route => route.abort())
  await page.goto('./#/projects/music-matrix')
  const slideshow = page.locator('.video-slideshow')
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    await slideshow.scrollIntoViewIfNeeded()
    const bounds = await slideshow.locator('video').boundingBox()
    expect(bounds!.width / bounds!.height).toBeCloseTo(16 / 9, 1)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
  }
  const stage = slideshow.locator('.video-slideshow__stage')
  await stage.evaluate(element => {
    const start = new Touch({ identifier: 0, target: element, clientX: 250, clientY: 100 })
    const end = new Touch({ identifier: 0, target: element, clientX: 100, clientY: 105 })
    element.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, touches: [start] }))
    element.dispatchEvent(new TouchEvent('touchend', { bubbles: true, changedTouches: [end] }))
  })
  await expect(slideshow.getByRole('button', { name: 'Show Video 2', exact: true })).toHaveAttribute('aria-pressed', 'true')
  const accessibility = await new AxeBuilder({ page }).include('.video-slideshow').withTags(['wcag2a', 'wcag2aa']).analyze()
  expect(accessibility.violations).toEqual([])
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await expect(slideshow.locator('.video-slideshow__play-icon')).toHaveCSS('transition-duration', '0s')
})
