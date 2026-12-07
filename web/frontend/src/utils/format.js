export const formatNumber = (value, digits = 1) =>
  Number.isFinite(value) ? value.toFixed(digits) : '—';

export const formatDbm = (value, digits = 1) =>
  Number.isFinite(value) ? `${value.toFixed(digits)} dBm` : '—';

export const formatMeters = (value, digits = 0) =>
  Number.isFinite(value) ? `${value.toFixed(digits)} m` : '—';

export const formatTime = (seconds) =>
  Number.isFinite(seconds) ? `${seconds.toFixed(1)} s` : '—';

export const formatSigned = (value, digits = 0) => {
  if (!Number.isFinite(value)) return '—';
  return `${value > 0 ? '+' : ''}${value.toFixed(digits)}`;
};