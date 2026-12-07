import {
  API_TIMEOUT_MS,
  HYSTERESIS_OPTIONS,
  MAX_STEPS_PER_RUN,
  MIN_DISTANCE,
  RUN_PARAM_KEYS,
  SPEED_OF_LIGHT,
} from '../config/simulationConfig';

/**
 * Simulation service. Two separate modes, chosen at build time and never mixed:
 *
 * - Demo mode (default, VITE_USE_LOCAL_SIMULATION !== 'false'): simplified JavaScript model
 *   below. It does NOT execute MATLAB.
 * - MATLAB mode (VITE_USE_LOCAL_SIMULATION=false): every result comes from the FastAPI backend,
 *   which runs MATLAB (matlab -batch). The physics below is NOT used; there is no silent
 *   fallback to the JavaScript model when the API or MATLAB fails.
 */

const USE_LOCAL_SIMULATION = import.meta.env.VITE_USE_LOCAL_SIMULATION !== 'false';
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

export const IS_MATLAB_MODE = !USE_LOCAL_SIMULATION;

export const DATA_SOURCE = IS_MATLAB_MODE
  ? {
      id: 'matlab-api',
      label: 'MATLAB · FastAPI',
      detail: 'Results computed by MATLAB (matlab -batch) through the FastAPI backend',
    }
  : {
      id: 'local-js',
      label: 'JS demo',
      detail: 'Local JavaScript demonstration model - MATLAB is not used',
    };

/* ------------------------------ Physical model ------------------------------ */

/** PL(d0) = 20 log10(4 pi d0 f / c), about 38.46 dB for f = 2 GHz and d0 = 1 m. */
export function referencePathLoss(params) {
  const frequency = params.frequencyGHz * 1e9;
  return 20 * Math.log10((4 * Math.PI * params.referenceDistance * frequency) / SPEED_OF_LIGHT);
}

/** PL(d) = PL(d0) + 10 n log10(d / d0), with d >= 1 m. */
export function pathLoss(distance, params) {
  const d = Math.max(distance, MIN_DISTANCE);
  return referencePathLoss(params) + 10 * params.pathLossExponent * Math.log10(d / params.referenceDistance);
}

/** RSS = Pt - PL(d). */
export function computeRss(distance, params) {
  return params.txPower - pathLoss(distance, params);
}

export function rssBounds(params) {
  const span = Math.abs(params.bs2Position - params.bs1Position);
  return { max: computeRss(MIN_DISTANCE, params), min: computeRss(span, params) };
}

/* ------------------------------ Noise (seeded) ------------------------------ */

function createRng(seed) {
  let a = seed | 0;
  const uniform = () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return {
    gaussian: () => {
      const u1 = Math.max(uniform(), 1e-12);
      const u2 = uniform();
      return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    },
  };
}

/* ------------------------------ Measurement & decision ------------------------------ */

export function measure(position, params, rng) {
  const distance1 = Math.max(Math.abs(position - params.bs1Position), MIN_DISTANCE);
  const distance2 = Math.max(Math.abs(position - params.bs2Position), MIN_DISTANCE);
  const sigma = params.rssFluctuation;
  const noise1 = sigma > 0 ? rng.gaussian() * sigma : 0;
  const noise2 = sigma > 0 ? rng.gaussian() * sigma : 0;
  return {
    distance1,
    distance2,
    rss1: computeRss(distance1, params) + noise1,
    rss2: computeRss(distance2, params) + noise2,
  };
}

/** Handover when RSS(neighbour) > RSS(serving) + H. */
export function decideServingCell(serving, rss1, rss2, hysteresis) {
  if (serving === 1) return rss2 > rss1 + hysteresis ? 2 : 1;
  return rss1 > rss2 + hysteresis ? 1 : 2;
}

/* ------------------------------ Simulation state ------------------------------ */

export function createSimulation(params) {
  const rng = createRng(params.noiseSeed);
  const m = measure(params.startPosition, params, rng);
  const serving = m.rss1 >= m.rss2 ? 1 : 2;
  return {
    status: 'idle',
    time: 0,
    position: params.startPosition,
    serving,
    handoverCount: 0,
    ...m,
    samples: [{ time: 0, position: params.startPosition, rss1: m.rss1, rss2: m.rss2, serving }],
    events: [],
    rng,
  };
}

