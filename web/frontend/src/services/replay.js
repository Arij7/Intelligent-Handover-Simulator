/**
 * Replay of a trace computed by MATLAB (MATLAB mode).
 *
 * Pure functions, no physics: they validate the API response, index the handover events on
 * the samples, and build the `sim` frames that the existing components already render.
 * Nothing here recomputes, smooths or alters a value received from MATLAB.
 */
import { ApiError } from './simulationService';

const EPS = 1e-9;
const invalid = (message) => new ApiError(message, { code: 'invalid_response' });
const isNumber = (value) => typeof value === 'number' && Number.isFinite(value);

/** State before any MATLAB result: nothing is displayed that MATLAB did not compute. */
export function createIdleFrame(params) {
  return {
    status: 'idle',
    time: 0,
    position: params.startPosition,
    serving: 1,
    handoverCount: 0,
    distance1: NaN,
    distance2: NaN,
    rss1: NaN,
    rss2: NaN,
    samples: [],
    events: [],
    run: null,
    rssRange: null,
  };
}

/** Same as the idle frame, while the API request is in flight. */
export function createLoadingFrame(params) {
  return { ...createIdleFrame(params), status: 'loading' };
}

const SAMPLE_FIELDS = ['time', 'position', 'rss1', 'rss2', 'distance1', 'distance2'];
const EVENT_FIELDS = ['index', 'time', 'position', 'from', 'to', 'rss1', 'rss2', 'hysteresis'];

/**
 * Validates a POST /simulations/run response and prepares it for replay.
 * Throws ApiError(code 'invalid_response') if anything is missing or inconsistent, so that a
 * broken response is reported instead of being displayed.
 */
export function buildTrace(result) {
  if (!result || typeof result !== 'object') throw invalid('Empty simulation result.');
  if (result.source !== 'matlab') {
    throw invalid(
      `The API result is not flagged as computed by MATLAB (source = ${JSON.stringify(result.source)}). ` +
        'It will not be displayed as a MATLAB result.'
    );
  }
  const { samples, events } = result;
  if (!Array.isArray(samples) || samples.length < 2) throw invalid('The result contains fewer than 2 samples.');
  if (!Array.isArray(events)) throw invalid('The result has no event list.');

  samples.forEach((sample, k) => {
    for (const field of SAMPLE_FIELDS) {
      if (!isNumber(sample?.[field])) throw invalid(`Sample ${k}: field "${field}" is missing or not a number.`);
    }
    if (sample.serving !== 1 && sample.serving !== 2) throw invalid(`Sample ${k}: serving cell must be 1 or 2.`);
  });

  // Each handover event is attached to the sample at which MATLAB's serving_cell changed.
  const eventIndices = [];
  let k = 0;
  for (const event of events) {
    for (const field of EVENT_FIELDS) {
      if (!isNumber(event?.[field])) throw invalid(`Event: field "${field}" is missing or not a number.`);
    }
    while (k < samples.length && !(samples[k].time === event.time && samples[k].position === event.position)) k += 1;
    if (k >= samples.length) throw invalid(`Handover #${event.index} matches none of the received samples.`);
    eventIndices.push(k);
    k += 1;
  }
  if (result.handoverCount !== events.length) {
    throw invalid(`handoverCount (${result.handoverCount}) differs from the number of events (${events.length}).`);
  }

  let min = Infinity;
  let max = -Infinity;
  for (const sample of samples) {
    min = Math.min(min, sample.rss1, sample.rss2);
    max = Math.max(max, sample.rss1, sample.rss2);
  }

  return {
    samples,
    events,
    eventIndices,
    rssRange: { min, max }, // axis range taken from MATLAB's own values
    info: {
      source: result.source,
      algorithm: result.algorithm ?? null,
      engine: result.engine ?? null,
      paramsUsed: result.paramsUsed ?? null,
      metrics: result.metrics ?? null,
      noise: result.noise ?? null,
    },
  };
}

/** Number of events that happened at or before sample `cursor`. */
export function countEvents(trace, cursor) {
  let count = 0;
  while (count < trace.eventIndices.length && trace.eventIndices[count] <= cursor) count += 1;
  return count;
}

/** Last sample whose MATLAB time is <= clock (playback clock, in simulated seconds). */
export function cursorAtClock(trace, from, clock) {
  const last = trace.samples.length - 1;
  let cursor = from;
  while (cursor < last && trace.samples[cursor + 1].time <= clock + EPS) cursor += 1;
  return cursor;
}

/** The `sim` object (same fields as the demo model) showing samples 0..cursor of the trace. */
export function frameAt(trace, cursor, status) {
  const sample = trace.samples[cursor];
  const events = trace.events.slice(0, countEvents(trace, cursor));
  return {
    status,
    time: sample.time,
    position: sample.position,
    serving: sample.serving,
    handoverCount: events.length,
    distance1: sample.distance1,
    distance2: sample.distance2,
    rss1: sample.rss1,
    rss2: sample.rss2,
    samples: trace.samples.slice(0, cursor + 1),
    events,
    run: trace.info,
    rssRange: trace.rssRange,
  };
}
