export const formatNumber = (value: number | null | undefined, digits = 1) =>
  value == null || !Number.isFinite(value)
    ? '—'
    : new Intl.NumberFormat('en-US', { maximumFractionDigits: digits }).format(value)

export const formatMonth = (value: string) =>
  new Intl.DateTimeFormat('en-US', { month: 'short', year: 'numeric' })
    .format(new Date(`${value.slice(0, 10)}T00:00:00`))
    .replace('.', '')
