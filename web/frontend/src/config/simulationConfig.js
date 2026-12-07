/**
 * Single source of truth for the frontend.
 * Nothing in this file is a simulation result. MATLAB_REFERENCE only holds static values
 * copied from the validated MATLAB simulator; it is shown for context in demo mode and never
 * presented as a computed result.
 */

export const COLORS = {
  bs1: '#2563EB',
  bs2: '#06B6D4',
  amber: '#F59E0B',
  matlab: '#A78BFA',
  success: '#22C55E',
  muted: '#94A3B8',
};

export const H_COLORS = { 0: '#94A3B8', 3: '#06B6D4', 5: '#2563EB' };

export const CHART_THEME = {
  axisTick: { fill: '#94A3B8', fontSize: 12 },
  axisLine: '#334155',
  grid: 'rgba(148, 163, 184, 0.12)',
  tooltip: {
    contentStyle: {
      background: '#0F1A2E',
      border: '1px solid rgba(148, 163, 184, 0.25)',
      borderRadius: 10,
      color: '#F1F5F9',
      fontSize: 12,
    },
    labelStyle: { color: '#94A3B8' },
    itemStyle: { color: '#F1F5F9' },
  },
};

/* ------------------------------ Constants ------------------------------ */

export const SPEED_OF_LIGHT = 299792458; // m/s
export const MIN_DISTANCE = 1; // m, avoids log10(0)
export const HYSTERESIS_OPTIONS = [0, 3, 5]; // dB
export const PLAYBACK_SPEEDS = [1, 2, 5, 10, 20];
export const CHART_MAX_POINTS = 400;
export const MAX_STEPS_PER_RUN = 200000;
// Client-side limit for one API call (the backend stops MATLAB after MATLAB_BATCH_TIMEOUT = 180 s).
export const API_TIMEOUT_MS = 200000;

export const STRATEGY_LABELS = {
  0: 'No hysteresis',
  3: 'Hysteresis 3 dB',
  5: 'Hysteresis 5 dB',
};

export const SIM_STATUS = {
  idle: { label: 'Ready', tone: 'muted' },
  loading: { label: 'Computing', tone: 'warning' }, // MATLAB mode: waiting for the API
  running: { label: 'Running', tone: 'success' },
  paused: { label: 'Paused', tone: 'warning' },
  finished: { label: 'Completed', tone: 'primary' },
};

/* ------------------------- MATLAB reference values ------------------------- */
/* Static values from the validated MATLAB simulator. NOT computed by this frontend. */
export const MATLAB_REFERENCE = {
  label: 'MATLAB validated reference',
  handover: [
    { hysteresis: 0, handovers: 1, position: 502 },
    { hysteresis: 3, handovers: 1, position: 550 },
    { hysteresis: 5, handovers: 1, position: 582 },
  ],
  pingPong: [
    { hysteresis: 0, handovers: 25 },
    { hysteresis: 3, handovers: 1 },
    { hysteresis: 5, handovers: 1 },
  ],
};

/* ------------------------------ Parameters ------------------------------ */

export const DEFAULT_PARAMS = {
  // Physical model
  txPower: 43, // dBm
  frequencyGHz: 2,
  pathLossExponent: 3.5,
  referenceDistance: 1, // m
  // Mobility
  ueSpeed: 20, // m/s
  startPosition: 0, // m
  endPosition: 1000, // m
  timeStep: 0.1, // s per sample
  speedFactor: 5, // playback speed (x real time)
  // Network
  bs1Position: 0, // m
  bs2Position: 1000, // m
  hysteresis: 0, // dB
  rssFluctuation: 0, // dB (std. deviation of the RSS noise)
  pingPongSigma: 1.5, // dB, noise of the ping-pong experiment (same default as MATLAB: tests/test_pingpong.m)
  noiseSeed: 42, // rng(42), same default as MATLAB
};

/** Parameters sent to POST /simulations/run (speedFactor only controls the playback in the browser). */
export const RUN_PARAM_KEYS = [
  'txPower',
  'frequencyGHz',
  'pathLossExponent',
  'referenceDistance',
  'ueSpeed',
  'timeStep',
  'startPosition',
  'endPosition',
  'bs1Position',
  'bs2Position',
  'hysteresis',
  'rssFluctuation',
  'noiseSeed',
];

/**
 * Parameters that can change while a simulation is running without invalidating the trace.
 * Demo mode: all of them act on the next steps. MATLAB mode: only speedFactor (playback) does;
 * any other change discards the trace, which must be computed again by MATLAB.
 */
export const LIVE_PARAMS = ['ueSpeed', 'txPower', 'hysteresis', 'rssFluctuation', 'speedFactor'];

/** Parameters sent to the analysis (hysteresis and noise are overridden per strategy). */
export const ANALYSIS_PARAM_KEYS = [
  'txPower',
  'frequencyGHz',
  'pathLossExponent',
  'referenceDistance',
  'ueSpeed',
  'timeStep',
  'startPosition',
  'endPosition',
  'bs1Position',
  'bs2Position',
  'pingPongSigma',
  'noiseSeed',
];

export const PARAM_GROUPS = [
  {
    id: 'physical',
    title: 'Physical model',
    description: 'Log-distance path-loss model.',
    fields: [
      { key: 'txPower', label: 'Transmit power', unit: 'dBm', min: 20, max: 60, step: 1 },
      { key: 'frequencyGHz', label: 'Carrier frequency', unit: 'GHz', min: 0.7, max: 6, step: 0.1 },
      { key: 'pathLossExponent', label: 'Path-loss exponent n', unit: '', min: 2, max: 6, step: 0.1 },
      { key: 'referenceDistance', label: 'Reference distance d0', unit: 'm', min: 0.5, max: 10, step: 0.5 },
    ],
  },
  {
    id: 'mobility',
    title: 'Mobility',
    description: 'UE trajectory and sampling.',
    fields: [
      { key: 'ueSpeed', label: 'UE speed', unit: 'm/s', min: 1, max: 60, step: 1 },
      { key: 'startPosition', label: 'Start position', unit: 'm', readOnly: true },
      { key: 'endPosition', label: 'End position', unit: 'm', readOnly: true },
      { key: 'timeStep', label: 'Sampling step', unit: 's', min: 0.05, max: 0.5, step: 0.05 },
      { key: 'speedFactor', label: 'Playback speed', unit: '', options: PLAYBACK_SPEEDS, optionSuffix: '×' },
    ],
  },
  {
    id: 'network',
    title: 'Network',
    description: 'Base stations and handover decision.',
    fields: [
      { key: 'bs1Position', label: 'BS1 position', unit: 'm', readOnly: true },
      { key: 'bs2Position', label: 'BS2 position', unit: 'm', readOnly: true },
      { key: 'hysteresis', label: 'Hysteresis threshold H', unit: 'dB', options: HYSTERESIS_OPTIONS, optionSuffix: ' dB' },
      { key: 'rssFluctuation', label: 'RSS fluctuation (live)', unit: 'dB', min: 0, max: 10, step: 0.5 },
      { key: 'pingPongSigma', label: 'Ping-pong noise σ', unit: 'dB', min: 0.5, max: 10, step: 0.5 },
      { key: 'noiseSeed', label: 'Noise seed', unit: '', min: 1, max: 99999, step: 1 },
    ],
  },
];

export const PARAM_FIELD_INDEX = Object.fromEntries(
  PARAM_GROUPS.flatMap((group) => group.fields.map((field) => [field.key, field]))
);