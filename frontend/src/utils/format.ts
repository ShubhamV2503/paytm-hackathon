export function formatINR(value: number, compact = false): string {
  if (compact) {
    if (Math.abs(value) >= 10_000_000) return `₹${(value / 10_000_000).toFixed(2)} Cr`;
    if (Math.abs(value) >= 100_000) return `₹${(value / 100_000).toFixed(2)} L`;
    if (Math.abs(value) >= 1_000) return `₹${(value / 1_000).toFixed(1)}k`;
  }
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatNum(value: number): string {
  return new Intl.NumberFormat('en-IN').format(value);
}

export function formatPct(value: number, digits = 2): string {
  return `${value.toFixed(digits)}%`;
}
