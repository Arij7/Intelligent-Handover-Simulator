import { useCallback, useEffect, useRef, useState } from 'react';
import { ANALYSIS_PARAM_KEYS } from '../config/simulationConfig';
import { describeApiError, fetchAnalysis } from '../services/simulationService';

/*
 * In MATLAB mode every analysis launches MATLAB (several seconds). Results are kept per parameter
 * set and shared between the Analysis and Performance pages, and a request already in flight is
 * reused, so that navigating between pages does not start MATLAB again.
 */
const CACHE_LIMIT = 6;
const cache = new Map(); // key -> analysis
const inflight = new Map(); // key -> Promise<analysis>

function requestAnalysis(key, analysisParams, force) {
  if (!force && cache.has(key)) return Promise.resolve(cache.get(key));
  if (!force && inflight.has(key)) return inflight.get(key);

  const promise = fetchAnalysis(analysisParams).then((analysis) => {
    cache.set(key, analysis);
    while (cache.size > CACHE_LIMIT) cache.delete(cache.keys().next().value);
    return analysis;
  });
  inflight.set(key, promise);
  const done = () => {
    if (inflight.get(key) === promise) inflight.delete(key);
  };
  promise.then(done, done);
  return promise;
}

const ready = (analysis) => ({ analysis, loading: false, error: null, errorHint: null });

/**
 * Computes (or fetches) the H = 0 / 3 / 5 dB comparison for the current parameters.
 * Demo mode: local JavaScript model. MATLAB mode: POST /api/analysis (computed by MATLAB).
 * Returns { analysis, loading, error, errorHint, refresh }.
 */
export function useAnalysis(params) {
  const key = JSON.stringify(Object.fromEntries(ANALYSIS_PARAM_KEYS.map((k) => [k, params[k]])));
  const [version, setVersion] = useState(0); // incremented by refresh()
  const forceRef = useRef(false);
  const [state, setState] = useState(() =>
    cache.has(key)
      ? ready(cache.get(key))
      : { analysis: null, loading: true, error: null, errorHint: null }
  );

  useEffect(() => {
    let cancelled = false;
    const force = forceRef.current;
    forceRef.current = false;

    if (!force && cache.has(key)) {
      setState(ready(cache.get(key)));
      return undefined;
    }

    setState((previous) => ({ ...previous, loading: true, error: null, errorHint: null }));
    requestAnalysis(key, JSON.parse(key), force)
      .then((analysis) => {
        if (!cancelled) setState(ready(analysis));
      })
      .catch((error) => {
        if (cancelled) return;
        const notice = describeApiError(error);
        setState({ analysis: null, loading: false, error: notice.message, errorHint: notice.hint });
      });

    return () => {
      cancelled = true;
    };
  }, [key, version]);

  /** Forces a new computation (a new MATLAB run in MATLAB mode). */
  const refresh = useCallback(() => {
    forceRef.current = true;
    setVersion((value) => value + 1);
  }, []);

  return { ...state, refresh };
}