/** Advances the simulation by one time step. Mutates `state` in place (O(1) per step). */
export function advanceSimulation(state, params) {
  if (state.status !== 'running') return state;

  state.time += params.timeStep;
  state.position = Math.min(state.position + params.ueSpeed * params.timeStep, params.endPosition);

  const m = measure(state.position, params, state.rng);
  Object.assign(state, m);

  const target = decideServingCell(state.serving, m.rss1, m.rss2, params.hysteresis);
  if (target !== state.serving) {
    state.handoverCount += 1;
    state.events.push({
      id: `ho-${state.handoverCount}`,
      index: state.handoverCount,
      time: state.time,
      position: state.position,
      from: state.serving,
      to: target,
      rss1: m.rss1,
      rss2: m.rss2,
      hysteresis: params.hysteresis,
    });
    state.serving = target;
  }

  state.samples.push({
    time: state.time,
    position: state.position,
    rss1: m.rss1,
    rss2: m.rss2,
    serving: state.serving,
  });

  if (state.position >= params.endPosition) state.status = 'finished';
  return state;
}

/* ------------------------------ Metrics & full runs ------------------------------ */

export function computeMetrics(samples, events, params) {
  const servingRss = samples.map((s) => (s.serving === 1 ? s.rss1 : s.rss2));
  const meanServingRss = servingRss.reduce((sum, v) => sum + v, 0) / servingRss.length;
  const minServingRss = servingRss.reduce((min, v) => Math.min(min, v), Infinity);
  const midpoint = (params.bs1Position + params.bs2Position) / 2;
  return {
    handoverCount: events.length,
    positions: events.map((e) => e.position),
    firstHandoverPosition: events.length ? events[0].position : null,
    handoverDelay: events.length ? events[0].position - midpoint : null,
    pingPongCount: events.filter((e, i) => i > 0 && e.to === events[i - 1].from).length,
    meanServingRss,
    minServingRss,
  };
}

export function runLocalSimulation(params) {
  const state = createSimulation(params);
  state.status = 'running';
  let guard = 0;
  while (state.status === 'running' && guard < MAX_STEPS_PER_RUN) {
    advanceSimulation(state, params);
    guard += 1;
  }
  return {
    samples: state.samples,
    events: state.events,
    handoverCount: state.handoverCount,
    metrics: computeMetrics(state.samples, state.events, params),
  };
}

/** Compares H = 0 / 3 / 5 dB, without noise and with noise (ping-pong experiment). */
export function analyzeLocal(params) {
  const baseline = runLocalSimulation({ ...params, hysteresis: 0, rssFluctuation: 0 });
  const diffCurve = baseline.samples.map((s) => ({
    position: Number(s.position.toFixed(1)),
    diff: Number((s.rss2 - s.rss1).toFixed(2)),
  }));

  const configs = HYSTERESIS_OPTIONS.map((hysteresis) => {
    const clean = runLocalSimulation({ ...params, hysteresis, rssFluctuation: 0 });
    const noisy = runLocalSimulation({ ...params, hysteresis, rssFluctuation: params.pingPongSigma });
    return {
      hysteresis,
      clean: { handoverCount: clean.handoverCount, events: clean.events, metrics: clean.metrics },
      noisy: { handoverCount: noisy.handoverCount, metrics: noisy.metrics },
    };
  });

  return {
    source: 'local-js',
    resolutionMeters: params.ueSpeed * params.timeStep,
    pingPongSigma: params.pingPongSigma,
    noiseSeed: params.noiseSeed,
    midpoint: (params.bs1Position + params.bs2Position) / 2,
    diffCurve,
    configs,
  };
}

/* ------------------------------ REST entry points ------------------------------ */

/** Error carrying what the backend said: { detail, code, hint } (see backend README). */
export class ApiError extends Error {
  constructor(message, { status = 0, code = 'api_error', hint = null, identifier = null } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.hint = hint;
    this.identifier = identifier;
  }
}

/** True when the caller cancelled the request (Reset, navigation): not an error to display. */
export const isAbortError = (error) => error?.name === 'AbortError';

