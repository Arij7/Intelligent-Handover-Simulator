/**
 * Makes the origin of a number explicit.
 *  kind 'matlab': computed by MATLAB (matlab -batch) through the API.
 *  kind 'js'    : computed by the local JavaScript demo model (MATLAB not used).
 * Derive the kind from a result with sourceKind(result.source) (utils/source.js).
 */
export default function SourceBadge({ kind }) {
  if (kind === 'matlab') {
    return <span className="badge badge-matlab">MATLAB · computed</span>;
  }
  return <span className="badge badge-js">JS demo · computed locally</span>;
}
