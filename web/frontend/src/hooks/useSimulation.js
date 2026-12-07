import { useCallback, useEffect, useRef, useState } from 'react';
import { DEFAULT_PARAMS, LIVE_PARAMS, PARAM_FIELD_INDEX } from '../config/simulationConfig';
import {
  IS_MATLAB_MODE,
  advanceSimulation,
  createSimulation,
  describeApiError,
  fetchSimulationRun,
  isAbortError,
} from '../services/simulationService';
import {
  buildTrace,
  countEvents,
  createIdleFrame,
  createLoadingFrame,
  cursorAtClock,
  frameAt,
} from '../services/replay';

/** Immutable copy handed to React (arrays are copied so charts re-render). */
function snapshotOf(state) {
  return { ...state, samples: state.samples.slice(), events: state.events.slice() };
}

/**
 * Initial / reset state.
 * Demo mode: the JavaScript model's first step. MATLAB mode: an empty frame, because nothing
 * may be displayed that MATLAB has not computed.
 */
const createInitialState = (params) => (IS_MATLAB_MODE ? createIdleFrame(params) : createSimulation(params));

/**
 * Two modes (see services/simulationService.js):
 * - Demo (JavaScript): the simulation is advanced step by step in the browser (unchanged).
 * - MATLAB: Start sends ONE request; MATLAB computes the whole trace; the browser only replays
 *   the received samples at the chosen playback speed (speedFactor). No physics is computed here.
 */