const ERROR_TITLES = {
  matlab_unavailable: 'MATLAB unavailable',
  matlab_busy: 'MATLAB busy',
  matlab_timeout: 'MATLAB timeout',
  matlab_error: 'MATLAB error',
  invalid_parameters: 'Parameters rejected',
  validation_error: 'Invalid parameters',
  inconsistent_matlab_result: 'Inconsistent MATLAB result',
  invalid_response: 'Unexpected API response',
  network_error: 'API unreachable',
  client_timeout: 'No answer from the API',
};

/** Turns any error into a notice for the UI: { kind, title, message, hint, code }. */
export function describeApiError(error) {
  if (error instanceof ApiError) {
    return {
      kind: 'error',
      title: ERROR_TITLES[error.code] ?? 'API error',
      message: error.message,
      hint: error.hint,
      code: error.code,
    };
  }
  return {
    kind: 'error',
    title: 'Unexpected error',
    message: error?.message || String(error),
    hint: null,
    code: 'unexpected',
  };
}

async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return null; // empty or non-JSON body (e.g. dev-server proxy error)
  }
}

function apiErrorFromResponse(status, body, path) {
  if (body && typeof body.detail === 'string') {
    return new ApiError(body.detail, {
      status,
      code: body.code || 'api_error',
      hint: body.hint || null,
      identifier: body.matlabIdentifier || null,
    });
  }
  if (body && Array.isArray(body.detail)) {
    // FastAPI validation error (HTTP 422): list of { loc, msg }.
    const message = body.detail
      .map((item) => `${(item.loc || []).filter((part) => part !== 'body').join('.') || 'request'}: ${item.msg}`)
      .join(' ; ');
    return new ApiError(`Invalid parameters - ${message}`, { status, code: 'validation_error' });
  }
  return new ApiError(`API error ${status} on ${path}`, {
    status,
    code: 'api_error',
    hint:
      status >= 500
        ? 'Is the FastAPI backend running on port 8000? Start it with .\\run_backend.ps1 in web/backend.'
        : null,
  });
}

/** POST JSON to the backend. `signal` lets the caller cancel; API_TIMEOUT_MS bounds the wait. */
async function apiRequest(path, body, { signal = undefined } = {}) {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, API_TIMEOUT_MS);
  const forwardAbort = () => controller.abort();
  if (signal) {
    if (signal.aborted) controller.abort();
    else signal.addEventListener('abort', forwardAbort, { once: true });
  }

  try {
    let response;
    try {
      response = await fetch(`${API_BASE_URL}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        signal: controller.signal,
      });
    } catch (error) {
      if (timedOut) {
        throw new ApiError(`The API did not answer within ${API_TIMEOUT_MS / 1000} s.`, {
          code: 'client_timeout',
          hint: 'MATLAB may still be computing; press Reset and try again.',
        });
      }
      if (isAbortError(error)) throw error; // cancelled by the caller
      throw new ApiError('Cannot reach the API.', {
        code: 'network_error',
        hint: 'Start the backend (web/backend: .\\run_backend.ps1) and check the /api proxy in vite.config.js.',
      });
    }

    const data = await readJson(response);
    if (!response.ok) throw apiErrorFromResponse(response.status, data, path);
    if (data === null || typeof data !== 'object') {
      throw new ApiError(`The API returned an empty or invalid body on ${path}.`, {
        status: response.status,
        code: 'invalid_response',
      });
    }
    return data;
  } finally {
    clearTimeout(timer);
    if (signal) signal.removeEventListener('abort', forwardAbort);
  }
}

const pick = (source, keys) => Object.fromEntries(keys.map((key) => [key, source[key]]));

/**
 * Full run: { samples, events, handoverCount, metrics, ... }.
 * MATLAB mode: POST /simulations/run, computed by MATLAB. Demo mode: local JavaScript model.
 */
export async function fetchSimulationRun(params, options = {}) {
  if (USE_LOCAL_SIMULATION) return runLocalSimulation(params);
  return apiRequest('/simulations/run', pick(params, RUN_PARAM_KEYS), options);
}

/** Strategy comparison (H = 0 / 3 / 5 dB): same shape as analyzeLocal(), plus source/engine in MATLAB mode. */
export async function fetchAnalysis(params, options = {}) {
  if (USE_LOCAL_SIMULATION) return analyzeLocal(params);
  return apiRequest('/analysis', params, options);
}
