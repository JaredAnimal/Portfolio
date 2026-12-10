const losAngelesDate = new Intl.DateTimeFormat('en-US', {
  timeZone: 'America/Los_Angeles', year: 'numeric', month: 'numeric', day: 'numeric',
})
const millisecondsPerDay = 86_400_000
const baselineDay = Date.UTC(2026, 9, 29) / millisecondsPerDay
const multiComputerDay = Date.UTC(2026, 11, 10) / millisecondsPerDay
const courtsPerDayAfterExpansion = 8

/** Courts booked from Oct 29 (≈50) through Dec 10: two per weekday and one per weekend day. */
function totalBeforeExpansion(calendarDay: number): number {
  const elapsedDays = Math.max(0, Math.min(calendarDay, multiComputerDay) - baselineDay)
  let total = 50 + Math.floor(elapsedDays / 7) * 12
  for (let offset = 1; offset <= elapsedDays % 7; offset++) {
    const weekday = (4 + offset) % 7 // Baseline is Thursday; count only subsequent days.
    total += weekday === 0 || weekday === 6 ? 1 : 2
  }
  return total
}

/** Approximate total; after Dec 10 the bot books on several computers, adding eight courts per day. */
export function getEstimatedReservationsShared(date: Date): string {
  const { year, month, day } = Object.fromEntries(losAngelesDate.formatToParts(date).map(part => [part.type, part.value]))
  const calendarDay = Date.UTC(Number(year), Number(month) - 1, Number(day)) / millisecondsPerDay
  const expandedDays = Math.max(0, calendarDay - multiComputerDay)
  return `≈${totalBeforeExpansion(calendarDay) + expandedDays * courtsPerDayAfterExpansion}`
}