export function useSimulation() {
  const [params, setParams] = useState(DEFAULT_PARAMS);
  const paramsRef = useRef(DEFAULT_PARAMS);
  const simRef = useRef(null);
  if (simRef.current === null) simRef.current = createInitialState(DEFAULT_PARAMS);

  const [sim, setSim] = useState(() => snapshotOf(simRef.current));
  const [notification, setNotification] = useState(null); // handover toast
  const [notice, setNotice] = useState(null); // API error / information

  // MATLAB mode only.
  const runIdRef = useRef(0); // identifies the current request; changes on Start, Reset, unmount
  const abortRef = useRef(null);
  const traceRef = useRef(null); // validated trace being replayed
  const cursorRef = useRef(0); // last displayed sample
  const clockRef = useRef(0); // playback clock, in simulated seconds

  const publish = useCallback(() => setSim(snapshotOf(simRef.current)), []);
  const replaceSim = useCallback((next) => {
    simRef.current = next;
    setSim(snapshotOf(next));
  }, []);

  /** Invalidates the pending request (its answer will be ignored) and clears the replay. */
  const cancelRun = useCallback(() => {
    runIdRef.current += 1;
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
    traceRef.current = null;
    cursorRef.current = 0;
    clockRef.current = 0;
  }, []);

  useEffect(() => cancelRun, [cancelRun]); // leaving the app: forget any pending answer

  /* ----------------------------- Actions ----------------------------- */

  const startMatlab = useCallback(() => {
    const status = simRef.current.status;
    // No double request: ignored while computing, replaying or paused.
    if (status === 'loading' || status === 'running' || status === 'paused') return;

    cancelRun();
    const runId = runIdRef.current;
    const controller = new AbortController();
    abortRef.current = controller;
    const runParams = paramsRef.current;

    setNotification(null);
    setNotice(null);
    replaceSim(createLoadingFrame(runParams));

    fetchSimulationRun(runParams, { signal: controller.signal })
      .then((result) => {
        if (runId !== runIdRef.current) return; // Reset / parameter change happened meanwhile
        const trace = buildTrace(result);
        abortRef.current = null;
        traceRef.current = trace;
        cursorRef.current = 0;
        clockRef.current = trace.samples[0].time;
        replaceSim(frameAt(trace, 0, 'running'));
      })
      .catch((error) => {
        if (runId !== runIdRef.current || isAbortError(error)) return;
        abortRef.current = null;
        traceRef.current = null;
        setNotice(describeApiError(error)); // explicit error; never a silent switch to the JS model
        replaceSim(createIdleFrame(runParams));
      });
  }, [cancelRun, replaceSim]);

  const start = useCallback(() => {
    if (IS_MATLAB_MODE) {
      startMatlab();
      return;
    }
    const next = createSimulation(paramsRef.current);
    next.status = 'running';
    setNotification(null);
    replaceSim(next);
  }, [replaceSim, startMatlab]);

  const pause = useCallback(() => {
    if (simRef.current.status === 'running') {
      simRef.current.status = 'paused';
      publish();
    }
  }, [publish]);

  const resume = useCallback(() => {
    if (simRef.current.status === 'paused') {
      simRef.current.status = 'running';
      publish();
    }
  }, [publish]);

  const reset = useCallback(() => {
    cancelRun();
    setNotification(null);
    setNotice(null);
    replaceSim(createInitialState(paramsRef.current));
  }, [cancelRun, replaceSim]);

  const updateParam = useCallback(
    (key, rawValue) => {
      const field = PARAM_FIELD_INDEX[key];
      if (!field || field.readOnly) return;
      let value = Number(rawValue);
      if (!Number.isFinite(value)) return;
      if (field.min !== undefined) value = Math.min(Math.max(value, field.min), field.max);

      const next = { ...paramsRef.current, [key]: value };
      paramsRef.current = next;
      setParams(next);

      const status = simRef.current.status;

      if (IS_MATLAB_MODE) {
        // Playback speed is applied live by the replay loop. Any other parameter changes what
        // MATLAB must compute: the displayed trace no longer matches, so it is discarded.
        if (key === 'speedFactor' || status === 'idle') return;
        cancelRun();
        setNotification(null);
        setNotice({
          kind: 'info',
          title: 'Parameters changed',
          message: 'The displayed trace no longer matches the parameters. Press Start to compute it again with MATLAB.',
          hint: null,
          code: 'parameters_changed',
        });
        replaceSim(createIdleFrame(next));
        return;
      }

      // Idle: refresh the initial state. Non-live parameters invalidate a running trace: reset.
      if (status === 'idle' || !LIVE_PARAMS.includes(key)) {
        replaceSim(createSimulation(next));
      }
    },
    [cancelRun, replaceSim]
  );

  const resetParams = useCallback(() => {
    cancelRun();
    paramsRef.current = DEFAULT_PARAMS;
    setParams(DEFAULT_PARAMS);
    setNotification(null);
    setNotice(null);
    replaceSim(createInitialState(DEFAULT_PARAMS));
  }, [cancelRun, replaceSim]);

  const dismissNotification = useCallback(() => setNotification(null), []);
  const dismissNotice = useCallback(() => setNotice(null), []);

  /* ----------------------------- Animation loops ----------------------------- */

  const running = sim.status === 'running';

  // Demo mode: advance the JavaScript model step by step (unchanged behaviour).
  useEffect(() => {
    if (IS_MATLAB_MODE || !running) return undefined;
    let frame;
    let last = null;
    let accumulator = 0; // simulated seconds waiting to be consumed

    const tick = (timestamp) => {
      const state = simRef.current;
      if (state.status !== 'running') return;
      if (last === null) last = timestamp;

      const p = paramsRef.current;
      accumulator += Math.min((timestamp - last) / 1000, 0.1) * p.speedFactor;
      last = timestamp;

      const eventsBefore = state.events.length;
      let steps = 0;
      while (accumulator >= p.timeStep && state.status === 'running' && steps < 2000) {
        advanceSimulation(state, p);
        accumulator -= p.timeStep;
        steps += 1;
      }

      if (state.events.length > eventsBefore) {
        setNotification({ ...state.events[state.events.length - 1] });
      }
      if (steps > 0) setSim(snapshotOf(state));
      if (state.status === 'running') frame = requestAnimationFrame(tick);
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [running]);

  // MATLAB mode: replay the samples received from MATLAB, paced by speedFactor.
  useEffect(() => {
    if (!IS_MATLAB_MODE || !running) return undefined;
    let frameId;
    let last = null;

    const tick = (timestamp) => {
      const trace = traceRef.current;
      if (!trace || simRef.current.status !== 'running') return;
      if (last === null) last = timestamp;

      clockRef.current += Math.min((timestamp - last) / 1000, 0.1) * paramsRef.current.speedFactor;
      last = timestamp;

      const previous = cursorRef.current;
      const cursor = cursorAtClock(trace, previous, clockRef.current);
      const finished = cursor >= trace.samples.length - 1;

      if (cursor !== previous || finished) {
        const eventsBefore = countEvents(trace, previous);
        const frame = frameAt(trace, cursor, finished ? 'finished' : 'running');
        cursorRef.current = cursor;
        simRef.current = frame;
        setSim({ ...frame });
        // Every event stays in sim.events; the toast shows the latest one reached in this frame.
        if (frame.events.length > eventsBefore) {
          setNotification({ ...frame.events[frame.events.length - 1] });
        }
      }
      if (!finished) frameId = requestAnimationFrame(tick);
    };

    frameId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frameId);
  }, [running]);

  return {
    params,
    sim,
    notification,
    notice,
    start,
    pause,
    resume,
    reset,
    updateParam,
    resetParams,
    dismissNotification,
    dismissNotice,
  };
}
